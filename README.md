# sysMon

**A self-hosted, real-time power, electricity-cost and temperature monitoring dashboard for a Debian home server.**

<p align="center">
  <a href="https://github.com/Timbaktooo/sysMon">
    <img src="https://img.shields.io/badge/version-v0.1.1-orange?style=for-the-badge&label=PRE--RELEASE" alt="Version v0.1.1">
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge" alt="MIT License">
  </a>
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.13">
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/Debian-13-A81D33?style=for-the-badge&logo=debian&logoColor=white" alt="Debian 13">
</p>

<p align="center">
  <a href="https://www.linkedin.com/in/omjalela/">
    <img src="https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white" alt="Connect on LinkedIn">
  </a>
  <a href="https://github.com/Timbaktooo/sysMon">
    <img src="https://img.shields.io/badge/GitHub-View%20Repository-181717?style=for-the-badge&logo=github&logoColor=white" alt="View on GitHub">
  </a>
</p>

---

## Dashboard Preview

![sysMon Dashboard](docs/screenshot-dashboard.png)

---

## Why sysMon?

A home server consumes electricity continuously, but knowing how much it actually costs to run is not always straightforward.

I wanted to build something that could monitor my Debian home server, estimate its electricity consumption, track its operating temperatures and translate its energy usage into an actual electricity cost in Indian rupees.

**sysMon started as a way to answer a simple question: How much does running my server actually cost?**

It has also become a practical learning project for exploring Linux internals, hardware telemetry, backend development, Docker, databases and full-stack engineering.

The longer-term objective is more interesting: compare software-estimated power consumption against independently measured wall power and determine how accurate a software prediction model can become.

## Features

The following functionality is implemented in v0.1.1.

| Feature | Description |
|---|---|
| Power monitoring | Estimates total server power using CPU package power and hardware assumptions. |
| CPU telemetry | Reads CPU package power through Linux RAPL. |
| Temperature monitoring | Tracks CPU and HDD temperatures. |
| System utilization | Reads CPU load, RAM usage and disk activity as power-model inputs. Only CPU load is stored today. |
| Historical storage | Persists readings in SQLite using WAL mode. |
| Electricity costing | Calculates estimated server electricity costs using Mumbai residential tariffs. |
| Live dashboard | Displays power, energy, cost and temperatures with Chart.js. |
| Historical charts | Visualizes power and temperature readings over time. |
| Session tracking | Records each boot as a session using boot IDs and heartbeats. Stored in the database, not yet shown in the dashboard. |
| Stale-data detection | Detects collector interruptions through reading timestamps. |
| Containerized deployment | Runs using Docker Compose with separate collector and API services. |

## Project Vision: Estimate vs Measured

The central research question behind sysMon is:

**How accurately can a software model predict the actual electricity consumption of a server?**

Currently, sysMon uses one power source:

**1. Estimation source — Implemented**

A software-based model using measured CPU package power from Linux RAPL and assumed power consumption for the remaining hardware components.

**2. Measurement source — Planned**

An independent power measurement system connected to the server's power supply.

Potential implementations:

- ESP32 with a PZEM-004T energy-metering module.
- ESP-based smart plug running Tasmota or ESPHome.

An ESP-based smart plug is the preferred safer direction because it avoids requiring custom mains wiring.

> **Electrical safety:** Any installation involving mains wiring must be designed and performed by a qualified person. Do not experiment with exposed mains connections.

Both sources will eventually run alongside each other on the same server. Every reading will be stored with a source identifier.

This will make it possible to compare estimated watts against actual measured watts over time.

If the prediction model is insufficiently accurate, the improvement process will be:

1. Calibrate the assumed hardware power constants.
2. Collect paired system telemetry and measured power readings.
3. Fit a regression model using the collected data.
4. Evaluate whether a machine learning model provides meaningful improvements.
5. Validate improvements using a time-based train/test split.

The objective is not to claim that the estimate is accurate before measuring it. The objective is to measure how accurate it actually is.

## Architecture

```text
 Linux sensors (/sys, /proc)
          |
          v
 +-------------------+     writes every 10 s     +------------------------+
 | Collector         | ------------------------> | SQLite (WAL mode)      |
 | Python container  |                           | host folder volume     |
 +-------------------+                           +------------------------+
                                                             |
                                                             | reads (read-only connection)
                                                             v
 +-------------------+     HTTP, port 1025       +------------------------+
 | Browser           | <------------------------ | API container          |
 | Chart.js          |   dashboard + JSON        | FastAPI + tariff engine|
 +-------------------+                           +------------------------+
```

### Why two containers?

sysMon separates hardware collection from application serving.

| Container | Responsibility |
|---|---|
| Collector | Reads Linux hardware and system telemetry, estimates power and writes readings to SQLite. |
| API | Reads stored data, calculates electricity costs and serves the dashboard and API. |

This separation is intentional.

The collector requires access to specific host hardware interfaces. The API does not need those permissions.

Keeping them separate allows the network-facing application to retain Docker's default security restrictions while granting the collector only the additional permissions currently required for telemetry access.

The long-term architecture will use one codebase with a pluggable power-source interface rather than maintaining separate long-lived branches for different measurement sources.

## Power Estimate and Cost Model

### Power estimation

sysMon combines measured CPU package power with assumed hardware consumption.

The current formula is:

$$
P_{total} = \frac{P_{CPU} + P_{board} + P_{RAM} + P_{HDD}}{\eta_{PSU}}
$$

Where:

| Component | Power assumption |
|---|---:|
| CPU package | Measured using RAPL |
| Motherboard, fans and idle GPU | 20 W |
| RAM | Up to 3 W |
| HDD | 0.7–1.8 W |
| PSU efficiency | 80% |

Only CPU package power is directly measured. The remaining component values are assumptions.

Typical observed model estimates:

- Idle server: approximately 39 W.
- CPU package power at idle: approximately 10 W.
- CPU package power under full load: approximately 44 W.

These are characteristics of the tested hardware and configuration, not universal benchmarks.

### Electricity cost calculation

The tariff engine models Adani Electricity Mumbai residential LT I(B) tariffs, effective from 1 April 2026.

| Monthly energy slab | Energy charge (₹/unit) | PPCA, Nov 2026 (₹/unit) |
|---|---:|---:|
| 0–100 units | 2.65 | 0.53 |
| 101–300 units | 5.85 | 1.17 |
| 301–500 units | 7.10 | 1.38 |
| Above 500 units | 8.35 | 1.52 |

Additional modeled charges:

| Charge | Value |
|---|---:|
| Wheeling charge | ₹2.28/unit |
| Fixed charge | ₹90 / ₹135 / ₹135 / ₹160 |
| Electricity duty | 16% |
| Sale tax | ₹0.3594/unit |

The tariff engine calculates the household bill using the applicable modeled charges and slab rates.

Rather than assigning the server an average electricity rate, sysMon calculates its marginal cost:

$$
C_{server} = \mathrm{Bill}(U_{home} + U_{server}) - \mathrm{Bill}(U_{home})
$$

Where:

- $U_{home}$ is the household's monthly consumption.
- $U_{server}$ is the server's energy consumption.
- $\mathrm{Bill}(U)$ is the modeled electricity bill at consumption $U$.

This accounts for the fact that additional server consumption may fall into a different electricity slab.

Today's server cost is calculated as its share of the current month's modeled server cost.

**Tariff validation:** The current implementation reproduces a real November 2026 electricity bill of ₹1,702.04 exactly.

**Important:** The current model does not account for every possible billing adjustment. In particular, the daytime rebate and changing monthly PPCA are not modeled.

## Quick Start

### Prerequisites

- Debian-based Linux server.
- Docker Engine.
- Docker Compose plugin.
- Linux RAPL support.
- Supported CPU and temperature sensor interfaces.
- Sufficient permissions for the collector to access the required host telemetry.

Tested on an AMD Ryzen 5 3500X (ASUS PRIME A520M-K, 8 GB RAM, SATA HDD) running Debian 13 with kernel 6.12.

### 1. Load required kernel modules

Load the modules required for RAPL and HDD temperature monitoring:

```bash
sudo modprobe intel_rapl_msr
sudo modprobe drivetemp
```

Make them persistent across reboots:

```bash
sudo tee /etc/modules-load.d/sysmon.conf <<EOF
intel_rapl_msr
drivetemp
EOF
```

Note: RAPL availability depends on the processor and kernel. The module name does not guarantee support on every AMD or Intel system.

### 2. Clone the repository

```bash
git clone https://github.com/Timbaktooo/sysMon.git
cd sysMon
```

### 3. Create the database directory

```bash
sudo mkdir -p /DATA/AppData/power-monitor
```

The containers run as root and create the database files in this folder.

### 4. Configure and start

```bash
docker compose up -d --build
```

### 5. Open the dashboard

Navigate to:

```text
http://<server-ip>:1025
```

API documentation:

```text
http://<server-ip>:1025/docs
```

### 6. Check container status

```bash
docker compose ps
```

View logs:

```bash
docker compose logs -f
```

Stop the application:

```bash
docker compose down
```

## Configuration

| Setting | Default | Description |
|---|---|---|
| `TZ` | `Asia/Kolkata` | Application timezone. |
| `DB_PATH` | Container database path | Location of the SQLite database. |
| `BASE_UNITS` | Set in `docker-compose.yml` | Your household's monthly units (kWh) without the server, used for the marginal cost calculation. |

The database is persisted through a host directory volume:

```text
/DATA/AppData/power-monitor
```

Tariff rates are constants at the top of `api/tariff.py`; edit them to model a different provider or month.

Refer to `docker-compose.yml` for the actual container paths and environment configuration.

## API Reference

The FastAPI application exposes the following endpoints.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/live` | Returns the latest reading and `age_s` for stale-data detection. |
| GET | `/api/history?minutes=` | Returns historical readings for the requested time window. |
| GET | `/api/summary` | Returns today's and current month's energy consumption and estimated cost. |
| GET | `/docs` | Interactive API documentation. |
| GET | `/` | Serves the dashboard. |

### Live response

The live endpoint includes the latest telemetry reading and its age.

The `age_s` field allows the dashboard to distinguish fresh readings from stale data.

If the collector stops reporting, the dashboard displays a collector-offline state instead of presenting old readings as live data.

## Project Structure

```text
sysMon/
├── collector/
│   ├── sensors.py          # RAPL and hwmon readers
│   ├── metrics.py          # CPU, RAM and disk metrics, power model
│   └── storage.py          # SQLite storage and session heartbeat
├── api/
│   ├── main.py             # FastAPI app and endpoints
│   ├── tariff.py           # Electricity tariff engine
│   ├── index.html          # Dashboard page
│   └── requirements.txt    # Python dependencies
├── docs/
│   ├── screenshot-dashboard.png
│   └── accuracy-report.md  # Planned, not written yet
├── Dockerfile
├── docker-compose.yml
├── README.md
├── CHANGELOG.md
└── LICENSE
```

## Engineering Notes and Lessons Learned

Some of the most valuable parts of building sysMon have been solving problems that are not immediately obvious when developing inside containers.

**1. RAPL access and container security**

Docker restricts access to certain powercap interfaces through masked paths and its default AppArmor profile.

The current implementation scopes the required security relaxation to the collector container using `apparmor=unconfined` and `systempaths=unconfined`.

The network-facing API container retains Docker's default restrictions.

**2. SQLite WAL permissions**

SQLite WAL mode requires the database directory to be writable, including for connections that primarily perform reads.

The shared volume permissions therefore matter just as much as the database file permissions.

**3. Timezone handling**

Containers default to UTC.

Without explicit timezone configuration, a dashboard calculating today's usage could reset at 05:30 IST instead of midnight.

sysMon configures `TZ=Asia/Kolkata` and `/etc/localtime` to maintain consistent local-time reporting.

**4. Monotonic timing**

The collector uses Python's `time.monotonic()` for sampling intervals.

Wall-clock time can jump following NTP synchronization. Monotonic timing avoids using those clock adjustments to calculate elapsed intervals.

**5. RAPL energy counter wraparound**

RAPL exposes energy counters that can wrap around.

The collector handles counter rollover using modulo arithmetic instead of treating it as a sudden negative energy change.

**6. Reproducible deployment**

Moving a Python virtual environment can break it because virtual environments contain absolute paths.

Docker images and `requirements.txt` provide a more reproducible deployment environment.

**7. Stale-data detection**

A successful API response does not necessarily mean the collector is running.

The `age_s` field on `/api/live` allows the frontend to detect stale telemetry and communicate the actual state of the collector.

## Security Notes

sysMon is designed for a self-hosted, trusted LAN environment.

Current security decisions:

- Docker's default restrictions are retained for the network-facing API container.
- The collector receives additional permissions for hardware telemetry access.
- RAPL access is restricted inside containers through masked paths and AppArmor.
- Both containers have configured memory limits of 128 MB.
- Docker services use `restart: unless-stopped`.
- Container logs use rotation settings.

**Important security limitations:**

- There is currently no authentication.
- The dashboard and API should only be exposed to a trusted LAN.
- Docker-published ports can bypass ordinary UFW rules.
- The API container currently runs as root because of shared SQLite WAL file permissions.
- The collector's relaxed AppArmor configuration is broader than the intended long-term permission model.

Do not expose port 1025 directly to the public internet.

## Known Limitations

The following limitations are known and intentionally documented.

| Area | Current limitation |
|---|---|
| Power accuracy | Estimates have not yet been calibrated against an independent power meter. |
| Hardware assumptions | Board, RAM and HDD power are estimated using fixed assumptions. |
| Processor support | The current implementation assumes an AMD CPU and the available AMD telemetry interfaces. |
| Disk identification | The collector assumes the monitored disk is `sda`. |
| Tariff accuracy | The 09:00–17:00 daytime rebate is not modeled. |
| Tariff updates | Monthly PPCA changes are not automatically incorporated. |
| Authentication | No login or user-management system. |
| Configuration | Household monthly consumption (`BASE_UNITS`) is configured manually. |
| API permissions | The API container runs as root to accommodate SQLite WAL sharing. |
| Automated testing | No automated test suite is currently implemented. |

These limitations will be addressed incrementally rather than hidden behind claims of production readiness.

## Roadmap and Release Plan

The roadmap separates implemented functionality from proposed development.

### v0.2.0 — Expanded Telemetry and Analytics

- [ ] Per-core CPU utilization.
- [ ] RAM and zram monitoring.
- [ ] Disk I/O and disk usage.
- [ ] Network RX/TX statistics.
- [ ] System uptime.
- [ ] Per-container statistics.
- [ ] Daily and monthly kWh and rupee bar charts.
- [ ] Component-level power breakdown chart.
- [ ] Uptime and session history with individual session costs.
- [ ] Projected monthly electricity bill.
- [ ] Tariff engine unit tests, including real-bill validation.
- [ ] GitHub Actions CI.

### v0.3.0 — Power Source Architecture

- [ ] Introduce a pluggable power-source interface.
- [ ] Add a source identifier column to the readings database.
- [ ] Add a settings page for power calibration.
- [ ] Configurable baseline watts.
- [ ] Configurable PSU efficiency.
- [ ] Configurable tariff and PPCA settings.
- [ ] Persist settings in SQLite.

### v0.4.0 — Physical Power Measurement

- [ ] Integrate an ESP32-based measurement source.
- [ ] Support actual wall-power readings.
- [ ] Store measurements alongside software estimates.

### v0.5.0 — Estimate vs Measured Dashboard

- [ ] Display estimated and measured power together.
- [ ] Visualize prediction error over time.
- [ ] Add comparison statistics.
- [ ] Track energy differences between both sources.

### v0.6.x — Prediction Model Improvements

- [ ] Calibrate assumed component power constants.
- [ ] Collect paired system telemetry and measured power.
- [ ] Evaluate regression-based prediction.
- [ ] Investigate machine learning where justified by the data.
- [ ] Revalidate improvements against independently measured readings.

### Later Releases — Infrastructure and Integrations

- [ ] Model time-of-day electricity rebates.
- [ ] Add tariff plugins for Tata Power, BEST and MSEDCL.
- [ ] Run the API as a non-root user.
- [ ] Develop a custom AppArmor profile allowing only required powercap access.
- [ ] Optional login or HTTPS reverse-proxy support.
- [ ] Tailscale remote access.
- [ ] Data retention and historical downsampling.
- [ ] Automated database backups.
- [ ] Telegram and email alerts.
- [ ] Prometheus/Grafana export.
- [ ] WebSocket-based live updates.

### v1.0.0 — Stable Release Criteria

sysMon will only be considered feature-complete when all of the following conditions are satisfied:

- [ ] Expanded telemetry, analytics charts and session history are implemented.
- [ ] A persistent settings and calibration page exists.
- [ ] Automated tests and GitHub Actions CI pass.
- [ ] The ESP32 measurement source works reliably.
- [ ] The estimate-versus-measured validation report is published.
- [ ] The prediction model receives an honest assessment based on measured results.

## Accuracy Validation Plan

The accuracy evaluation is one of the most important milestones of this project.

The validation process will involve running both power sources simultaneously on the same server for at least one week.

Test conditions will include:

| Workload | Objective |
|---|---|
| Idle | Evaluate baseline prediction accuracy. |
| Load | Observe prediction behavior under sustained CPU activity. |
| Mixed | Evaluate behavior under varying system workloads. |

The final report will include:

| Metric | Purpose |
|---|---|
| MAE | Mean absolute difference between estimated and measured watts. |
| RMSE | Penalizes larger prediction errors. |
| MAPE | Expresses average percentage error. |
| Total energy error (kWh) | Measures accumulated energy prediction difference. |

The accuracy target has not yet been decided.

Results will be published in:

```text
docs/accuracy-report.md
```

The report will include the testing methodology, workload conditions, measured results, error statistics and an honest conclusion about the model's performance.

The goal is to establish accuracy through measurement, not assumption.

## Version and Status

<p>
  <img src="https://img.shields.io/badge/Current-v0.1.1-orange?style=flat-square" alt="Current version">
  <img src="https://img.shields.io/badge/Status-Pre--release-yellow?style=flat-square" alt="Pre-release status">
</p>

sysMon is currently at **v0.1.1**.

It is an actively developing personal engineering project and is not yet feature-complete.

| Version | Date | Release type | Changes |
|---|---|---|---|
| v0.1.0 | 2026-12-19 | Initial release | Collector, SQLite storage, API, dashboard, tariff engine and Docker deployment. |
| v0.1.1 | 2026-12-19 | Documentation release | README, CHANGELOG, MIT license, API version metadata and accuracy-focused roadmap. |
| v0.2.0 | Planned | Feature release | Expanded telemetry, analytics and automated testing. |
| v0.3.0 | Planned | Architecture release | Pluggable power-source interface and persistent settings. |
| v0.4.0 | Planned | Measurement release | ESP32 measurement integration. |
| v0.5.0 | Planned | Comparison release | Estimated versus measured dashboard. |
| v0.6.x | Planned | Model improvement | Calibration and predictive model evaluation. |
| v1.0.0 | Planned | Stable release | Completion of the defined stability and accuracy criteria. |

For detailed changes, see [CHANGELOG.md](CHANGELOG.md).

## Contributing

sysMon is primarily a personal learning and portfolio project, but constructive feedback, bug reports and technical suggestions are welcome.

If you find an issue:

1. Check whether it has already been reported.
2. Open a GitHub issue with reproduction steps.
3. Include relevant logs and environment information.
4. Clearly distinguish observed behavior from assumptions.

For larger changes, please discuss the proposed approach before submitting a pull request.

## License

sysMon is released under the **MIT License**.

See [LICENSE](LICENSE) for the full license text.

---

<p align="center">
  <strong>sysMon</strong>
  <br>
  Built to understand what a home server really costs to run.
  <br><br>
  <a href="https://github.com/Timbaktooo">GitHub</a> ·
  <a href="https://www.linkedin.com/in/omjalela/">LinkedIn</a>
</p>
