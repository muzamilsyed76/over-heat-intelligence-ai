import random
from datetime import datetime

from ..database import db
from .records import UPSERT

MACHINE = "SIM-1"


MACHINES = ("SIM-1", "SIM-2", "SIM-3")


def tick(step, machine=MACHINE):
    if machine not in MACHINES:
        raise ValueError("Choose a simulated machine.")
    d = max(0, step % 80 - 40) / 40
    t, v, u = round(65 + 22 * d + random.random() * 3, 2), round(2 + 2.5 * d + random.random() * .3, 3), round(227 + random.random() * 6, 2)
    status = "Critical" if t > 80 or v > 3.8 else "Warning" if t > 73 or v > 2.8 else "Normal"
    now = datetime.now().isoformat(sep=" ")
    with db.transaction() as c:
        db.ensure_machines(c, [machine])
        c.execute("UPDATE machines SET health=?, health_at=datetime('now') WHERE machine=?", (status, machine))
        prev = c.execute("SELECT status FROM events WHERE machine=? ORDER BY id DESC LIMIT 1", (machine,)).fetchone()
        c.execute(UPSERT, (machine, now, t, v, u, "simulation", "Simulated machine", "", None))
        c.execute("INSERT INTO events(created,machine,temperature,vibration,voltage,status) VALUES(?,?,?,?,?,?)", (now, machine, t, v, u, status))
        if status != "Normal" and (step == 1 or not prev or prev["status"] != status):
            c.execute("INSERT OR IGNORE INTO alerts(machine,level,reason,reading_time) VALUES(?,?,?,?)", (machine, status, "SIMULATED threshold crossing", now))
    return {"temperature": t, "vibration": v, "voltage": u, "status": status}
