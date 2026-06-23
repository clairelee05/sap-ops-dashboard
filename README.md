# SAP Operations Dashboard

## Repository Structure

```text
.
├── inventory.ini
├── playbooks/
├── reports/
│   └── json/
├── dashboard/
│   ├── app.py
│   ├── requirements.txt
│   └── templates/
└── README.md
```

---

# Playbooks

## generate_dashboard_data.yml

Collects host information and generates JSON files used by the dashboard.

The playbook:

* Connects to all hosts in the inventory
* Collects system facts
* Checks disk information
* Checks available package updates
* Checks whether SSH is running
* Creates a JSON file for each host

Example output:

```text
reports/json/node1.json
reports/json/node2.json
reports/json/node3.json
```

---

## preflight_checks.yml

Performs validation before maintenance or patching.

Checks include:

* Host connectivity
* Minimum memory requirements
* Available disk space

Purpose:

Ensure systems are healthy enough before making changes.

---

## remediate_packages.yml

Ensures required baseline packages are installed.

Example packages:

```yaml
required_packages:
  - openssh-server
  - sudo
  - python3
  - curl
```

Purpose:

Keep all systems compliant with a baseline configuration.

---

## check_patch_compliance.yml

Checks whether hosts have pending package updates.

Purpose:

Identify systems that need patching.

Potential dashboard usage:

* Number of hosts requiring updates
* Patch compliance reporting

---

## check_cert_expiry.yml

Checks certificate expiration dates.

Purpose:

Identify certificates that need renewal before they expire.

Potential dashboard usage:

* Certificates expiring in 30 days
* Certificates expiring in 60 days
* Expired certificates

---

## batch_patch.yml

Performs operating system patching in controlled groups.

Purpose:

Avoid patching every server simultaneously.

This reduces operational risk during maintenance windows.

---

# Dashboard

The dashboard is a simple Flask application.

## How It Works

Step 1:

Ansible collects information from managed hosts.

```text
Ansible
    ↓
Managed Hosts
```

Step 2:

Ansible generates JSON report files.

```text
reports/json/node1.json
reports/json/node2.json
reports/json/node3.json
```

Step 3:

Flask reads the JSON files.

```text
Flask
    ↓
JSON Reports
```

Step 4:

The dashboard displays the data in a web page.

```text
Browser
    ↓
Dashboard
```

---

## Current Dashboard Metrics

The dashboard currently displays:

* Total hosts
* Host status
* Operating system
* Kernel version
* Memory
* Available package updates
* SSH status
* Disk information

---

# Running the Dashboard

Generate fresh dashboard data:

```bash
ansible-playbook -i inventory.ini playbooks/generate_dashboard_data.yml
```

Start Flask:

```bash
cd dashboard
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

---

# Future Enhancements

Possible additions:

* Patch compliance reporting
* Certificate expiration tracking
* SAP service monitoring
* HANA database health checks
* Backup validation
* Customer filtering
* Historical trends
* Grafana integration
* PostgreSQL backend

