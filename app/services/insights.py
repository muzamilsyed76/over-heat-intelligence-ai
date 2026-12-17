"""Read-only queries behind the pages. Every figure comes from stored rows."""
import json
import os
import shutil
from datetime import date, datetime

from flask import current_app

from ..database import db, migrations

SENSORS = ("temperature", "vibration", "voltage")


def where(machine="", start="", end="", source="", column="ts"):
    clauses, args = [], []
    for sql, value in (("machine=?", machine), (f"date({column})>=?", start), (f"date({column})<=?", end), ("source=?", source)):
        if value:
            clauses.append(sql)
            args.append(value)
    return (" WHERE " + " AND ".join(clauses) if clauses else ""), tuple(args)


def series(machine="", start="", end="", source=""):
    """Average sensor values per time bucket, sized to the selected span."""
    w, args = where(machine, start, end, source)
    span = db.run(f"SELECT julianday(MAX(ts))-julianday(MIN(ts)) d FROM readings{w}", args)[0]["d"]
    size, unit = (10, "day") if span and span > 4 else (13, "hour") if span and span > .1 else (19, "second")
    rows = db.run(f"SELECT substr(ts,1,{size}) t, ROUND(AVG(temperature),3) temperature, ROUND(AVG(vibration),3) vibration, "
                  f"ROUND(AVG(voltage),3) voltage, COUNT(*) n FROM readings{w} GROUP BY t ORDER BY t DESC LIMIT 1000", args)
    return {"bucket": unit, "points": rows[::-1]}


def overview(machine="", start="", end="", source=""):
    w, args = where(machine)
    fleet = db.run(f"SELECT machine, health FROM machines{w}", args)
    count = {h: sum(m["health"] == h for m in fleet) for h in ("Normal", "Warning", "Critical")}
    assessed = sum(count.values())
    extra = " AND machine=?" if machine else ""
    one = lambda sql: db.run(sql + extra, args)[0]["n"]
    rw, rargs = where(machine, start, end, source)
    stats = db.run("SELECT COUNT(*) readings, " + ", ".join(f"ROUND(AVG({s}),2) {s}_avg, ROUND(MIN({s}),2) {s}_min, ROUND(MAX({s}),2) {s}_max" for s in SENSORS)
                   + f" FROM readings{rw}", rargs)[0]
    recent = lambda table, column: db.run(f"SELECT * FROM {table}" + (lambda x: x[0])(where(machine, start, end, column=column))
                                          + " ORDER BY id DESC LIMIT 6", where(machine, start, end, column=column)[1])
    return {
        "total": len(fleet), "healthy": count["Normal"], "warning": count["Warning"], "critical": count["Critical"],
        "unassessed": len(fleet) - assessed, "health_percent": round(100 * count["Normal"] / assessed) if assessed else None,
        "active_alerts": one("SELECT COUNT(*) n FROM alerts WHERE status<>'Resolved'"),
        "pending": one("SELECT COUNT(*) n FROM maintenance WHERE status='Pending'"),
        "overdue": one(f"SELECT COUNT(*) n FROM maintenance WHERE status='Pending' AND due<'{date.today().isoformat()}'"),
        "stats": stats, "series": series(machine, start, end, source),
        "sources": db.run(f"SELECT source, COUNT(*) n FROM readings{rw} GROUP BY source", rargs),
        "events": recent("events", "created"), "predictions": recent("predictions", "created"), "maintenance": recent("maintenance", "due"),
        "analyses": db.run("SELECT id,created,rows,source FROM analyses ORDER BY id DESC LIMIT 6"),
        "machines": [r["machine"] for r in db.run("SELECT machine FROM machines ORDER BY machine")],
        "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def fleet():
    return db.run("""SELECT m.machine,m.name,m.type,m.location,m.status,m.health,
      r.ts last_seen, r.temperature, r.vibration, r.voltage, r.source,
      (SELECT COUNT(*) FROM readings x WHERE x.machine=m.machine) readings,
      (SELECT COUNT(*) FROM alerts a WHERE a.machine=m.machine AND a.status<>'Resolved') open_alerts,
      (SELECT COUNT(*) FROM anomalies n WHERE n.machine=m.machine AND n.analysis_id=(SELECT MAX(analysis_id) FROM anomalies z WHERE z.machine=m.machine)) anomalies
      FROM machines m LEFT JOIN readings r ON r.rowid=(SELECT rowid FROM readings x WHERE x.machine=m.machine ORDER BY ts DESC LIMIT 1)
      ORDER BY m.machine""")


def analysis(number=None):
    sql = "SELECT id,created,source,result FROM analyses WHERE result IS NOT NULL"
    rows = db.run(sql + (" AND id=?" if number else " ORDER BY id DESC LIMIT 1"), (number,) if number else ())
    if not rows:
        return None
    return {"id": rows[0]["id"], "created": rows[0]["created"], "source": rows[0]["source"], **json.loads(rows[0]["result"])}


def system():
    path = current_app.config["DB_PATH"]
    check = db.run("PRAGMA quick_check")[0]["quick_check"]
    tables = ("machines", "readings", "analyses", "predictions", "anomalies", "alerts", "maintenance", "events", "simulations", "reports")
    last = db.run("SELECT created,rows,source FROM analyses ORDER BY id DESC LIMIT 1")
    runs = db.run("SELECT model, MAX(created) created FROM model_runs GROUP BY model")
    return {"database_check": check, "schema_version": migrations.version(path), "latest_schema": migrations.LATEST,
            "database_bytes": os.path.getsize(path), "disk_free_bytes": shutil.disk_usage(os.path.dirname(os.path.abspath(path))).free,
            "records": {t: db.run(f"SELECT COUNT(*) n FROM {t}")[0]["n"] for t in tables},
            "last_analysis": last[0] if last else None, "model_runs": runs}
