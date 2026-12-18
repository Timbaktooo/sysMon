import time
from pathlib import Path

HWMON = Path("/sys/class/hwmon")
RAPL = Path("/sys/class/powercap/intel-rapl:0")

def read_int(path):
    return int(path.read_text())

def temp_c(chip):
    for d in HWMON.glob("hwmon*"):
        if (d / "name").read_text().strip() == chip:
            return read_int(d / "temp1_input") / 1000
    return None

class RaplSource:
    def __init__(self, root=RAPL):
        self.root = root
        self.max_uj = read_int(root / "max_energy_range_uj")
        self.last = self._sample()

    def _sample(self):
        return read_int(self.root / "energy_uj"), time.monotonic()

    def watts(self):
        uj, t = self._sample()
        last_uj, last_t = self.last
        self.last = (uj, t)
        return (uj - last_uj) % self.max_uj / 1e6 / (t - last_t)

if __name__ == "__main__":
    source = RaplSource()
    while True:
        time.sleep(2)
        print(f"CPU {source.watts():5.1f} W | "
              f"CPU {temp_c('k10temp')} °C | HDD {temp_c('drivetemp')} °C")
