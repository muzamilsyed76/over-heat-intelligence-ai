import json
import os

from flask import Blueprint, jsonify, request, send_file

import config
from .. import ml
from ..database import db
from ..ml import original
from ..services import insights, uploads
from ..validation.inputs import page

bp = Blueprint("insights", __name__)
ORIGINAL_DATA = os.path.join(config.ROOT, "data", "original", "iot_sensor_telemetry.csv")


def arg(name):
    return request.args.get(name, "")[:100]


@bp.get("/api/overview")
def overview():
    return jsonify(insights.overview(arg("machine"), arg("from"), arg("to"), arg("source")))


@bp.get("/api/fleet")
def fleet():
    return jsonify(insights.fleet())


@bp.get("/api/series")
def series():
    return jsonify(insights.series(arg("machine"), arg("from"), arg("to"), arg("source")))


@bp.get("/api/analyses")
def analyses():
    return jsonify(db.run("SELECT id,created,rows,source, result IS NOT NULL AS stored FROM analyses ORDER BY id DESC LIMIT ?", (page(50)[0],)))


@bp.get("/api/analyses/latest")
def latest():
    return jsonify(insights.analysis())


@bp.get("/api/analyses/<int:number>")
def one(number):
    found = insights.analysis(number)
    return jsonify(found) if found else (jsonify(error="Analysis not found."), 404)


@bp.get("/api/predictions")
def predictions():
    return jsonify(db.run("SELECT * FROM predictions ORDER BY id DESC LIMIT ?", (page(100)[0],)))


@bp.get("/api/anomalies")
def anomalies():
    w, args = insights.where(arg("machine"))
    return jsonify(db.run(f"SELECT * FROM anomalies{w} ORDER BY id DESC LIMIT ?", (*args, page(100)[0])))


@bp.get("/api/models/original")
def original_info():
    runs = db.run("SELECT created,source,result FROM model_runs WHERE model='original' ORDER BY id DESC LIMIT 1")
    latest_run = {**runs[0], "result": json.loads(runs[0]["result"])} if runs else None
    return jsonify(notebook=original.NOTEBOOK_RECORD, latest=latest_run, dataset_available=os.path.exists(ORIGINAL_DATA))


@bp.post("/api/models/original")
def original_run():
    """Train and evaluate on the internship CSV shipped with the project, or on an uploaded file."""
    if request.form.get("internship"):
        if not os.path.exists(ORIGINAL_DATA):
            raise ValueError("The internship dataset is not in data/original.")
        raw, source = ml.pipeline_read(ORIGINAL_DATA), "internship dataset"
        mp = ml.suggest(raw.columns)
    else:
        raw, source = uploads.read_frame(), "uploaded file"
        mp = ml.suggest(raw.columns)
    result = original.evaluate(original.prepare(ml.clean(raw, mp)[0]))
    db.run("INSERT INTO model_runs(model,source,result) VALUES('original',?,?)", (source, json.dumps(result)))
    return jsonify(source=source, result=result)
