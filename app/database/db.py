import sqlite3
from contextlib import contextmanager

from flask import current_app


def connect(path):
    c = sqlite3.connect(path, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c


@contextmanager
def transaction():
    """One connection, committed on success and rolled back on any error."""
    c = connect(current_app.config["DB_PATH"])
    try:
        with c:
            yield c
    finally:
        c.close()


def run(sql, args=()):
    with transaction() as c:
        cur = c.execute(sql, args)
        return [dict(r) for r in cur.fetchall()] if cur.description else cur.rowcount


def ensure_machines(c, names):
    c.executemany("INSERT OR IGNORE INTO machines(machine) VALUES(?)", [(n,) for n in names])
