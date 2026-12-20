# Changelog

All notable changes to **sysMon** are documented in this file.

This project follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

The project is currently in pre-release development. Unreleased work and planned functionality are tracked in the [README roadmap](README.md#roadmap-and-release-plan).

## [Unreleased]

### Added
- Per-core CPU load, stored as JSON in a new `cpu_cores` column and shown as bars on the dashboard.
- Automatic database migration: existing databases gain the `cpu_cores` column when the collector starts.
- `/api/live` now returns `cpu_cores` (a list of percentages, or `null` for readings recorded before this change).

### Fixed
- Dashboard chart lines now break across gaps in readings (for example after a reboot) instead of drawing a misleading straight line.

## [0.1.1] - 2026-12-19

### Added
- Comprehensive project README with architecture, setup instructions, API documentation and engineering decisions.
- CHANGELOG following the Keep a Changelog format.
- MIT License.
- API version metadata.
- Documented project roadmap covering planned releases from v0.2.0 through v1.0.0.
- Defined the long-term estimate-versus-measured power validation strategy.
- Documented the planned ESP32 measurement source and pluggable power-source architecture.
- Established the accuracy validation methodology, including MAE, RMSE, MAPE and total energy error.
- Documented known limitations, security considerations and hardware assumptions.

### Changed
- Clarified the project's pre-release status and v1.0.0 completion criteria.
- Separated currently implemented functionality from proposed roadmap features.

## [0.1.0] - 2026-12-19

### Added
- Initial release of sysMon.
- Python-based hardware telemetry collector.
- CPU package power collection using Linux RAPL.
- CPU temperature monitoring through `k10temp`.
- HDD temperature monitoring through `drivetemp`.
- CPU load collection through `/proc/stat`.
- RAM usage collection through `/proc/meminfo`.
- Disk busy-time monitoring through `/proc/diskstats`.
- Software-based total power estimation using measured CPU power and assumed hardware constants.
- SQLite historical storage using Write-Ahead Logging (WAL) mode.
- Readings table for power, energy, CPU power, load and temperature data.
- Session tracking using boot IDs and last-seen heartbeats.
- FastAPI backend.
- Live telemetry endpoint: `GET /api/live`.
- Historical readings endpoint: `GET /api/history`.
- Today and month-to-date energy and electricity-cost summary endpoint: `GET /api/summary`.
- Interactive API documentation through `/docs`.
- Single-page dashboard using HTML and Chart.js.
- Dark dashboard interface with live power, energy, cost and temperature cards.
- Historical power and temperature charts.
- Five-second dashboard polling.
- Stale-data detection and collector-offline status.
- Adani Electricity Mumbai LT I(B) residential tariff calculation.
- Marginal electricity-cost calculation based on household consumption.
- Validation against a real November 2026 electricity bill.
- Docker-based deployment using Docker Compose.
- Separate collector and API containers.
- Persistent SQLite storage through a host directory volume.
- Container restart policies, memory limits and log rotation.
- Asia/Kolkata timezone configuration.

---

[Unreleased]: https://github.com/Timbaktooo/sysMon/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/Timbaktooo/sysMon/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/Timbaktooo/sysMon/releases/tag/v0.1.0
