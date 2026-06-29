import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import psycopg2
from psycopg2.extras import execute_values
from flask import Flask, jsonify, render_template

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
REPORT_DIR = PROJECT_DIR / "reports" / "json"

REALTIME_FAKE_DATA = os.getenv("REALTIME_FAKE_DATA", "on").lower() == "on"
FAKE_HOST_COUNT = int(os.getenv("FAKE_HOST_COUNT", "100"))

POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "sap-dashboard")
POSTGRES_USER = os.getenv("POSTGRES_USER", "sapuser")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "sappass")


def get_db_connection():
    return psycopg2.connect(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        dbname=POSTGRES_DB,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
    )


def init_db():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS host_health (
                    host TEXT PRIMARY KEY,
                    customer TEXT,
                    landscape TEXT,
                    role TEXT,
                    status TEXT,
                    cloud TEXT,
                    region TEXT,
                    os TEXT,
                    kernel TEXT,
                    sap_version TEXT,
                    memory_mb INT,
                    updates_available INT,
                    ssh_running BOOLEAN,
                    disk_used_percent INT,
                    cert_days_remaining INT,
                    last_check_utc TEXT,
                    last_seen TIMESTAMP DEFAULT now()
                );
            """)


def normalize_host(host):
    return {
        "host": host.get("host", "unknown-host"),
        "customer": host.get("customer", "Unknown"),
        "landscape": host.get("landscape", "Unknown"),
        "role": host.get("role", "unknown"),
        "status": host.get("status", "unknown"),
        "cloud": host.get("cloud", "unknown"),
        "region": host.get("region", "unknown"),
        "os": host.get("os", "unknown"),
        "kernel": host.get("kernel", "unknown"),
        "sap_version": host.get("sap_version", "unknown"),
        "memory_mb": host.get("memory_mb", 0),
        "updates_available": host.get("updates_available", 0),
        "ssh_running": host.get("ssh_running", False),
        "disk_used_percent": host.get("disk_used_percent", 0),
        "cert_days_remaining": host.get("cert_days_remaining", 999),
        "last_check_utc": host.get("last_check_utc", "unknown"),
    }


def host_priority(host):
    status_rank = {"down": 0, "warning": 1, "up": 2}

    return (
        status_rank.get(host.get("status"), 3),
        0 if not host.get("ssh_running") else 1,
        host.get("cert_days_remaining", 999),
        -host.get("updates_available", 0),
        -host.get("disk_used_percent", 0),
        host.get("customer", ""),
        host.get("host", ""),
    )


def load_hosts():
    hosts = []
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    for file in REPORT_DIR.glob("*.json"):
        try:
            with open(file, encoding="utf-8") as f:
                hosts.append(normalize_host(json.load(f)))
        except (OSError, json.JSONDecodeError) as exc:
            app.logger.warning("Skipping invalid report %s: %s", file, exc)

    return sorted(hosts, key=host_priority)


def build_summary(hosts):
    return {
        "total": len(hosts),
        "down": len([h for h in hosts if h["status"] == "down"]),
        "warnings": len([h for h in hosts if h["status"] == "warning"]),
        "needs_updates": len([h for h in hosts if h["updates_available"] > 0]),
        "ssh_failed": len([h for h in hosts if not h["ssh_running"]]),
        "disk_critical": len([h for h in hosts if h["disk_used_percent"] >= 90]),
        "cert_expiring": len([h for h in hosts if h["cert_days_remaining"] <= 30]),
    }


def generate_reports():
    subprocess.run(
        [
            sys.executable,
            str(PROJECT_DIR / "generate_fake_hosts.py"),
            "--count",
            str(FAKE_HOST_COUNT),
            "--report-dir",
            str(REPORT_DIR),
        ],
        check=False,
    )


def sync_hosts_to_postgres(hosts):
    if not hosts:
        return

    rows = [
        (
            h["host"],
            h["customer"],
            h["landscape"],
            h["role"],
            h["status"],
            h["cloud"],
            h["region"],
            h["os"],
            h["kernel"],
            h["sap_version"],
            h["memory_mb"],
            h["updates_available"],
            h["ssh_running"],
            h["disk_used_percent"],
            h["cert_days_remaining"],
            h["last_check_utc"],
        )
        for h in hosts
    ]

    sql = """
        INSERT INTO host_health (
            host,
            customer,
            landscape,
            role,
            status,
            cloud,
            region,
            os,
            kernel,
            sap_version,
            memory_mb,
            updates_available,
            ssh_running,
            disk_used_percent,
            cert_days_remaining,
            last_check_utc
        )
        VALUES %s
        ON CONFLICT (host)
        DO UPDATE SET
            customer = EXCLUDED.customer,
            landscape = EXCLUDED.landscape,
            role = EXCLUDED.role,
            status = EXCLUDED.status,
            cloud = EXCLUDED.cloud,
            region = EXCLUDED.region,
            os = EXCLUDED.os,
            kernel = EXCLUDED.kernel,
            sap_version = EXCLUDED.sap_version,
            memory_mb = EXCLUDED.memory_mb,
            updates_available = EXCLUDED.updates_available,
            ssh_running = EXCLUDED.ssh_running,
            disk_used_percent = EXCLUDED.disk_used_percent,
            cert_days_remaining = EXCLUDED.cert_days_remaining,
            last_check_utc = EXCLUDED.last_check_utc,
            last_seen = now();
    """

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            execute_values(cur, sql, rows)


def refresh_pipeline_loop():
    while True:
        generate_reports()
        hosts = load_hosts()
        sync_hosts_to_postgres(hosts)

        print(f"Generated and synced {len(hosts)} hosts to PostgreSQL")

        time.sleep(30)


@app.route("/")
def index():
    hosts = load_hosts()

    return render_template(
        "index.html",
        hosts=hosts,
        **build_summary(hosts),
    )


@app.route("/api/hosts")
def api_hosts():
    hosts = load_hosts()

    return jsonify({
        "hosts": hosts,
        "summary": build_summary(hosts),
    })


@app.route("/grafana")
def grafana_redirect():
    return """
    <html>
      <head>
        <meta http-equiv="refresh" content="0; url=http://localhost:3000">
      </head>
      <body>
        Redirecting to <a href="http://localhost:3000">Grafana</a>
      </body>
    </html>
    """


if __name__ == "__main__":
    init_db()

    generate_reports()
    hosts = load_hosts()
    sync_hosts_to_postgres(hosts)

    if REALTIME_FAKE_DATA:
        thread = threading.Thread(target=refresh_pipeline_loop, daemon=True)
        thread.start()

    app.run(host="0.0.0.0", debug=True, port=5000, use_reloader=False)