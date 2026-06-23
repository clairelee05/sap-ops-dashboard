import json
from pathlib import Path
from flask import Flask, render_template

app = Flask(__name__)

REPORT_DIR = Path("../reports/json")


@app.route("/")
def index():
    hosts = []

    for file in REPORT_DIR.glob("*.json"):
        with open(file) as f:
            hosts.append(json.load(f))

    total = len(hosts)
    down = len([h for h in hosts if h.get("status") != "up"])
    needs_updates = len([h for h in hosts if h.get("updates_available", 0) > 0])
    ssh_failed = len([h for h in hosts if not h.get("ssh_running")])

    return render_template(
        "index.html",
        hosts=hosts,
        total=total,
        down=down,
        needs_updates=needs_updates,
        ssh_failed=ssh_failed,
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)