"""Numbered schema migrations. The applied version is stored in PRAGMA user_version.

Add new migrations to the end of MIGRATIONS. Never edit one that has shipped.
"""
from .db import connect

# 1: the tables created by version 0.5 (IF NOT EXISTS, so an existing database is adopted as is)
V1 = """
CREATE TABLE IF NOT EXISTS analyses(id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, rows INT, summary TEXT);
CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY, machine TEXT, level TEXT, reason TEXT, reading_time TEXT, status TEXT DEFAULT 'Open', note TEXT DEFAULT '', UNIQUE(machine,level,reading_time));
CREATE TABLE IF NOT EXISTS maintenance(id INTEGER PRIMARY KEY, machine TEXT, note TEXT, due TEXT, status TEXT DEFAULT 'Pending');
CREATE TABLE IF NOT EXISTS readings(machine TEXT, ts TEXT, temperature REAL, vibration REAL, voltage REAL, source TEXT, name TEXT DEFAULT '', notes TEXT DEFAULT '', UNIQUE(machine,ts,source));
CREATE TABLE IF NOT EXISTS predictions(id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, machine TEXT, score REAL, flag INT, model TEXT);
CREATE TABLE IF NOT EXISTS simulations(id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, readings INT, status TEXT);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, created TEXT, machine TEXT, temperature REAL, vibration REAL, voltage REAL, status TEXT);
CREATE TABLE IF NOT EXISTS profiles(machine TEXT PRIMARY KEY, type TEXT, status TEXT);
"""

# 2: one machines table that every record refers to
V2 = """
CREATE TABLE machines(machine TEXT PRIMARY KEY, name TEXT DEFAULT '', type TEXT DEFAULT '', location TEXT DEFAULT '', status TEXT DEFAULT '', created TEXT DEFAULT CURRENT_TIMESTAMP);
UPDATE readings SET machine='UNKNOWN' WHERE machine IS NULL OR machine='';
UPDATE alerts SET machine='UNKNOWN' WHERE machine IS NULL OR machine='';
UPDATE maintenance SET machine='UNKNOWN' WHERE machine IS NULL OR machine='';
UPDATE predictions SET machine='UNKNOWN' WHERE machine IS NULL OR machine='';
UPDATE events SET machine='UNKNOWN' WHERE machine IS NULL OR machine='';
INSERT INTO machines(machine,type,status) SELECT machine,type,status FROM profiles WHERE machine IS NOT NULL;
INSERT OR IGNORE INTO machines(machine) SELECT machine FROM readings UNION SELECT machine FROM alerts
  UNION SELECT machine FROM maintenance UNION SELECT machine FROM predictions UNION SELECT machine FROM events;
UPDATE machines SET name=COALESCE((SELECT r.name FROM readings r WHERE r.machine=machines.machine AND r.name<>'' ORDER BY r.ts DESC LIMIT 1),'');
DROP TABLE profiles;

ALTER TABLE readings RENAME TO old_readings;
CREATE TABLE readings(machine TEXT NOT NULL REFERENCES machines(machine), ts TEXT NOT NULL, temperature REAL, vibration REAL, voltage REAL, source TEXT NOT NULL, name TEXT DEFAULT '', notes TEXT DEFAULT '', failure INTEGER, UNIQUE(machine,ts,source));
INSERT INTO readings(machine,ts,temperature,vibration,voltage,source,name,notes) SELECT machine,ts,temperature,vibration,voltage,COALESCE(source,'upload'),name,notes FROM old_readings;
DROP TABLE old_readings;

ALTER TABLE alerts RENAME TO old_alerts;
CREATE TABLE alerts(id INTEGER PRIMARY KEY, machine TEXT NOT NULL REFERENCES machines(machine), level TEXT, reason TEXT, reading_time TEXT, status TEXT DEFAULT 'Open', note TEXT DEFAULT '', UNIQUE(machine,level,reading_time));
INSERT INTO alerts SELECT * FROM old_alerts;
DROP TABLE old_alerts;

ALTER TABLE maintenance RENAME TO old_maintenance;
CREATE TABLE maintenance(id INTEGER PRIMARY KEY, machine TEXT NOT NULL REFERENCES machines(machine), note TEXT, due TEXT, status TEXT DEFAULT 'Pending');
INSERT INTO maintenance SELECT * FROM old_maintenance;
DROP TABLE old_maintenance;

ALTER TABLE predictions RENAME TO old_predictions;
CREATE TABLE predictions(id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, machine TEXT NOT NULL REFERENCES machines(machine), score REAL, flag INT, model TEXT);
INSERT INTO predictions SELECT * FROM old_predictions;
DROP TABLE old_predictions;

ALTER TABLE events RENAME TO old_events;
CREATE TABLE events(id INTEGER PRIMARY KEY, created TEXT, machine TEXT NOT NULL REFERENCES machines(machine), temperature REAL, vibration REAL, voltage REAL, status TEXT);
INSERT INTO events SELECT * FROM old_events;
DROP TABLE old_events;

CREATE INDEX idx_readings_machine_ts ON readings(machine,ts);
CREATE INDEX idx_events_machine ON events(machine,id);
CREATE INDEX idx_predictions_machine ON predictions(machine,id);
"""

# 3: health, priority, stored results, anomaly history, model runs, report log
V3 = """
ALTER TABLE machines ADD COLUMN health TEXT DEFAULT '';
ALTER TABLE machines ADD COLUMN health_at TEXT DEFAULT '';
ALTER TABLE maintenance ADD COLUMN priority TEXT DEFAULT 'Medium';
ALTER TABLE maintenance ADD COLUMN completed TEXT DEFAULT '';
ALTER TABLE analyses ADD COLUMN source TEXT DEFAULT '';
ALTER TABLE analyses ADD COLUMN result TEXT;
ALTER TABLE simulations ADD COLUMN machine TEXT DEFAULT 'SIM-1';
CREATE TABLE anomalies(id INTEGER PRIMARY KEY, analysis_id INTEGER REFERENCES analyses(id), machine TEXT NOT NULL REFERENCES machines(machine), ts TEXT, score REAL, temperature REAL, vibration REAL, voltage REAL);
CREATE TABLE model_runs(id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, model TEXT, source TEXT, result TEXT);
CREATE TABLE reports(id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, kind TEXT);
CREATE INDEX idx_anomalies_machine ON anomalies(machine,ts);
"""

MIGRATIONS = [V1, V2, V3]
LATEST = len(MIGRATIONS)


def version(path):
    c = connect(path)
    try:
        return c.execute("PRAGMA user_version").fetchone()[0]
    finally:
        c.close()


def migrate(path):
    c = connect(path)
    c.isolation_level = None  # transactions are written explicitly below
    try:
        current = c.execute("PRAGMA user_version").fetchone()[0]
        if current > LATEST:
            raise RuntimeError(f"The database is from a newer version (schema {current}).")
        for number in range(current + 1, LATEST + 1):
            try:
                c.executescript(f"BEGIN IMMEDIATE;{MIGRATIONS[number - 1]}PRAGMA user_version={number};COMMIT;")
            except Exception:
                if c.in_transaction:
                    c.execute("ROLLBACK")
                raise
    finally:
        c.close()
