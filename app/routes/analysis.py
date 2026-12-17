import io
import math

from flask import Blueprint, jsonify, request, send_file

from .. import ml
from ..database import db
from ..reports import builder
from ..services import insights, records, uploads
from ..validation.inputs import safe_cell

bp = Blueprint("analysis", __name__)


@bp.post("/api/preview")
def preview():
    df = uploads.read_frame()
    return jsonify(columns=list(df.columns), mapping=ml.suggest(df.columns), rows=len(df), head=df.head(5).astype(str).values.tolist())


@bp.post("/api/analyze")
def analyze():
    df = uploads.read_frame()
    mp = uploads.mapping(df)
    keep = {}
    result = ml.analyze(df, mp, keep)
    records.save_analysis(result, keep["frame"], "demo" if request.form.get("demo") else "upload")
    return jsonify(result)


@bp.post("/api/clean")
def cleaned():
    df = uploads.read_frame()
    d = ml.clean(df, uploads.mapping(df))[0]
    d["machine"] = d.machine.map(safe_cell)
    return send_file(io.BytesIO(d.to_csv(index=False).encode()), mimetype="text/csv", as_attachment=True, download_name="cleaned.csv")


@bp.post("/api/manual")
def manual():
    j = request.get_json(silent=True) or {}
    base = ml.demo()
    cols = {"temperature": "Sensor_Temp_C", "vibration": "Sensor_Vibration_mm", "voltage": "Sensor_Voltage_V"}
    out = []
    for k, c in cols.items():
        try:
            v = float(j.get(k))
        except (TypeError, ValueError):
            raise ValueError(f"Enter a number for {k}.")
        lo, hi = ml.LIMITS[k]
        if not math.isfinite(v) or not lo <= v <= hi:
            raise ValueError(f"{k} must be between {lo} and {hi}.")
        normal = base[base.Failure_Label == 0][c]
        z = abs(v - normal.median()) / normal.std()
        out.append(f"{k}: {'far outside' if z > 3 else 'outside' if z > 2 else 'within'} the typical synthetic demo range")
    if "machine" in j:
        records.save_manual(j)
    return jsonify(findings=out, note="Threshold comparison only. A single reading cannot predict failure.")


def chosen(kind):
    number = request.args.get("analysis", type=int)
    found = None if kind in ("maintenance", "simulation") else insights.analysis(number)
    return builder.sections(kind, found)


def send(kind, report):
    db.run("INSERT INTO reports(kind) VALUES(?)", (kind,))
    return send_file(builder.pdf(report), mimetype="application/pdf", as_attachment=True, download_name=f"{kind}_report.pdf")


@bp.get("/api/report-preview/<kind>")
def preview_report(kind):
    return jsonify(chosen(kind))


@bp.get("/reports/<kind>.pdf")
def download_report(kind):
    return send(kind, chosen(kind))


@bp.post("/api/report")
def report():
    """Kept for existing API clients: builds from the analysis JSON in the request."""
    kind = request.args.get("type", "full")
    j = request.get_json(silent=True) or {}
    try:
        data = {"id": "-", "created": "now", **j} if j.get("machines") else insights.analysis()
        return send(kind, builder.sections(kind, data))
    except (KeyError, TypeError, AttributeError, StopIteration):
        raise ValueError("Run an analysis first.")
