#!/usr/bin/env python3
"""Generate realistic fake SAP landscape host JSON files for the dashboard.

Usage:
  python generate_fake_hosts.py --count 75
  HOST_COUNT=100 python generate_fake_hosts.py
"""

import argparse
import json
import os
import random
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_REPORT_DIR = BASE_DIR / "reports" / "json"

OS_OPTIONS = [
    ("Ubuntu 24.04", "6.8.0-55-generic"),
    ("Ubuntu 22.04", "5.15.0-126-generic"),
    ("RHEL 9.5", "5.14.0-503.38.1.el9_5.x86_64"),
    ("RHEL 8.10", "4.18.0-553.34.1.el8_10.x86_64"),
    ("SLES 15 SP5", "5.14.21-150500.55.52-default"),
]
CUSTOMERS = [
    "Acme Pharma", "BlueWave Retail", "Contoso Manufacturing", "Delta Utilities",
    "Evergreen Foods", "Fabrikam Energy", "Globex Logistics", "Northwind Health",
]
LANDSCAPES = ["DEV", "QA", "UAT", "PRD", "DR"]
SAP_ROLES = ["app", "db", "web", "central-services", "router", "hdb"]
REGIONS = ["us-west-2", "us-east-1", "eu-central-1", "ap-northeast-2"]
CLOUDS = ["AWS", "Azure", "GCP"]
SAP_VERSIONS = ["S/4HANA 2021", "S/4HANA 2022", "S/4HANA 2023", "NetWeaver 7.50", "BW/4HANA 2021"]


def weighted_status() -> str:
    return random.choices(
        population=["up", "warning", "down"],
        weights=[78, 16, 6],
        k=1,
    )[0]


def build_host(i: int) -> dict:
    os_name, kernel = random.choice(OS_OPTIONS)
    status = weighted_status()
    ssh_running = status != "down" and random.choices([True, False], weights=[92, 8], k=1)[0]
    updates_available = random.choices(
        population=list(range(0, 46)),
        weights=[18] + [5] * 5 + [3] * 15 + [2] * 25,
        k=1,
    )[0]
    cert_days_remaining = random.choices(
        population=list(range(-15, 181)),
        weights=[2] * 15 + [8] * 15 + [4] * 30 + [2] * 136,
        k=1,
    )[0]
    disk_used_percent = random.choices(
        population=list(range(25, 99)),
        weights=[4] * 45 + [3] * 15 + [2] * 8 + [6] * 6,
        k=1,
    )[0]

    customer = random.choice(CUSTOMERS)
    landscape = random.choice(LANDSCAPES)
    role = random.choice(SAP_ROLES)
    host_name = f"{customer.split()[0].lower()}-{landscape.lower()}-{role}-{i:04}"

    return {
        "host": host_name,
        "customer": customer,
        "landscape": landscape,
        "role": role,
        "status": status,
        "cloud": random.choice(CLOUDS),
        "region": random.choice(REGIONS),
        "os": os_name,
        "kernel": kernel,
        "sap_version": random.choice(SAP_VERSIONS),
        "memory_mb": random.choice([8192, 16384, 32768, 65536, 131072]),
        "updates_available": updates_available,
        "ssh_running": ssh_running,
        "disk_used_percent": disk_used_percent,
        "cert_days_remaining": cert_days_remaining,
        "last_check_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate fake SAP host dashboard JSON data")
    parser.add_argument("--count", type=int, default=int(os.environ.get("HOST_COUNT", "75")), help="number of hosts to create, default 75")
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR, help="output directory for host JSON files")
    parser.add_argument("--seed", type=int, default=None, help="optional random seed for repeatable data")
    parser.add_argument("--keep-existing", action="store_true", help="do not delete old JSON files first")
    args = parser.parse_args()

    if not 1 <= args.count <= 5000:
        raise SystemExit("--count must be between 1 and 5000")

    if args.seed is not None:
        random.seed(args.seed)

    args.report_dir.mkdir(parents=True, exist_ok=True)
    if not args.keep_existing:
        for old_file in args.report_dir.glob("*.json"):
            old_file.unlink()

    for i in range(1, args.count + 1):
        host = build_host(i)
        with open(args.report_dir / f"{host['host']}.json", "w", encoding="utf-8") as f:
            json.dump(host, f, indent=2)

    print(f"Generated {args.count} fake host reports in {args.report_dir}")


if __name__ == "__main__":
    main()
