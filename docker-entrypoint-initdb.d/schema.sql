CREATE TABLE IF NOT EXISTS host_health (
    host TEXT PRIMARY KEY,
    customer TEXT,
    status TEXT,
    os TEXT,
    kernel TEXT,
    memory_mb INTEGER,docker-entrypoint-initdb.d
    updates_available INTEGER,
    ssh_running BOOLEAN,
    disk_used_percent INTEGER,
    cert_days_remaining INTEGER,
    last_seen TIMESTAMP DEFAULT now()
);