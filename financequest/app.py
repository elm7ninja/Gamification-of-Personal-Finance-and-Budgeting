import os
import secrets
from pathlib import Path
"""FinanceQuest team starter. Frontend demo is preserved; APIs are intentional TODOs."""

from flask import Flask, jsonify, render_template, request, session
from routes import auth, transactions, budgets, savings, mascot, dashboard
from services import database


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("FINANCEQUEST_SECRET_KEY"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get(
            "FINANCEQUEST_HTTPS"
        ) == "1" 
    )

    if not app.config["SECRET_KEY"]:
        secret_path = Path(app.instance_path) / ".secret_key"
        secret_path.parent.mkdir(parents=True, exist_ok=True)

        if not secret_path.exists():
            secret_path.write_text(
                secrets.token_hex(32),
                encoding="utf-8"
            )

        app.config["SECRET_KEY"] = secret_path.read_text(
            encoding="utf-8"
        ).strip()

    if test_config:
        app.config.update(test_config)

    # Register SQLite database connection management.
    database.init_app(app)

    # Create database tables if they do not already exist.
    with app.app_context():
        database.init_db()

    # Register the feature blueprints.
    for module in (auth, transactions, budgets, savings, mascot, dashboard):
        app.register_blueprint(module.bp)

    @app.get("/api/csrf")
    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(32)

        return jsonify(csrf_token=session["csrf_token"])

    @app.before_request
    def protect_requests():
        if request.method not in ("POST", "PATCH", "PUT", "DELETE"):
            return

        if not request.path.startswith("/api/"):
            return

        expected = session.get("csrf_token")
        supplied = request.headers.get("X-CSRF-Token", "")

        if not expected or not secrets.compare_digest(expected, supplied):
            return jsonify(error="Invalid security token"), 403

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/about")
    def about():
        return render_template("about.html")

    @app.get("/api/health")
    def health():
        return jsonify(status="ok", app="FinanceQuest")

    if app.testing:
        from flask.testing import FlaskClient

        class CSRFTestClient(FlaskClient):
            def open(self, *args, **kwargs):
                method = kwargs.get("method", "GET").upper()

                if method in ("POST", "PATCH", "PUT", "DELETE"):
                    headers = dict(kwargs.get("headers") or {})

                    if "X-CSRF-Token" not in headers:
                        token = super().open(
                            "/api/csrf", method="GET"
                        ).json["csrf_token"]

                        headers["X-CSRF-Token"] = token

                    kwargs["headers"] = headers

                return super().open(*args, **kwargs)

        app.test_client_class = CSRFTestClient

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
