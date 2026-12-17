import os
import shutil
import sqlite3

from flask import Flask, jsonify
from werkzeug.middleware.proxy_fix import ProxyFix

import config
from .database import db, migrations


def create_app(db_path=None):
    app = Flask(__name__, template_folder=os.path.join(config.ROOT, "templates"), static_folder=os.path.join(config.ROOT, "static"))
    path = db_path or config.DB_PATH
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    # Carry data over from version 0.5, which kept the database in the project root.
    if db_path is None and not os.environ.get("OVERHEAT_DB") and not os.path.exists(path) and os.path.exists(config.LEGACY_DB):
        shutil.copy2(config.LEGACY_DB, path)
    app.config.update(DB_PATH=path, MAX_CONTENT_LENGTH=config.MAX_UPLOAD, TRUSTED_HOSTS=config.TRUSTED_HOSTS)
    migrations.migrate(path)
    if config.PUBLIC_HOST:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

    from .routes import analysis, core, insights, machines, operations, system
    from .utils import security
    security.init_app(app)
    for module in (core, analysis, insights, machines, operations, system):
        app.register_blueprint(module.bp)

    @app.errorhandler(ValueError)
    def bad_request(e):
        return jsonify(error=str(e)), 400

    @app.errorhandler(413)
    def too_large(e):
        return jsonify(error="The file is larger than the upload limit."), 413

    @app.errorhandler(sqlite3.Error)
    def database_error(e):
        app.logger.exception("Database error")
        return jsonify(error="A database error occurred. See logs/overheat.log."), 500

    return app
