from flask import Flask

from .config import Settings
from .extensions.db import init_db
from .routes.movie_routes import movies_bp
from .routes.upload_routes import upload_bp
from .utils.response import err


def create_app(settings: Settings | None = None) -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")

    s = settings or Settings.from_env()
    app.config["SETTINGS"] = s

    init_db(app, s)

    app.register_blueprint(upload_bp, url_prefix="/api")
    app.register_blueprint(movies_bp, url_prefix="/api")

    @app.get("/")
    def index():
        from flask import render_template

        return render_template("index.html")

    @app.get("/api/health")
    def health():
        from flask import jsonify

        return jsonify({"status": "ok", "db": s.mongodb_db}), 200

    @app.get("/api/openapi.json")
    def openapi():
        from flask import jsonify

        from .utils.openapi import OPENAPI_SPEC

        return jsonify(OPENAPI_SPEC), 200

    @app.errorhandler(500)
    def handle_500(_exc):  
        return err("Internal server error", 500)

    return app

