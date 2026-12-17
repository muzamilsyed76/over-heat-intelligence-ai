import os
import sqlite3
from contextlib import closing
from datetime import datetime

from . import migrations

REQUIRED = {"analyses", "alerts", "maintenance"}


def copy(source, target):
    """Consistent copy, safe while the app is running."""
    with closing(sqlite3.connect(source)) as a, closing(sqlite3.connect(target)) as b:
        a.backup(b)


def make_backup(db_path, folder, label="backup"):
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, f"overheat-{label}-{datetime.now():%Y%m%d-%H%M%S-%f}.db")
    copy(db_path, target)
    return target


def validate(path):
    try:
        with closing(sqlite3.connect(path)) as c:
            if c.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("The backup file is damaged.")
            objects = c.execute("SELECT type,name FROM sqlite_master").fetchall()
            number = c.execute("PRAGMA user_version").fetchone()[0]
    except sqlite3.Error:
        raise ValueError("This is not a readable database backup.")
    if not REQUIRED <= {name for kind, name in objects if kind == "table"}:
        raise ValueError("This database was not created by Over Heat.")
    if any(kind in ("trigger", "view") for kind, _ in objects):
        raise ValueError("The file contains triggers or views and was refused.")
    if number > migrations.LATEST:
        raise ValueError("The backup is from a newer version of the application.")


def restore(source, db_path, folder):
    """Validate and migrate the source, keep a safety copy of current data, then replace it."""
    validate(source)
    try:
        migrations.migrate(source)
    except Exception:
        raise ValueError("The backup could not be upgraded to the current schema.")
    safety = make_backup(db_path, folder, "before-restore")
    copy(source, db_path)
    return safety
