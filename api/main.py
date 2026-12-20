import json, os, sqlite3, time
from contextlib import closing
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from tariff import bill

DB = os.getenv("DB_PATH", "/DATA/AppData/power-monitor/power.db")
BASE_UNITS = float(os.getenv("BASE_UNITS", "181"))  # home kWh/month without the server
app = FastAPI(title="sysMon")

def query(sql, args=(), many=False):
    with closing(sqlite3.connect(f"file:{DB}?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        cur = db.execute(sql, args)
        return cur.fetchall() if many else cur.fetchone()

@app.get("/api/live")
def live():
    row = query("SELECT * FROM readings ORDER BY ts DESC LIMIT 1")
    if row is None:
        raise HTTPException(503, "no readings yet")
    d = dict(row)
    d["cpu_cores"] = json.loads(d["cpu_cores"]) if d.get("cpu_cores") else None
    return {**d, "age_s": int(time.time()) - row["ts"]}

def kwh_since(period):
    row = query(f"""SELECT COALESCE(SUM(energy_wh), 0) AS wh FROM readings
        WHERE ts >= CAST(strftime('%s','now','localtime',
                                  '{period}','utc') AS INTEGER)""")
    return row["wh"] / 1000

@app.get("/api/summary")
def summary():
    today, month = kwh_since("start of day"), kwh_since("start of month")
    month_cost = bill(BASE_UNITS + month) - bill(BASE_UNITS)
    before_today = bill(BASE_UNITS + month - today) - bill(BASE_UNITS)
    return {"today": {"kwh": round(today, 4), "rupees": round(month_cost - before_today, 2)},
            "month": {"kwh": round(month, 4), "rupees": round(month_cost, 2)}}

@app.get("/api/history")
def history(minutes: int = 15):
    since = int(time.time()) - max(1, min(minutes, 1440)) * 60
    rows = query("""SELECT ts, watts, cpu_temp, hdd_temp FROM readings
                    WHERE ts >= ? ORDER BY ts""", (since,), many=True)
    return [dict(r) for r in rows]

@app.get("/")
def home():
    return FileResponse(Path(__file__).parent / "index.html")
