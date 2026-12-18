# sysMon: Power Monitor

A self-hosted power, cost and temperature dashboard for a Debian home server.

> **Status:** early development. The collector, API and first dashboard work. Wattage is an **estimate** and has not been calibrated against a meter.

## Features

- CPU package power from Linux RAPL
- Estimated total draw (board, fans, GPU, RAM, HDD and PSU loss)
- CPU and HDD temperatures
- History stored in SQLite, so it survives reboots
- Web dashboard with live cards and a chart
- Energy and cost for today and this month

## How it works

```
sensors (/sys, /proc) -> collector (root) -> SQLite -> FastAPI -> browser
```

The collector saves one reading every 10 seconds. The API only reads the database.

## Power model

```
DC load = CPU (measured) + base + RAM + HDD
Total   = DC load / PSU efficiency
```

| Constant | Value | Source |
|---|---|---|
| Board, fans, GPU | 20 W | Assumed |
| RAM | up to 3 W | Assumed |
| HDD | 0.7 to 1.8 W | Assumed |
| PSU efficiency | 80% | Assumed |

## Hardware tested

- AMD Ryzen 5 3500X, ASUS PRIME A520M-K, 8 GB RAM, 500 GB SATA HDD, Quadro K2000
- Debian 13, kernel 6.12
- Drivers: `intel_rapl_msr` (also used for AMD), `k10temp`, `drivetemp`

The code assumes the disk is `sda` and the CPU is AMD.

## Setup

```bash
git clone https://github.com/Timbaktooo/sysMon.git
cd sysMon

sudo apt install -y python3-venv
printf 'drivetemp\nnct6775\n' | sudo tee /etc/modules-load.d/sensors.conf
sudo systemctl restart systemd-modules-load

python3 -m venv api/.venv
api/.venv/bin/pip install -r api/requirements.txt
```

`nct6775` is specific to the motherboard's sensor chip and is not needed by the dashboard.

## Run

Terminal 1, the collector:

```bash
sudo python3 collector/storage.py
```

Terminal 2, the API:

```bash
cd api
sudo RATE_PER_KWH=10 .venv/bin/uvicorn main:app --host 0.0.0.0 --port 1025
```

Open `http://<server-ip>:1025`.

The database is created at `/DATA/AppData/power-monitor/power.db`. Set `DB_PATH` to change it, for both programs.

## API

| Endpoint | Returns |
|---|---|
| `GET /api/live` | Latest reading and its age in seconds |
| `GET /api/history?minutes=15` | Readings for the chart |
| `GET /api/summary` | kWh and cost for today and this month |
| `GET /docs` | Interactive API documentation |

## Limitations

- Cost uses one flat rate, not real tariff slabs.
- There is no login. Do not expose the port to the internet.
- The API currently runs as root.

## Roadmap

- [ ] Slab-based tariff engine
- [ ] Docker and Docker Compose, with start on boot
- [ ] Session log and daily/monthly charts
- [ ] CPU load, RAM, network and container stats on the dashboard
- [ ] Calibration settings
- [ ] Real power measurement with an ESP32 or smart plug
