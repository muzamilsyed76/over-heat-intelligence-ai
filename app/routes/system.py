import io
import os
import tempfile

from flask import Blueprint, current_app, jsonify, request, send_file

import config
from ..database import backup
from ..services import insights

bp = Blueprint("system", __name__)


@bp.before_request
def local_only_backup():
    if config.PUBLIC_HOST and request.path in ("/api/backup", "/api/restore"):
        return jsonify(error="Backup and restore are disabled on the public demo."), 403


def backup_folder():
    return os.path.join(os.path.dirname(os.path.abspath(current_app.config["DB_PATH"])), "backups")


@bp.get("/api/backup")
def download():
    with tempfile.TemporaryDirectory() as tmp:
        path = backup.make_backup(current_app.config["DB_PATH"], tmp)
        with open(path, "rb") as f:
            data = io.BytesIO(f.read())
    return send_file(data, mimetype="application/octet-stream", as_attachment=True, download_name=os.path.basename(path))


@bp.post("/api/restore")
def restore():
    request.max_content_length = config.MAX_RESTORE
    if request.form.get("confirm") != "RESTORE":
        raise ValueError("Send confirm=RESTORE to replace the current data.")
    f = request.files.get("file")
    if not f:
        raise ValueError("Choose a backup file.")
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "upload.db")  # fixed name: the client filename is never used
        f.save(path)
        safety = backup.restore(path, current_app.config["DB_PATH"], backup_folder())
    return jsonify(ok=True, previous_data_saved_as=os.path.basename(safety))


@bp.get("/api/system")
def details():
    return jsonify(insights.system())
