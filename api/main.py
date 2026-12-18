import os, sqlite3, time
from contextlib import closing
from fastapi import FastAPI, HTTPException

DB = os.getenv("DB_PATH", "/DATA/AppData/power-monitor/power.db")
RATE = float(os.getenv("RATE_PER_KWH", "10"))   # placeholder, not the real tariff
app = FastAPI(title="Power Monitor")

def query(sql):
    with closing(sqlite3.connect(f"file:{DB}?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        return db.execute(sql).fetchone()

@app.get("/api/live")
def live():
    row = query("SELECT * FROM readings ORDER BY ts DESC LIMIT 1")
    if row is None:
        raise HTTPException(503, "no readings yet")
    return {**dict(row), "age_s": int(time.time()) - row["ts"]}

def total_since(period):
    wh = query(f"""SELECT COALESCE(SUM(energy_wh), 0) AS wh FROM readings
        WHERE ts >= CAST(strftime('%s','now','localtime',
                                  '{period}','utc') AS INTEGER)""")["wh"]
    return {"kwh": round(wh / 1000, 4), "rupees": round(wh / 1000 * RATE, 2)}

@app.get("/api/summary")
def summary():
    return {"today": total_since("start of day"),
            "month": total_since("start of month")}

from pathlib import Path
from fastapi.responses import FileResponse

@app.get("/api/history")
def history(minutes: int = 15):
    since = int(time.time()) - max(1, min(minutes, 1440)) * 60
    with closing(sqlite3.connect(f"file:{DB}?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("""SELECT ts, watts, cpu_temp, hdd_temp FROM readings
                             WHERE ts >= ? ORDER BY ts""", (since,)).fetchall()
    return [dict(r) for r in rows]

@app.get("/")
def home():
    return FileResponse(Path(__file__).parent / "index.html")

from pathlib import Path
from fastapi.responses import FileResponse

@app.get("/api/history")
def history(minutes: int = 15):
    since = int(time.time()) - max(1, min(minutes, 1440)) * 60
    with closing(sqlite3.connect(f"file:{DB}?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("""SELECT ts, watts, cpu_temp, hdd_temp FROM readings
                             WHERE ts >= ? ORDER BY ts""", (since,)).fetchall()
    return [dict(r) for r in rows]

@app.get("/")
def home():
    return FileResponse(Path(__file__).parent / "index.html")
