import io
import os
import socket
import sqlite3
import subprocess
import sys

import pandas as pd
import pytest

import config
from app import create_app
from app.database import backup, migrations
from conftest import ROOT


@pytest.fixture
def client(tmp_path):
    return create_app(str(tmp_path / "f.db")).test_client()


def upload(client, frame):
    cols = {"timestamp": "Timestamp", "machine": "Machine_ID", "temperature": "Sensor_Temp_C",
            "vibration": "Sensor_Vibration_mm", "voltage": "Sensor_Voltage_V"}
    data = {"file": (io.BytesIO(frame.to_csv(index=False).encode()), "a.csv"), **cols}
    return client.post("/api/analyze", data=data)


def frame(machines, rows):
    return pd.concat([pd.DataFrame({"Timestamp": pd.date_range("2026-01-01", periods=rows, freq="h"), "Machine_ID": f"M-{i:02}",
                                    "Sensor_Temp_C": 65.0, "Sensor_Vibration_mm": 2.0, "Sensor_Voltage_V": 230.0}) for i in range(machines)])


def test_every_row_and_machine_is_kept(client):
    result = upload(client, frame(25, 260)).get_json()
    assert len(result["trends"]) == 25
    assert len(client.get("/api/machines").get_json()["machines"]) == 25
    page = client.get("/api/machines/M-24?limit=50&offset=250")
    assert page.headers["X-Total-Count"] == "260" and len(page.get_json()) == 10
    assert client.post("/api/report?type=full", json=result).data.startswith(b"%PDF")


def test_foreign_keys_enforced(client):
    from app.database import db
    with client.application.app_context(), pytest.raises(sqlite3.IntegrityError):
        db.run("INSERT INTO maintenance(machine,note,due) VALUES('ghost','x','2027-01-01')")


LEGACY_ROWS = """
INSERT INTO readings VALUES('OLD-1','2026-01-01 00:00:00',70,2,230,'manual','Pump A','n');
INSERT INTO alerts(machine,level,reason,reading_time,note) VALUES('OLD-2','Warning','r','t','kept');
INSERT INTO maintenance(machine,note,due) VALUES('OLD-3','inspect','2027-01-01');
INSERT INTO profiles VALUES('OLD-4','Motor','Idle');
INSERT INTO predictions(machine,score,flag,model) VALUES('OLD-1',0.2,0,'Random Forest');
"""


def test_old_database_is_upgraded_without_loss(tmp_path):
    path = str(tmp_path / "old.db")
    c = sqlite3.connect(path)
    c.executescript(migrations.V1 + LEGACY_ROWS)
    c.close()
    client = create_app(path).test_client()
    assert migrations.version(path) == migrations.LATEST
    assert client.get("/api/machines/OLD-1").get_json()[0]["notes"] == "n"
    records = client.get("/api/records").get_json()
    assert records["alerts"][0]["note"] == "kept" and records["maintenance"][0]["machine"] == "OLD-3"
    assert client.get("/api/profiles").get_json()[0]["machine"] == "OLD-4"
    create_app(path)  # running again changes nothing
    assert len(client.get("/api/records").get_json()["alerts"]) == 1


def test_failed_migration_rolls_back(tmp_path, monkeypatch):
    path = str(tmp_path / "x.db")
    create_app(path)
    monkeypatch.setattr(migrations, "MIGRATIONS", migrations.MIGRATIONS + ["CREATE TABLE half(x); SELECT * FROM missing;"])
    monkeypatch.setattr(migrations, "LATEST", migrations.LATEST + 1)
    with pytest.raises(sqlite3.Error):
        migrations.migrate(path)
    c = sqlite3.connect(path)
    assert not c.execute("SELECT 1 FROM sqlite_master WHERE name='half'").fetchone()
    assert c.execute("PRAGMA user_version").fetchone()[0] == len(migrations.MIGRATIONS) - 1


def add(client, note):
    assert client.post("/api/maintenance", json={"machine": "M-1", "note": note, "due": "2027-01-05"}).status_code == 200


def notes(client):
    return [r["note"] for r in client.get("/api/records").get_json()["maintenance"]]


def restore(client, data, confirm="RESTORE"):
    return client.post("/api/restore", data={"confirm": confirm, "file": (io.BytesIO(data), "b.db")})


def test_backup_and_restore(client):
    add(client, "first")
    saved = client.get("/api/backup").data
    add(client, "second")
    assert restore(client, saved, "no").status_code == 400
    assert restore(client, saved).status_code == 200
    assert notes(client) == ["first"]


def test_restore_rejects_bad_files(client, tmp_path):
    add(client, "safe")
    assert restore(client, b"not a database").status_code == 400
    other = str(tmp_path / "other.db")
    sqlite3.connect(other).execute("CREATE TABLE t(x)").connection.close()
    assert restore(client, open(other, "rb").read()).status_code == 400
    evil = str(tmp_path / "evil.db")
    create_app(evil)
    c = sqlite3.connect(evil)
    c.execute("CREATE TRIGGER t AFTER INSERT ON maintenance BEGIN DELETE FROM alerts; END")
    c.commit()
    c.close()
    assert restore(client, open(evil, "rb").read()).status_code == 400
    assert notes(client) == ["safe"]


def test_data_survives_a_new_process(tmp_path):
    env = {**os.environ, "OVERHEAT_DB": str(tmp_path / "p.db")}
    def py(code):
        return subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, check=True).stdout
    py("from app import create_app; c=create_app().test_client(); c.post('/api/maintenance',json={'machine':'M-9','note':'persist','due':'2027-01-01'})")
    assert "persist" in py("from app import create_app; print(create_app().test_client().get('/api/records').get_json())")


def test_busy_port_is_reported(tmp_path):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        env = {**os.environ, "OVERHEAT_PORT": str(s.getsockname()[1]), "OVERHEAT_DB": str(tmp_path / "p.db")}
        r = subprocess.run([sys.executable, "app.py"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
    assert r.returncode == 1 and "already in use" in r.stderr


def test_untrusted_host_refused(client):
    assert client.get("/api/backup", headers={"Host": "evil.test"}).status_code == 400
