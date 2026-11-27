"""Cross-cutting security controls: hashing, sessions, headers, audit logging."""
import json
import logging
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps
from logging.handlers import RotatingFileHandler

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from flask import abort, current_app, flash, g, redirect, request, session, url_for

from . import db

# Argon2id: winner of the Password Hashing Competition, memory-hard,
# OWASP's first recommendation. Salt is random per hash and stored in the hash.
_hasher = PasswordHasher(time_cost=3, memory_cost=64 * 1024, parallelism=2)

# Pre-computed hash used to equalise timing when a username does not exist,
# so attackers cannot discover valid accounts by measuring response time.
_DUMMY_HASH = _hasher.hash("dummy-password-for-timing-equalisation")

security_log = logging.getLogger("security")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(stored_hash, password: str) -> bool:
    try:
        return _hasher.verify(stored_hash or _DUMMY_HASH, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(stored_hash: str) -> bool:
    return _hasher.check_needs_rehash(stored_hash)


def breach_checker():
    """Return the HIBP checker when enabled in config, else None."""
    if current_app.config.get("HIBP_ENABLED"):
        from .validators import check_breached_password
        return check_breached_password
    return None


def burn_dummy_verify(password: str) -> None:
    verify_password(_DUMMY_HASH, password)


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        extra = getattr(record, "event", None)
        if extra:
            payload.update(extra)
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def configure_logging(app) -> None:
    log_dir = app.config["LOG_DIR"]
    log_dir.mkdir(parents=True, exist_ok=True)

    sec_handler = RotatingFileHandler(log_dir / "security.log", maxBytes=1_000_000, backupCount=5)
    sec_handler.setFormatter(JsonFormatter())
    security_log.setLevel(logging.INFO)
    security_log.handlers = [sec_handler]
    security_log.propagate = False

    err_handler = RotatingFileHandler(log_dir / "error.log", maxBytes=1_000_000, backupCount=5)
    err_handler.setFormatter(JsonFormatter())
    err_handler.setLevel(logging.ERROR)
    app.logger.addHandler(err_handler)


def client_ip() -> str:
    # Behind a reverse proxy you would configure werkzeug's ProxyFix instead.
    return request.remote_addr or "unknown"


def audit(event_type: str, user_id=None, identifier=None, detail=None, level=logging.INFO) -> None:
    """Write a security event to BOTH the database (for the admin dashboard)
    and the JSON log file (for SIEM/forensics). Passwords are never logged."""
    ip = client_ip()
    ua = request.headers.get("User-Agent", "")
    if identifier:
        identifier = str(identifier)[:80]
    db.log_event(event_type, user_id, identifier, ip, ua, detail)
    security_log.log(level, event_type, extra={"event": {
        "event_type": event_type, "user_id": user_id, "identifier": identifier,
        "ip": ip, "user_agent": ua[:200], "detail": detail, "path": request.path,
    }})


# ---------------------------------------------------------------------------
# Sessions
# ---------------------------------------------------------------------------

def _now() -> datetime:
    return datetime.now(timezone.utc)


def start_session(user) -> None:
    """Prevent session fixation: discard any pre-login session data and issue
    a fresh session bound to the user's current session_version."""
    old_sid = session.get("sid")
    if old_sid:
        db.delete_session_record(old_sid)
    session.clear()
    sid = secrets.token_urlsafe(32)
    db.create_session_record(sid, user["id"], client_ip(), request.headers.get("User-Agent", ""))
    session.permanent = True
    session["sid"] = sid
    session["user_id"] = user["id"]
    session["role"] = user["role"]
    session["session_version"] = user["session_version"]
    session["login_at"] = _now().isoformat()
    session["last_seen"] = _now().isoformat()


def end_session() -> None:
    """Revoke server-side, then clear the cookie."""
    sid = session.get("sid")
    if sid:
        db.delete_session_record(sid)
    session.clear()


def load_logged_in_user() -> None:
    """Runs before every request. Enforces idle timeout, absolute timeout and
    server-side revocation (password change logs out other sessions)."""
    g.user = None
    user_id = session.get("user_id")
    if user_id is None:
        return

    now = _now()
    idle_limit: timedelta = current_app.config["PERMANENT_SESSION_LIFETIME"]
    abs_limit: timedelta = current_app.config["ABSOLUTE_SESSION_LIFETIME"]
    try:
        last_seen = datetime.fromisoformat(session.get("last_seen"))
        login_at = datetime.fromisoformat(session.get("login_at"))
    except (TypeError, ValueError):
        end_session()
        return

    if now - last_seen > idle_limit or now - login_at > abs_limit:
        reason = "idle" if now - last_seen > idle_limit else "absolute"
        db.log_event("SESSION_TIMEOUT", user_id, None, client_ip(),
                     request.headers.get("User-Agent", ""), reason)
        security_log.info("SESSION_TIMEOUT", extra={"event": {"user_id": user_id, "detail": reason}})
        end_session()
        flash("Your session expired due to inactivity. Please log in again.", "warning")
        return

    user = db.find_user_by_id(user_id)
    if (user is None or user["session_version"] != session.get("session_version")
            or not db.session_record_valid(session.get("sid", ""), user_id)):
        end_session()
        flash("Your session is no longer valid. Please log in again.", "warning")
        return

    # Static asset requests shouldn't count as user activity.
    if request.endpoint != "static":
        session["last_seen"] = now.isoformat()
    g.user = user


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("user") is None:
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "admin":
            audit("ACCESS_DENIED", g.user["id"], detail=f"non-admin requested {request.path}",
                  level=logging.WARNING)
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def is_safe_redirect(target) -> bool:
    """Only allow relative, same-site paths - blocks open redirects such as
    ?next=https://evil.example or ?next=//evil.example."""
    if not target or not isinstance(target, str):
        return False
    return target.startswith("/") and not target.startswith("//") and "\\" not in target


# ---------------------------------------------------------------------------
# HTTP security headers
# ---------------------------------------------------------------------------

CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "object-src 'none'; "
    "base-uri 'none'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)


def set_security_headers(response):
    h = response.headers
    h["Content-Security-Policy"] = CSP
    h["X-Content-Type-Options"] = "nosniff"
    h["X-Frame-Options"] = "DENY"
    h["Referrer-Policy"] = "no-referrer"
    h["Permissions-Policy"] = "geolocation=(), camera=(), microphone=(), payment=()"
    h["Cross-Origin-Opener-Policy"] = "same-origin"
    h["Cross-Origin-Resource-Policy"] = "same-origin"
    h["Cross-Origin-Embedder-Policy"] = "require-corp"
    if request.is_secure:
        h["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    # Authenticated pages must not be cached by the browser or proxies
    # (prevents viewing a profile with the Back button after logout).
    if request.endpoint != "static":
        h["Cache-Control"] = "no-store, max-age=0"
        h["Pragma"] = "no-cache"
    # Don't advertise the server stack.
    h["Server"] = "SSP"
    return response
