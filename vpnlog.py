"""
Generates sample VPN connection logs for testing an Elasticsearch
ingest pipeline (Grok + Date processors). Writes 500 fake log lines
to vpnlogs.log in the current directory.

Usage:
    python3 vpnlog.py
"""

import random
import datetime

actions = ["login", "logout", "failed"]
users = ["alice", "bob", "charlie", "david", "eve", "hussein", "admin", "john"]
source_ips = [
    "203.0.113.1", "198.51.100.5", "192.0.2.10", "185.220.101.3",
    "45.33.32.156", "172.16.0.5", "10.0.0.1", "91.108.4.1",
]
client_ips = ["10.8.0.2", "10.8.0.3", "10.8.0.4", "10.8.0.5", "10.8.0.6"]
regions = ["US-East", "US-West", "EU-West", "EU-Central", "Asia-Pacific"]

logs = []
base_time = datetime.datetime.utcnow()

for i in range(500):
    timestamp = base_time - datetime.timedelta(seconds=random.randint(0, 86400))
    timestamp_str = timestamp.strftime("%Y-%m-%dT%H:%M:%S")
    action = random.choice(actions)
    user = random.choice(users)
    source_ip = random.choice(source_ips)
    client_ip = random.choice(client_ips)
    region = random.choice(regions)
    log = f"{timestamp_str} {action} {user} @{source_ip} {client_ip} {region}"
    logs.append(log)

with open("vpnlogs.log", "w") as f:
    for log in logs:
        f.write(log + "\n")

print(f"Generated {len(logs)} VPN log entries in vpnlogs.log")
