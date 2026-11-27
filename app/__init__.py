"""Secure Student Registration & Login Portal - application factory."""
import json
import logging

from flask import Flask, abort, g, jsonify, render_template, request, send_from_directory, session
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFError, CSRFProtect
from werkzeug.exceptions import HTTPException

from .config import BASE_DIR, LOG_DIR, Config, _load_or_create_secret_key

REPORT_DIR = BASE_DIR / "security-reports"
# Only these files can be downloaded from /report/files/<name> (allow-list,
# so path traversal such as ../../instance/secret_key is impossible).
DOWNLOADABLE_REPORTS = ("zap-report.html", "zap-report.md", "attack-simulation-report.md",
                        "sonarqube-report.md", "bandit-report.txt", "semgrep-report.txt",
                        "pip-audit-report.txt", "pytest-report.txt")

DEFAULT_SUMMARY = {
    "generated_at": None,
    "tests": {"passed": 0, "failed": 0, "coverage": 0},
    "zap": {"high": 0, "medium": 0, "low": 0, "info": 0, "alerts": []},
    "sonarqube": {"gate": "N/A", "bugs": 0, "vulnerabilities": 0, "hotspots": 0, "code_smells": 0,
                  "coverage": 0, "security_rating": "-", "reliability_rating": "-", "maintainability_rating": "-"},
    "bandit": {"high": 0, "medium": 0, "low": 0},
    "semgrep": {"findings": 0, "rules": 0},
    "pip_audit": {"vulns": 0, "packages": 0},
    "attack_sim": {"passed": 0, "total": 0, "checks": []},
}


def load_summary() -> dict:
    try:
        data = json.loads((REPORT_DIR / "summary.json").read_text())
    except (OSError, ValueError):
        return DEFAULT_SUMMARY
    merged = {k: (dict(v, **data.get(k, {})) if isinstance(v, dict) else data.get(k, v))
              for k, v in DEFAULT_SUMMARY.items()}
    return merged

csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address)  # limits are per-endpoint (login, register)

ERROR_MESSAGES = {
    400: ("Bad request", "Your request could not be processed. Please check the form and try again."),
    403: ("Access denied", "You do not have permission to view this page."),
    404: ("Page not found", "The page you requested does not exist."),
    405: ("Not allowed", "That action is not allowed."),
    413: ("Request too large", "Your request was too large."),
    429: ("Too many requests", "Too many attempts. Please wait a minute and try again."),
    500: ("Something went wrong", "Unable to process your request. Please try again later."),
}


def create_app(config_object=Config, overrides=None) -> Flask:
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config_object)
    app.config["LOG_DIR"] = LOG_DIR
    if overrides:
        app.config.update(overrides)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = _load_or_create_secret_key()

    from . import admin, auth, db, lab, profile, security

    security.configure_logging(app)
    csrf.init_app(app)
    limiter.init_app(app)

    app.teardown_appcontext(db.close_db)
    db.register_cli(app)
    with app.app_context():
        db.init_db()

    app.before_request(security.load_logged_in_user)
    app.after_request(security.set_security_headers)

    app.register_blueprint(auth.bp)
    app.register_blueprint(profile.bp)
    app.register_blueprint(admin.bp)
    app.register_blueprint(lab.bp)

    @app.context_processor
    def inject_summary():
        return {"summary": load_summary()}

    @app.route("/report")
    def report():
        return render_template("report.html")

    @app.route("/report/files/<name>")
    def report_file(name):
        if name not in DOWNLOADABLE_REPORTS or not (REPORT_DIR / name).exists():
            abort(404)
        return send_from_directory(REPORT_DIR, name, as_attachment=not name.endswith(".html"))

    @app.route("/session/ping", methods=["POST"])
    @security.login_required
    def session_ping():
        """'Stay signed in' button: any authenticated request refreshes last_seen."""
        return jsonify(ok=True, idle_seconds=int(app.config["PERMANENT_SESSION_LIFETIME"].total_seconds()))

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/health")
    def health():
        return {"status": "ok"}

    # ---- Error handling: generic message to user, details only in logs ------
    def render_error(code):
        title, message = ERROR_MESSAGES.get(code, ERROR_MESSAGES[500])
        return render_template("error.html", code=code, title=title, message=message), code

    @app.errorhandler(CSRFError)
    def handle_csrf(e):
        security.audit("CSRF_REJECTED", user_id=g.user["id"] if g.get("user") else None,
                       detail=e.description, level=logging.WARNING)
        return render_error(400)

    @app.errorhandler(429)
    def handle_ratelimit(e):
        security.audit("RATE_LIMITED", identifier=request.form.get("identifier") or request.form.get("email"),
                       detail=str(e.description), level=logging.WARNING)
        return render_error(429)

    @app.errorhandler(HTTPException)
    def handle_http(e):
        return render_error(e.code if e.code in ERROR_MESSAGES else 500)

    @app.errorhandler(Exception)
    def handle_unexpected(e):
        # Full stack trace -> logs/error.log ; user sees a generic page.
        app.logger.exception("Unhandled exception on %s %s", request.method, request.path)
        return render_error(500)

    return app
