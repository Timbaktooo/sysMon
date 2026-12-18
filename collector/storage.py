import os, sqlite3, time
from pathlib import Path
from sensors import RaplSource, temp_c
from metrics import cpu_times, cpu_load, ram_fraction, disk_busy_ms, estimate

DB = Path(os.getenv("DB_PATH", "/DATA/AppData/power-monitor/power.db"))
INTERVAL = 10

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions(
  boot_id TEXT PRIMARY KEY, started_at INTEGER, last_seen INTEGER);
CREATE TABLE IF NOT EXISTS readings(
  ts INTEGER, boot_id TEXT, seconds REAL, watts REAL, energy_wh REAL,
  cpu_w REAL, cpu_load REAL, cpu_temp REAL, hdd_temp REAL);
CREATE INDEX IF NOT EXISTS idx_readings_ts ON readings(ts);
"""

def boot_info():
    boot_id = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    for line in Path("/proc/stat").read_text().splitlines():
        if line.startswith("btime"):
            return boot_id, int(line.split()[1])

def main():
    DB.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB)
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript(SCHEMA)
    boot_id, started = boot_info()
    rapl = RaplSource()
    cpu_prev, disk_prev, t_prev = cpu_times(), disk_busy_ms(), time.monotonic()
    while True:
        time.sleep(INTERVAL)
        cpu_now, disk_now, t_now = cpu_times(), disk_busy_ms(), time.monotonic()
        secs = t_now - t_prev
        cpu_w = rapl.watts()
        busy = min(1.0, (disk_now - disk_prev) / 1000 / secs)
        watts = sum(estimate(cpu_w, ram_fraction(), busy).values())
        ts = int(time.time())
        with db:   # one transaction: both writes happen, or neither
            db.execute("INSERT INTO readings VALUES (?,?,?,?,?,?,?,?,?)",
                (ts, boot_id, secs, watts, watts * secs / 3600, cpu_w,
                 cpu_load(cpu_prev, cpu_now)["cpu"],
                 temp_c("k10temp"), temp_c("drivetemp")))
            db.execute("""INSERT INTO sessions VALUES (?,?,?)
                ON CONFLICT(boot_id) DO UPDATE SET last_seen=excluded.last_seen""",
                (boot_id, started, ts))
        print(f"saved {watts:.1f} W")
        cpu_prev, disk_prev, t_prev = cpu_now, disk_now, t_now

if __name__ == "__main__":
    main()
