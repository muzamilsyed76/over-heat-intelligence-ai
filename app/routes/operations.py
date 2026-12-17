import csv
import io
from datetime import date

from flask import Blueprint, Response, jsonify

from ..database import db
from ..validation.inputs import body, page, safe_cell, text

bp = Blueprint("operations", __name__)


@bp.get("/api/records")
def records():
    limit, offset = page(100)
    return jsonify(
        alerts=db.run("SELECT * FROM alerts ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset)),
        maintenance=db.run("SELECT * FROM maintenance ORDER BY status DESC, due LIMIT ? OFFSET ?", (limit, offset)),
        history=db.run("SELECT id,created,rows FROM analyses ORDER BY id DESC LIMIT 10"),
        totals={t: db.run(f"SELECT COUNT(*) n FROM {t}")[0]["n"] for t in ("alerts", "maintenance", "analyses")},
        open_alerts=db.run("SELECT COUNT(*) n FROM alerts WHERE status<>'Resolved'")[0]["n"],
        pending_maintenance=db.run("SELECT COUNT(*) n FROM maintenance WHERE status='Pending'")[0]["n"])


@bp.post("/api/alerts/<int:i>")
def alert(i):
    j = body()
    if j.get("status") not in ("Acknowledged", "Resolved"):
        raise ValueError("Unknown status.")
    if not db.run("UPDATE alerts SET status=?, note=? WHERE id=?", (j["status"], text(j, "note"), i)):
        return jsonify(error="Alert not found."), 404
    return jsonify(ok=True)


@bp.post("/api/maintenance")
def add():
    j = body()
    try:
        due = date.fromisoformat(str(j.get("due"))).isoformat()
    except ValueError:
        raise ValueError("Choose an inspection date.")
    machine, note = text(j, "machine", True), text(j, "note", True)
    priority = j.get("priority", "Medium")
    if priority not in ("Low", "Medium", "High"):
        raise ValueError("Choose a priority.")
    with db.transaction() as c:
        db.ensure_machines(c, [machine])
        c.execute("INSERT INTO maintenance(machine,note,due,priority) VALUES(?,?,?,?)", (machine, note, due, priority))
    return jsonify(ok=True)


@bp.post("/api/maintenance/<int:i>")
def done(i):
    body()
    if not db.run("UPDATE maintenance SET status='Completed', completed=datetime('now') WHERE id=?", (i,)):
        return jsonify(error="Record not found."), 404
    return jsonify(ok=True)


@bp.get("/export/<kind>.csv")
def export(kind):
    if kind not in ("alerts", "maintenance", "readings", "predictions", "events", "anomalies"):
        return jsonify(error="Unknown export."), 404
    rows = db.run(f"SELECT * FROM {kind}")
    out = io.StringIO()
    if rows:
        w = csv.DictWriter(out, rows[0])
        w.writeheader()
        w.writerows({k: safe_cell(v) for k, v in r.items()} for r in rows)
    return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={kind}.csv"})
