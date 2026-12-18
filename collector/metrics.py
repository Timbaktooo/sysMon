import time
from pathlib import Path
from sensors import RaplSource

PROC = Path("/proc")
BASE_W = 20.0            # board + fans + K2000 (a guess until calibrated)
RAM_MAX_W = 3.0
HDD_IDLE_W, HDD_ACTIVE_W = 0.7, 1.8
PSU_EFF = 0.80

def cpu_times():
    out = {}
    for line in (PROC / "stat").read_text().splitlines():
        if line.startswith("cpu"):
            name, *v = line.split()
            v = [int(x) for x in v[:8]]
            out[name] = (sum(v), v[3] + v[4])   # total, idle + iowait
    return out

def cpu_load(prev, now):
    load = {}
    for name, (total, idle) in now.items():
        dt = total - prev[name][0]
        load[name] = 100 * (1 - (idle - prev[name][1]) / dt) if dt else 0.0
    return load

def ram_fraction():
    m = {}
    for line in (PROC / "meminfo").read_text().splitlines():
        key, value = line.split(":")
        m[key] = int(value.split()[0])
    return 1 - m["MemAvailable"] / m["MemTotal"]

def disk_busy_ms(dev="sda"):
    for line in (PROC / "diskstats").read_text().splitlines():
        f = line.split()
        if f[2] == dev:
            return int(f[12])
    raise ValueError(f"disk {dev} not found")

def estimate(cpu_w, ram, hdd_busy):
    parts = {
        "cpu": cpu_w,
        "board_gpu_fans": BASE_W,
        "ram": RAM_MAX_W * ram,
        "hdd": HDD_IDLE_W + (HDD_ACTIVE_W - HDD_IDLE_W) * hdd_busy,
    }
    dc = sum(parts.values())
    parts["psu_loss"] = dc / PSU_EFF - dc
    return parts

if __name__ == "__main__":
    rapl = RaplSource()
    cpu_prev, disk_prev, t_prev = cpu_times(), disk_busy_ms(), time.monotonic()
    while True:
        time.sleep(2)
        cpu_now, disk_now, t_now = cpu_times(), disk_busy_ms(), time.monotonic()
        load = cpu_load(cpu_prev, cpu_now)
        busy = min(1.0, (disk_now - disk_prev) / 1000 / (t_now - t_prev))
        parts = estimate(rapl.watts(), ram_fraction(), busy)
        print(f"load {load['cpu']:5.1f}% | total {sum(parts.values()):5.1f} W | "
              + " ".join(f"{k}={v:.1f}" for k, v in parts.items()))
        cpu_prev, disk_prev, t_prev = cpu_now, disk_now, t_now
