import json
from pathlib import Path
import psycopg2

REPORT_DIR = Path("reports/json")

conn = psycopg2.connect(
    host="localhost",
    port=5432,
    dbname="sapdashboard",
    user="sapuser",
    password="sappass",
)

UPSERT_SQL = """
INSERT INTO host_health (
    host, customer, status, os, kernel, memory_mb,
    updates_available, ssh_running, disk_used_percent,
    cert_days_remaining, last_seen
)
VALUES (
    %(host)s, %(customer)s, %(status)s, %(os)s, %(kernel)s, %(memory_mb)s,
    %(updates_available)s, %(ssh_running)s, %(disk_used_percent)s,
    %(cert_days_remaining)s, now()
)
ON CONFLICT (host) DO UPDATE SET
    customer = EXCLUDED.customer,
    status = EXCLUDED.status,
    os = EXCLUDED.os,
    kernel = EXCLUDED.kernel,
    memory_mb = EXCLUDED.memory_mb,
    updates_available = EXCLUDED.updates_available,
    ssh_running = EXCLUDED.ssh_running,
    disk_used_percent = EXCLUDED.disk_used_percent,
    cert_days_remaining = EXCLUDED.cert_days_remaining,
    last_seen = now();
"""

count = 0

with conn:
    with conn.cursor() as cur:
        for file in REPORT_DIR.glob("*.json"):
            data = json.loads(file.read_text())
            cur.execute(UPSERT_SQL, data)
            count += 1

conn.close()

print(f"Loaded {count} hosts into PostgreSQL.")