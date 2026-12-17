import io
from app import create_app, ml
c = create_app().test_client()
def up(text, name="a.csv", url="/api/analyze", **m):
    return c.post(url, data={"file": (io.BytesIO(text), name), **m})
M = ml.suggest(ml.demo().columns)
def test_pages(): assert c.get("/").status_code == 200 and c.get("/api/health").status_code == 200
def test_demo_and_report():
    j = c.post("/api/analyze", data={"demo": "1"}).get_json()
    assert j["prediction"]["status"] == "ok"
    assert c.post("/api/report", json=j).data.startswith(b"%PDF")
def test_no_labels():
    d = ml.demo().head(200).drop(columns="Failure_Label")
    j = up(d.to_csv(index=False).encode(), **ml.suggest(d.columns)).get_json()
    assert "No failure column" in j["prediction"]["status"]
def test_few_failures():
    j = up(ml.demo().head(200).to_csv(index=False).encode(), **M).get_json()
    assert j["prediction"]["status"] != "ok"
def test_xlsx():
    b = io.BytesIO(); ml.demo().head(100).to_excel(b, index=False)
    assert up(b.getvalue(), "a.xlsx", **M).status_code == 200
def test_rejects():
    assert up(b"x", "a.exe").status_code == 400
    assert up(b"").status_code == 400
    assert up(b"a\n1\n").status_code == 400
def test_manual():
    assert c.post("/api/manual", json={"temperature": 90, "vibration": 2, "voltage": 230}).status_code == 200
    assert c.post("/api/manual", json={"temperature": "x"}).status_code == 400
def test_records():
    c.post("/api/analyze", data={"demo": "1"})
    i = c.get("/api/records").get_json()["alerts"][0]["id"]
    assert c.post(f"/api/alerts/{i}", json={"status": "Resolved", "note": "checked"}).status_code == 200
    assert c.post("/api/maintenance", json={"machine": "=x", "note": "inspect", "due": "2027-01-05"}).status_code == 200
    m = c.get("/api/records").get_json()["maintenance"][0]["id"]
    assert c.post(f"/api/maintenance/{m}", json={}).status_code == 200
    assert b"'=x" in c.get("/export/maintenance.csv").data
    assert b"checked" in c.get("/export/alerts.csv").data
def test_guards_and_clean():
    assert c.post("/api/maintenance", json={}, headers={"Origin": "http://evil.test"}).status_code == 403
    assert c.post("/api/maintenance", data="x").status_code == 400
    assert c.post("/api/clean", data={"demo": "1"}).status_code == 200
def test_dashboard_data():
    j = c.post("/api/analyze", data={"demo": "1"}).get_json()
    assert len(j["trends"]) == 5 and j["correlation"]["temperature"]["temperature"] == 1
    assert c.get("/static/js/common.js").status_code == 200
def test_manual_saved_and_profiles():
    v = {"machine": "T-1", "timestamp": "2026-12-01T10:00", "temperature": 70, "vibration": 2, "voltage": 230, "notes": "n"}
    assert c.post("/api/manual", json=v).status_code == 200
    assert c.get("/api/machines/T-1").get_json()[0]["notes"] == "n"
    assert c.post("/api/simulation", json={"readings": 5, "status": "Normal"}).status_code == 200
    assert c.get("/api/machines").get_json()["simulations"]
def test_report_types():
    j = c.post("/api/analyze", data={"demo": "1"}).get_json()
    for k in ("full", "health", "prediction", "anomaly", "maintenance"):
        assert c.post("/api/report?type=" + k, json=j).data.startswith(b"%PDF"), k
    assert c.get("/export/predictions.csv").data and c.get("/documentation").status_code == 200
def test_simulation_profiles_quality():
    assert c.post("/api/simulate", json={"step": 79}).get_json()["status"] == "Critical"
    assert c.get("/api/events").get_json()[0]["machine"] == "SIM-1"
    assert any(a["machine"] == "SIM-1" for a in c.get("/api/records").get_json()["alerts"])
    assert c.post("/api/profiles", json={"machine": "M-1", "type": "Pump", "status": "Idle"}).status_code == 200
    assert c.post("/api/profiles", json={"machine": "M-1", "type": "Pump", "status": "x"}).status_code == 400
    j = c.post("/api/analyze", data={"demo": "1"}).get_json()
    assert c.post("/api/report?type=quality", json=j).data.startswith(b"%PDF")
