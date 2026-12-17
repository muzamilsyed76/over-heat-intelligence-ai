import os

import pandas as pd
import pytest

from app import create_app, ml
from app.ml import original
from conftest import ROOT

CSV = os.path.join(ROOT, "data", "original", "iot_sensor_telemetry.csv")


def cleaned():
    raw = pd.read_csv(CSV)
    return ml.clean(raw, ml.suggest(raw.columns))[0]


def test_original_reproduces_the_notebook():
    r = original.evaluate(original.prepare(cleaned()))
    record = original.NOTEBOOK_RECORD
    assert {k: v["rows"] for k, v in r["split"].items()} == record["rows"]
    assert round(r["threshold"], 3) == record["threshold"]
    assert round(r["pr_auc"], 3) == record["pr_auc"]
    for k in ("precision", "recall", "f1"):
        assert round(r["tuned"][k], 2) == record[k]
    assert r["parameters"]["n_estimators"] == 300 and r["parameters"]["random_state"] == 42


def test_original_features_are_not_mixed_with_enhanced():
    d = original.features(original.prepare(cleaned()))
    assert [c for c in d.columns if c not in ("Timestamp", "Failure_In_24_Hours")] == original.FEATURES
    enhanced = ml.predict(cleaned())["importance"]
    assert {"temp_mean_24h", "vib_std_24h"} <= set(enhanced)
    assert not set(enhanced) & set(original.FEATURES)


def test_irregular_or_multi_machine_data_is_refused():
    d = cleaned()
    with pytest.raises(ValueError, match="hour"):
        original.prepare(d.drop(index=5))
    with pytest.raises(ValueError, match="one machine"):
        original.prepare(pd.concat([d, d.assign(machine="M-2")]))


def test_stored_analysis_reports_and_overview(tmp_path):
    c = create_app(str(tmp_path / "r.db")).test_client()
    assert c.get("/api/overview").get_json()["total"] == 0
    assert c.get("/reports/full.pdf").status_code == 400
    c.post("/api/analyze", data={"demo": "1"})
    c.post("/api/simulate", json={"step": 79, "machine": "SIM-2"})
    for kind in ("full", "quality", "health", "prediction", "anomaly", "maintenance", "simulation"):
        assert c.get(f"/reports/{kind}.pdf").data.startswith(b"%PDF"), kind
        assert c.get(f"/api/report-preview/{kind}").get_json()["sections"], kind
    o = c.get("/api/overview").get_json()
    assert o["total"] == 6 and o["healthy"] + o["warning"] + o["critical"] == 6
    assert c.get("/api/anomalies").get_json() and c.get("/api/fleet").get_json()
    assert c.post("/api/simulate", json={"step": 1, "machine": "DEMO-1"}).status_code == 400
