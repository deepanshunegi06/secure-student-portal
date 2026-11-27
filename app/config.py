"""Application configuration.

All security-relevant knobs live here so they can be reviewed in one place.
"""
import os
import secrets
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"
LOG_DIR = BASE_DIR / "logs"


def _load_or_create_secret_key() -> str:
    """Use SECRET_KEY from the environment, otherwise a random key persisted
    in instance/secret_key with owner-only permissions. Never hard-coded."""
    env_key = os.environ.get("SECRET_KEY")
    if env_key:
        return env_key
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    key_file = INSTANCE_DIR / "secret_key"
    if key_file.exists():
        return key_file.read_text().strip()
    key = secrets.token_hex(32)
    key_file.write_text(key)
    os.chmod(key_file, 0o600)
    return key


class Config:
    SECRET_KEY = None  # filled in by create_app()
    DATABASE = os.environ.get("DATABASE_PATH", str(INSTANCE_DIR / "portal.db"))

    # --- Session security -------------------------------------------------
    SESSION_COOKIE_NAME = "ssp_session"
    SESSION_COOKIE_HTTPONLY = True          # JS cannot read the cookie
    SESSION_COOKIE_SAMESITE = "Strict"      # blocks cross-site sending (CSRF defence in depth)
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"  # set 1 behind HTTPS
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=int(os.environ.get("IDLE_TIMEOUT_MINUTES", "15")))
    ABSOLUTE_SESSION_LIFETIME = timedelta(hours=8)  # hard cap even if user stays active

    # --- Brute-force protection -------------------------------------------
    MAX_FAILED_LOGINS = 5
    LOCKOUT_DURATION = timedelta(minutes=15)
    RATELIMIT_STORAGE_URI = "memory://"
    RATELIMIT_HEADERS_ENABLED = True
    LOGIN_RATE_LIMIT = "10 per minute"
    REGISTER_RATE_LIMIT = "5 per minute"

    # --- Password policy -------------------------------------------------
    # HaveIBeenPwned k-anonymity breach check (only a 5-char hash prefix is sent).
    HIBP_ENABLED = os.environ.get("HIBP_ENABLED", "1") == "1"

    # --- CSRF --------------------------------------------------------------
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600

    # --- Request limits ----------------------------------------------------
    MAX_CONTENT_LENGTH = 16 * 1024  # 16 KB; forms are tiny, reject oversized bodies

    TESTING = False
    DEBUG = False  # never expose the Werkzeug debugger


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False  # individual tests re-enable it to prove CSRF works
    RATELIMIT_ENABLED = False
    HIBP_ENABLED = False  # no network calls in unit tests
