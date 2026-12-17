from flask import Blueprint, jsonify

from ..database import db
from ..services import simulation
from ..validation.inputs import body, page, text

bp = Blueprint("machines", __name__)
STATUSES = ("Running", "Idle", "Under maintenance", "Offline")


def paged(sql, count_sql, default, args=()):
    limit, offset = page(default)
    response = jsonify(db.run(sql + " LIMIT ? OFFSET ?", (*args, limit, offset)))
    response.headers["X-Total-Count"] = str(db.run(count_sql, args)[0]["n"])
    return response


@bp.get("/api/machines")
def machines():
    return jsonify(
        machines=db.run("SELECT machine, COUNT(*) readings, MIN(ts) first, MAX(ts) last, ROUND(AVG(temperature),2) temperature, "
                        "ROUND(AVG(vibration),2) vibration, ROUND(AVG(voltage),2) voltage FROM readings GROUP BY machine ORDER BY machine"),
        simulations=db.run("SELECT * FROM simulations ORDER BY id DESC LIMIT ?", (page(20)[0],)))


@bp.get("/api/machines/<path:name>")
def history(name):
    return paged("SELECT * FROM readings WHERE machine=? ORDER BY ts DESC", "SELECT COUNT(*) n FROM readings WHERE machine=?", 100, (name,))


@bp.get("/api/profiles")
def profiles():
    return jsonify(db.run("SELECT machine,name,type,location,status FROM machines WHERE type<>'' ORDER BY machine"))


@bp.post("/api/profiles")
def save_profile():
    j = body()
    if j.get("status") not in STATUSES:
        raise ValueError("Choose an operating status.")
    # An omitted name or location keeps the stored value.
    db.run("INSERT INTO machines(machine,type,status,name,location) VALUES(?,?,?,?,?) ON CONFLICT(machine) DO UPDATE SET "
           "type=excluded.type, status=excluded.status, name=CASE WHEN excluded.name<>'' THEN excluded.name ELSE name END, "
           "location=CASE WHEN excluded.location<>'' THEN excluded.location ELSE location END",
           (text(j, "machine", True), text(j, "type", True), j["status"], text(j, "name"), text(j, "location")))
    return jsonify(ok=True)


@bp.post("/api/simulate")
def simulate():
    step = body().get("step")
    if not isinstance(step, int) or step < 0:
        raise ValueError("Invalid step.")
    return jsonify(simulation.tick(step, body().get("machine", simulation.MACHINE)))


@bp.get("/api/events")
def events():
    return paged("SELECT * FROM events ORDER BY id DESC", "SELECT COUNT(*) n FROM events", 30)



@bp.post("/api/simulation")
def save_simulation():
    j = body()
    n = j.get("readings")
    if not isinstance(n, int) or not 0 < n <= 10**6 or j.get("status") not in ("Normal", "Warning", "Critical"):
        raise ValueError("Invalid simulation.")
    db.run("INSERT INTO simulations(readings,status,machine) VALUES(?,?,?)", (n, j["status"], text(j, "machine") or "SIM-1"))
    return jsonify(ok=True)
