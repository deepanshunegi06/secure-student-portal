"""Security Lab - interactive, side-by-side attack demonstrations.

Everything here runs in an ISOLATED SANDBOX:
  * the SQL-injection demo uses a throw-away in-memory SQLite database per
    request, never the real portal database;
  * that sandbox connection is read-only (SQLite authorizer denies every
    statement except SELECT/READ) and has an instruction budget, so even a
    malicious payload cannot modify data or burn CPU;
  * the brute-force demo targets an in-memory demo account.

The deliberately vulnerable query exists ONLY inside `_run_vulnerable_query`
for teaching purposes. The real application never builds SQL from input.
"""
import hashlib
import secrets
import sqlite3
import time

from flask import Blueprint, current_app, jsonify, render_template, request
from markupsafe import escape

from . import limiter
from .security import hash_password, verify_password
from .validators import (BRANCHES, GENDERS, PASSWORD_MIN, check_breached_password, password_checks,
                         validate_choice, validate_email, validate_name, validate_phone,
                         validate_roll_number, validate_semester)

bp = Blueprint("lab", __name__, url_prefix="/lab")

MAX_INPUT = 200

SANDBOX_USERS = [
    (1, "admin", "Adm1n#2024", "admin"),
    (2, "asha", "sunflower22", "student"),
    (3, "rahul", "cricket@123", "student"),
]


@bp.route("/")
def index():
    return render_template("lab.html", demo_password=DEMO_LOGIN_PHRASE, max_failed=current_app.config["MAX_FAILED_LOGINS"],
                           lockout_minutes=int(current_app.config["LOCKOUT_DURATION"].total_seconds() // 60))


def _json_input(*keys):
    data = request.get_json(silent=True) or {}
    return [str(data.get(k, ""))[:MAX_INPUT] for k in keys]


# ---------------------------------------------------------------------------
# 1. SQL injection
# ---------------------------------------------------------------------------

def _sandbox() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password TEXT, role TEXT)")
    conn.executemany("INSERT INTO users VALUES (?, ?, ?, ?)", SANDBOX_USERS)
    conn.commit()

    allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}

    def authorizer(action, *_):
        return sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY

    conn.set_authorizer(authorizer)
    budget = {"n": 0}

    def progress():
        budget["n"] += 1
        return 1 if budget["n"] > 500 else 0  # abort runaway queries

    conn.set_progress_handler(progress, 1000)
    return conn


def _run_vulnerable_query(username: str, password: str) -> dict:
    """INTENTIONALLY VULNERABLE (teaching sandbox only): string concatenation."""
    parts = [
        {"t": "SELECT id, username, role FROM users WHERE username = '", "u": False},
        {"t": username, "u": True},
        {"t": "' AND password = '", "u": False},
        {"t": password, "u": True},
        {"t": "'", "u": False},
    ]
    query = "".join(p["t"] for p in parts)
    conn = _sandbox()
    try:
        rows = conn.execute(query).fetchall()  # nosec B608  # nosemgrep  # NOSONAR - deliberate, sandboxed, read-only demo
        return {"parts": parts, "rows": [list(r) for r in rows], "error": None}
    except sqlite3.Error as e:
        return {"parts": parts, "rows": [], "error": str(e)}
    finally:
        conn.close()


def _run_secure_query(username: str, password: str) -> dict:
    conn = _sandbox()
    try:
        rows = conn.execute(
            "SELECT id, username, role FROM users WHERE username = ? AND password = ?", (username, password)
        ).fetchall()
        return {"query": "SELECT id, username, role FROM users WHERE username = ? AND password = ?",
                "params": [username, password], "rows": [list(r) for r in rows], "error": None}
    finally:
        conn.close()


@bp.route("/api/sqli", methods=["POST"])
@limiter.limit("60 per minute")
def api_sqli():
    username, password = _json_input("username", "password")
    vuln = _run_vulnerable_query(username, password)
    safe = _run_secure_query(username, password)
    legit = any(u == username and p == password for _, u, p, _ in SANDBOX_USERS)
    vuln["verdict"] = ("error" if vuln["error"] else
                       "login" if vuln["rows"] and legit else
                       "bypassed" if vuln["rows"] else "failed")
    safe["verdict"] = "login" if safe["rows"] else "failed"
    return jsonify(vulnerable=vuln, secure=safe)


# ---------------------------------------------------------------------------
# 2. Password hashing
# ---------------------------------------------------------------------------

def _throughput(fn, seconds: float = 0.15) -> float:
    n, start = 0, time.perf_counter()
    while time.perf_counter() - start < seconds:
        fn()
        n += 1
    return n / (time.perf_counter() - start)


@bp.route("/api/hash", methods=["POST"])
@limiter.limit("20 per minute")
def api_hash():
    (password,) = _json_input("password")
    if not password:
        return jsonify(error="Enter a password."), 400
    pw = password.encode()
    # Deliberately weak algorithms, shown ONLY as the insecure counter-example
    # in the teaching lab; never used to store anything. Reviewed exception.
    md5 = hashlib.md5(pw, usedforsecurity=False).hexdigest()  # nosec B324  # nosemgrep  # NOSONAR
    sha1 = hashlib.sha1(pw, usedforsecurity=False).hexdigest()  # nosec B324  # nosemgrep  # NOSONAR
    t0 = time.perf_counter()
    a1 = hash_password(password)
    argon_ms = (time.perf_counter() - t0) * 1000
    a2 = hash_password(password)
    md5_rate = _throughput(lambda: hashlib.md5(pw, usedforsecurity=False).digest())  # nosec B324  # nosemgrep  # NOSONAR
    argon_rate = 1000 / argon_ms if argon_ms else 0
    return jsonify(
        md5=md5, sha1=sha1, argon1=a1, argon2=a2, argon_ms=round(argon_ms, 1),
        md5_rate=round(md5_rate), argon_rate=round(argon_rate, 1),
        slowdown=round(md5_rate / argon_rate) if argon_rate else None,
        same_md5=True, argon_differs=a1 != a2,
    )


# ---------------------------------------------------------------------------
# 3. Brute force + lockout (in-memory demo account, real Argon2id verify)
# ---------------------------------------------------------------------------

DEMO_LOGIN_PHRASE = "purple tiger lamp river"
_demo_hash = None


@bp.route("/api/bruteforce", methods=["POST"])
@limiter.limit("10 per minute")
def api_bruteforce():
    global _demo_hash
    if _demo_hash is None:
        _demo_hash = hash_password(DEMO_LOGIN_PHRASE)
    data = request.get_json(silent=True) or {}
    guesses = [str(g)[:64] for g in (data.get("guesses") or [])][:8]
    max_failed = current_app.config["MAX_FAILED_LOGINS"]
    failures, locked, timeline = 0, False, []
    for i, guess in enumerate(guesses, 1):
        t0 = time.perf_counter()
        if locked:
            verify_password(None, guess)  # equal timing, result ignored
            outcome = "blocked"
        elif verify_password(_demo_hash, guess):
            outcome = "success"
            failures = 0
        else:
            failures += 1
            outcome = "failed"
            if failures >= max_failed:
                locked = True
                outcome = "locked"
        timeline.append({"n": i, "guess": guess, "outcome": outcome, "failures": failures,
                         "ms": round((time.perf_counter() - t0) * 1000)})
    return jsonify(timeline=timeline, locked=locked)


# ---------------------------------------------------------------------------
# 4. Input validation playground (uses the REAL validators)
# ---------------------------------------------------------------------------

VALIDATION_RULES = {
    "full_name": ("Letters and single spaces only, at most 60 characters", validate_name),
    "email": ("RFC-valid email address, at most 254 characters", validate_email),
    "roll_number": ("Exactly 10-12 letters or digits", validate_roll_number),
    "semester": ("Exactly one of 1, 2, 3, 4, 5, 6, 7, 8", validate_semester),
    "phone": ("10-digit Indian mobile starting with 6-9", validate_phone),
    "branch": ("One of: " + ", ".join(BRANCHES), None),
    "gender": ("One of: " + ", ".join(GENDERS), None),
}


@bp.route("/api/validate", methods=["POST"])
@limiter.limit("120 per minute")
def api_validate():
    field, value = _json_input("field", "value")
    if field not in VALIDATION_RULES:
        return jsonify(error="Unknown field"), 400
    rule, fn = VALIDATION_RULES[field]
    errors = {}
    if field == "branch":
        cleaned = validate_choice(value, BRANCHES, errors, field, "branch")
    elif field == "gender":
        cleaned = validate_choice(value, GENDERS, errors, field, "gender")
    else:
        cleaned = fn(value, errors)
    ok = field not in errors
    return jsonify(ok=ok, rule=rule, cleaned=cleaned if ok else None, error=errors.get(field))


# ---------------------------------------------------------------------------
# 5. XSS
# ---------------------------------------------------------------------------

XSS_SIGNS = [("<script", "Script tag"), ("onerror", "Event-handler attribute"), ("onload", "Event-handler attribute"),
             ("onclick", "Event-handler attribute"), ("javascript:", "javascript: URL"), ("<iframe", "Embedded frame"),
             ("<svg", "SVG element"), ("<img", "Image tag"), ("document.cookie", "Cookie theft attempt")]


@bp.route("/api/xss", methods=["POST"])
@limiter.limit("60 per minute")
def api_xss():
    (payload,) = _json_input("payload")
    low = payload.lower()
    found = sorted({label for sign, label in XSS_SIGNS if sign in low})
    return jsonify(escaped=str(escape(payload)), findings=found,
                   name_rule_ok=validate_name(payload, {}) is not None)


# ---------------------------------------------------------------------------
# 6. Live password strength (used by registration + change password forms)
# ---------------------------------------------------------------------------

@bp.route("/api/password-strength", methods=["POST"])
@limiter.limit("40 per minute")
def api_password_strength():
    password, email, name = _json_input("password", "email", "name")
    checks = password_checks(password, email, name)
    rules = {"len": checks[0][1] and checks[1][1], "common": checks[2][1], "personal": checks[3][1]}
    breached = None
    if current_app.config.get("HIBP_ENABLED") and len(password) >= 8:
        breached = check_breached_password(password, timeout=2.0)
    rules["breach"] = breached == 0 if breached is not None else None
    length_score = min(len(password) / PASSWORD_MIN, 1.6)
    score = 0
    if password:
        score = 1
        if length_score >= 1 and rules["common"] and rules["personal"]:
            score = 3 if length_score < 1.4 else 4
        elif len(password) >= 10:
            score = 2
        if breached:
            score = 1
    return jsonify(rules=rules, breached=breached, score=score)


# ---------------------------------------------------------------------------
# 7. CSRF probe - protected by the global CSRFProtect like every POST
# ---------------------------------------------------------------------------

@bp.route("/api/csrf-probe", methods=["POST"])
@limiter.limit("60 per minute")
def api_csrf_probe():
    return jsonify(ok=True, message="Request accepted: a valid CSRF token was presented.",
                   nonce=secrets.token_hex(4))
