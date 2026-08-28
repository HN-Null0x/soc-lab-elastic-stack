# Building a Local SOC Lab From Scratch (Elastic Stack)

![Cover](cover.png)

A step-by-step guide to building a working SOC lab on a local Kali Linux VM
using the Elastic Stack — Elasticsearch, Kibana, Fleet Server, and Elastic
Agent — the same components used in real production SOC environments.

> Originally published on Medium: [Building a Local SOC Lab From Scratch](https://medium.com/@7ussein.91/building-a-local-soc-lab-from-scratch-a-step-by-step-guide-using-elastic-stack-727deb125c68)
> This repo has the runnable files (script + configs) referenced in that write-up.

## What this builds

A complete log pipeline: endpoints generate telemetry → Elastic Agent
collects it → Fleet Server manages the agents → Elasticsearch indexes
everything → Kibana gives you a searchable UI and dashboards on top.

| Component | Role |
|---|---|
| Elasticsearch | Storage and indexing engine |
| Kibana | UI for search, dashboards, and investigation |
| Fleet Server | Manages agents deployed across endpoints |
| Elastic Agent | Lightweight collector running on each endpoint |

## Prerequisites

- A Kali Linux VM (or any Debian-based Linux)
- Enough RAM to run Elasticsearch comfortably (heap is capped to 1GB below, but budget for more overall)
- Root/sudo access

## Setup

### 1. Install Elasticsearch

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y curl apt-transport-https gpg

curl -fsSL https://artifacts.elastic.co/GPG-KEY-elasticsearch | sudo gpg --dearmor -o /usr/share/keyrings/elasticsearch-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/elasticsearch-keyring.gpg] https://artifacts.elastic.co/packages/8.x/apt stable main" | sudo tee /etc/apt/sources.list.d/elastic-8.x.list

sudo apt update
sudo apt install -y elasticsearch
```

Save the auto-generated `elastic` superuser password shown at the end of
install — you'll need it for Kibana and there's no easy way to recover it later.

### 2. Cap the JVM heap (important on VMs)

Elasticsearch is memory-aggressive by default and will crash repeatedly on a
VM without a cap. Add the config in [`configs/heap.options`](configs/heap.options) to:

```
/etc/elasticsearch/jvm.options.d/heap.options
```

### 3. Start Elasticsearch and verify

```bash
sudo systemctl daemon-reload
sudo systemctl enable elasticsearch
sudo systemctl start elasticsearch
sudo systemctl status elasticsearch     # should show active (running)

curl -k -u elastic:YOUR_PASSWORD https://localhost:9200
```

If you lose the password:

```bash
sudo /usr/share/elasticsearch/bin/elasticsearch-reset-password -u elastic
```

### 4. Install and configure Kibana

```bash
sudo apt install -y kibana
sudo systemctl enable kibana
sudo systemctl start kibana

# Generate an enrollment token
sudo /usr/share/elasticsearch/bin/elasticsearch-create-enrollment-token -s kibana
```

Open `http://localhost:5601`, paste the enrollment token, then generate and
enter a verification code:

```bash
sudo /usr/share/elasticsearch/bin/kibana-verification-code
```

Log in with username `elastic` and the password from step 1.

### 5. Set up Fleet Server

In Kibana: **Management → Fleet → Add a new Fleet Server**.

- Name: `fleet-server`
- URL: `https://<Your_Machine_IP>:8220` (find your IP with `ip a`)

Generate the Fleet Server policy, copy the install command, and append
`--insecure` (needed because of the self-signed cert). Run it, confirm with
`Y`, and paste in the enrollment token from Kibana's **Enrollment Tokens** tab.

Your VM ends up playing both roles: the server running Elasticsearch/Kibana,
and an enrolled endpoint sending its own telemetry — completely normal for a
home lab.

### 6. Verify data is flowing

**Analytics → Discover**, select the **All Logs** data view. You should see
log records populating in real time.

Trigger a test event:

```bash
useradd ghost-detected
```

Then search in Discover:

```
process.name : useradd
```

Add `process.parent.args`, `event.action`, `event.dataset`, `host.ip`, and
`user.id` as columns to see the full context of the event.

### 7. Add an application integration (example: Apache)

**Management → Integrations** → search **Apache HTTP Server** → **Add Apache
HTTP Server**. Attach it to the existing **Fleet Server Policy** (since Apache
runs on the same machine). Verify with:

```
event.module : "apache"
```

Generate traffic by visiting `http://<Your_Machine_IP>` in a browser, then
re-run the query.

### 8. Ingest custom logs (example: VPN logs)

Custom log formats need an **ingest pipeline** to parse them into structured
fields.

1. Generate sample data with [`scripts/vpnlog.py`](scripts/vpnlog.py):

   ```bash
   mkdir -p ~/Downloads/scripts && cd ~/Downloads/scripts
   python3 vpnlog.py
   # -> Generated 500 VPN log entries in vpnlogs.log
   ```

2. In Kibana, go to **Stack Management → Ingest Pipelines → Create pipeline**,
   name it `vpnlogs`, and add two processors (see
   [`configs/ingest-pipeline-vpnlogs.json`](configs/ingest-pipeline-vpnlogs.json)
   for the exact Grok pattern and Date processor config):
   - **Grok**: parses `message` into `event.time_string`, `event.action`, `user.name`, `source.ip`, `vpn.client.ip`, `vpn.server.region`
   - **Date**: converts `event.time_string` → `@timestamp` (format `ISO8601`)

3. Add the **Custom Logs (Filestream)** integration, point it at the full
   path to `vpnlogs.log` (find it with `find ~ -name "vpnlogs.log"`), and set
   the ingest pipeline name to `vpnlogs`.

4. Verify in Discover with `event.dataset : *`, then add `host.ip`,
   `vpn.client.ip`, `user.name`, `source.ip`, `vpn.server.region`, `message`,
   and `log.file.path` as columns.

### 9. Build a dashboard

Save your Discover view (e.g. `VPNLOGS`), then in **Dashboards → Create
dashboard → Add from library**, pull it in. Add a **Line chart** visualization
with Timestamp on the x-axis and Count on the y-axis to see connection volume
over time — useful for spotting spikes/anomalies. An **Area chart** works well
for highlighting peak periods.

## License

MIT — feel free to use, adapt, or build on this for your own lab.
