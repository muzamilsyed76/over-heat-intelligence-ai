import io

import sklearn
from flask import Blueprint, current_app, jsonify, redirect, render_template, send_file

import config
from .. import ml
from ..database import db, migrations

bp = Blueprint("core", __name__)


PAGES = [("/", "overview", "Overview"), ("/data-studio", "data_studio", "Data Studio"), ("/machines", "machine_centre", "Machine Centre"),
         ("/live", "live_monitoring", "Live Monitoring"), ("/ai-lab", "ai_lab", "AI Lab"), ("/operations", "operations", "Operations"),
         ("/reports", "reports", "Reports"), ("/documentation", "documentation", "Documentation & System")]


def make_page(template, title):
    return lambda: render_template(template + ".html", pages=PAGES, active=template, title=title, version=config.VERSION)


for url, template, title in PAGES:
    bp.add_url_rule(url, template, make_page(template, title))


@bp.get("/static/docs.html")
def old_docs():
    return redirect("/documentation")


@bp.get("/api/health")
def health():
    """Every value here comes from a check run now."""
    try:
        check = db.run("PRAGMA quick_check")[0]["quick_check"]
        schema = migrations.version(current_app.config["DB_PATH"])
        ok = check == "ok" and schema == migrations.LATEST
    except Exception:
        current_app.logger.exception("Health check failed")
        check, schema, ok = "unreachable", None, False
    return jsonify(status="ok" if ok else "error", database="connected" if ok else check, schema_version=schema,
                   machine_learning="scikit-learn " + sklearn.__version__,
                   models="Random Forest, Logistic Regression, Isolation Forest (fitted per analysis)", version=config.VERSION), 200 if ok else 503


@bp.get("/sample.csv")
def sample():
    return send_file(io.BytesIO(ml.demo().to_csv(index=False).encode()), mimetype="text/csv", as_attachment=True, download_name="synthetic_demo.csv")
