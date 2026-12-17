"""All writes that touch more than one table live here, each in one transaction."""
import json
from datetime import datetime

from ..database import db
from ..validation.inputs import text

UPSERT = """INSERT INTO readings(machine,ts,temperature,vibration,voltage,source,name,notes,failure) VALUES(?,?,?,?,?,?,?,?,?)
ON CONFLICT(machine,ts,source) DO UPDATE SET temperature=excluded.temperature, vibration=excluded.vibration,
voltage=excluded.voltage, name=excluded.name, notes=excluded.notes, failure=excluded.failure"""


def save_analysis(result, frame, source):
    """Store every cleaned row, not only the points returned for charts."""
    labels = frame["failure"] if "failure" in frame else [None] * len(frame)
    rows = [(m, str(ts), float(t), float(v), float(u), source, "", "", None if f is None or f != f or str(f) not in ("0", "1", "0.0", "1.0") else int(float(f)))
            for m, ts, t, v, u, f in zip(frame.machine, frame.timestamp, frame.temperature, frame.vibration, frame.voltage, labels)]
    times = {m["machine"]: m["time"] for m in result["machines"]}
    prediction = result["prediction"]
    with db.transaction() as c:
        db.ensure_machines(c, times)
        c.executemany(UPSERT, rows)
        c.executemany("INSERT INTO predictions(machine,score,flag,model) VALUES(?,?,?,?)",
                      [(r["machine"], r["score"], int(r["flag"]), prediction["best"]) for r in prediction.get("risk", [])])
        analysis = c.execute("INSERT INTO analyses(rows,summary,source,result) VALUES(?,?,?,?)",
                             (result["quality"]["used"], json.dumps({"machines": result["machines"], "quality": result["quality"]}), source, json.dumps(result))).lastrowid
        c.executemany("UPDATE machines SET health=?, health_at=datetime('now') WHERE machine=?", [(m["status"], m["machine"]) for m in result["machines"]])
        flagged = frame[frame.anomaly]
        c.executemany("INSERT INTO anomalies(analysis_id,machine,ts,score,temperature,vibration,voltage) VALUES(?,?,?,?,?,?,?)",
                      [(analysis, r.machine, str(r.timestamp), float(r.anomaly_score), float(r.temperature), float(r.vibration), float(r.voltage)) for r in flagged.itertuples()])
        c.executemany("INSERT OR IGNORE INTO alerts(machine,level,reason,reading_time) VALUES(?,?,?,?)",
                      [(a["machine"], a["level"], a["reason"], times[a["machine"]]) for a in result["alerts"]])


def save_manual(j):
    try:
        ts = datetime.fromisoformat(str(j.get("timestamp"))).isoformat(sep=" ")
    except ValueError:
        raise ValueError("Enter a valid time.")
    machine, name = text(j, "machine", True), text(j, "name")
    with db.transaction() as c:
        db.ensure_machines(c, [machine])
        if name:
            c.execute("UPDATE machines SET name=? WHERE machine=?", (name, machine))
        c.execute(UPSERT, (machine, ts, *(float(j[k]) for k in ("temperature", "vibration", "voltage")), "manual", name, text(j, "notes"), None))
