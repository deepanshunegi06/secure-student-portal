"""Attack-oriented tests: SQL injection, XSS, CSRF, session handling, headers,
RBAC, error handling and rate limiting."""
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from conftest import STUDENT, csrf_token_from, events

SQLI_PAYLOADS = [
    "' OR '1'='1",
    "' OR '1'='1' --",
    "' OR 1=1 --",
    "admin'--",
    "asha.verma@college.edu'--",
    "' UNION SELECT 1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16 --",
    "'; DROP TABLE users; --",
    "1; UPDATE users SET role='admin' --",
    "\" OR \"\"=\"",
]


# ---------------- SQL injection ----------------

@pytest.mark.parametrize("payload", SQLI_PAYLOADS)
def test_sqli_in_login_identifier_fails(app, client, student, payload):
    resp = client.post("/login", data={"identifier": payload, "password": payload})
    assert resp.status_code == 401
    assert client.get("/profile/").status_code == 302
    conn = sqlite3.connect(app.config["DATABASE"])
    assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1     # table intact
    assert conn.execute("SELECT role FROM users").fetchone()[0] == "student"


@pytest.mark.parametrize("payload", SQLI_PAYLOADS)
def test_sqli_in_password_field_fails(client, student, payload):
    resp = client.post("/login", data={"identifier": STUDENT["email"], "password": payload})
    assert resp.status_code == 401


def test_sqli_even_bypassing_validation_is_treated_as_data(app):
    """Defence in depth: call the DB layer directly with a payload that the
    validator would have blocked. The parameterised query still treats it as a
    literal string."""
    from app import db
    with app.app_context():
        assert db.find_user_by_identifier("' OR '1'='1") is None
        db.create_user({"full_name": "x'); DROP TABLE users; --", "email": "z@z.co",
                        "roll_number": "ZZZZZZZZZZ", "branch": "CSE", "semester": 1,
                        "gender": "Other"}, "hash")
        row = db.find_user_by_identifier("z@z.co")
        assert row["full_name"] == "x'); DROP TABLE users; --"   # stored verbatim, nothing executed
        assert db.user_count() == 1


def test_sqli_in_registration_rejected(app, register):
    resp = register(full_name="Robert'); DROP TABLE users;--", roll_number="' OR 1=1 --")
    assert resp.status_code == 400
    conn = sqlite3.connect(app.config["DATABASE"])
    assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
    assert conn.execute("SELECT name FROM sqlite_master WHERE name='users'").fetchone()


# ---------------- XSS ----------------

def test_xss_payload_in_failed_login_is_escaped_on_admin_dashboard(app, client, admin_user):
    payload = "<script>alert(document.cookie)</script>"
    client.post("/login", data={"identifier": payload, "password": "x"})
    client.post("/login", data={"identifier": admin_user["email"], "password": admin_user["password"]})
    body = client.get("/admin/security").data.decode()
    assert "<script>alert" not in body
    assert "&lt;script&gt;alert" in body


def test_reflected_identifier_is_not_echoed_unvalidated(client):
    resp = client.post("/login", data={"identifier": "\"><svg onload=alert(1)>", "password": "x"})
    assert b"<svg onload" not in resp.data


# ---------------- CSRF ----------------

def test_csrf_token_required_when_enabled(make_app):
    app = make_app(WTF_CSRF_ENABLED=True)
    c = app.test_client()
    resp = c.post("/login", data={"identifier": "a@b.co", "password": "x"})
    assert resp.status_code == 400
    assert b"could not be processed" in resp.data
    assert events(app, "CSRF_REJECTED")


def test_csrf_token_accepted_when_present(make_app):
    app = make_app(WTF_CSRF_ENABLED=True)
    c = app.test_client()
    token = csrf_token_from(c.get("/register").data.decode())
    data = dict(STUDENT, csrf_token=token)
    assert c.post("/register", data=data).status_code == 302


def test_logout_csrf_protected(make_app):
    app = make_app(WTF_CSRF_ENABLED=True)
    c = app.test_client()
    token = csrf_token_from(c.get("/register").data.decode())
    c.post("/register", data=dict(STUDENT, csrf_token=token))
    token = csrf_token_from(c.get("/login").data.decode())
    c.post("/login", data={"identifier": STUDENT["email"], "password": STUDENT["password"], "csrf_token": token})
    assert c.post("/logout").status_code == 400          # forged logout rejected
    assert c.get("/profile/").status_code == 200          # still logged in


# ---------------- Sessions ----------------

def _cookie(client, app):
    return client.get_cookie(app.config["SESSION_COOKIE_NAME"])


def test_session_cookie_flags(app, client, student, login):
    resp = login()
    header = resp.headers["Set-Cookie"]
    assert "HttpOnly" in header
    assert "SameSite=Strict" in header


def test_session_regenerated_on_login(app, client, student, login):
    client.get("/login")
    with client.session_transaction() as s:
        s["attacker_planted"] = "fixation"
    login()
    with client.session_transaction() as s:
        assert "attacker_planted" not in s
        assert s["user_id"] == 1


def test_idle_session_timeout(app, client, student, login):
    login()
    with client.session_transaction() as s:
        s["last_seen"] = (datetime.now(timezone.utc) - timedelta(minutes=16)).isoformat()
    resp = client.get("/profile/")
    assert resp.status_code == 302
    assert events(app, "SESSION_TIMEOUT")[0]["detail"] == "idle"
    resp = client.get("/login")
    assert b"session expired" in resp.data


def test_active_session_is_not_timed_out(client, student, login):
    login()
    with client.session_transaction() as s:
        s["last_seen"] = (datetime.now(timezone.utc) - timedelta(minutes=14)).isoformat()
    assert client.get("/profile/").status_code == 200


def test_absolute_session_timeout(app, client, student, login):
    login()
    with client.session_transaction() as s:
        s["login_at"] = (datetime.now(timezone.utc) - timedelta(hours=9)).isoformat()
    assert client.get("/profile/").status_code == 302
    assert events(app, "SESSION_TIMEOUT")[0]["detail"] == "absolute"


def test_tampered_session_cookie_rejected(app, client, student, login):
    login()
    client.set_cookie(app.config["SESSION_COOKIE_NAME"], "eyJ1c2VyX2lkIjoxfQ.forged.signature")
    assert client.get("/profile/").status_code == 302


def test_session_signed_with_other_key_rejected(make_app, tmp_path):
    a = make_app()
    a.test_client().post("/register", data=STUDENT)
    c = a.test_client()
    c.post("/login", data={"identifier": STUDENT["email"], "password": STUDENT["password"]})
    stolen = c.get_cookie(a.config["SESSION_COOKIE_NAME"]).value
    b = make_app(SECRET_KEY="a-completely-different-key")
    cb = b.test_client()
    cb.set_cookie(b.config["SESSION_COOKIE_NAME"], stolen)
    assert cb.get("/profile/").status_code == 302


# ---------------- Authorization (RBAC) ----------------

def test_student_cannot_access_admin_dashboard(app, client, student, login):
    login()
    assert client.get("/admin/security").status_code == 403
    assert events(app, "ACCESS_DENIED")


def test_admin_can_access_dashboard(client, admin_user):
    client.post("/login", data={"identifier": admin_user["email"], "password": admin_user["password"]})
    resp = client.get("/admin/security")
    assert resp.status_code == 200 and b"Security monitoring" in resp.data


def test_admin_filter_is_whitelisted(client, admin_user):
    client.post("/login", data={"identifier": admin_user["email"], "password": admin_user["password"]})
    assert client.get("/admin/security?type=' OR 1=1 --").status_code == 200


# ---------------- Security headers ----------------

@pytest.mark.parametrize("path", ["/", "/login", "/register", "/does-not-exist"])
def test_security_headers_present(client, path):
    h = client.get(path).headers
    assert "default-src 'self'" in h["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in h["Content-Security-Policy"]
    assert h["X-Frame-Options"] == "DENY"
    assert h["X-Content-Type-Options"] == "nosniff"
    assert h["Referrer-Policy"] == "no-referrer"
    assert "no-store" in h["Cache-Control"]
    assert "Werkzeug" not in h.get("Server", "") and "Python" not in h.get("Server", "")


def test_hsts_sent_over_https(client):
    h = client.get("/", base_url="https://localhost").headers
    assert "max-age=31536000" in h["Strict-Transport-Security"]


# ---------------- Error handling ----------------

def test_internal_error_is_generic_and_logged(make_app):
    app = make_app()

    @app.route("/boom")
    def boom():
        raise sqlite3.OperationalError("no such table: users at /srv/app/instance/portal.db")

    resp = app.test_client().get("/boom")
    assert resp.status_code == 500
    body = resp.data.decode()
    assert "Unable to process your request" in body
    assert "no such table" not in body and "Traceback" not in body and "portal.db" not in body
    log = (app.config["LOG_DIR"] / "error.log").read_text()
    assert "no such table" in log and "Traceback" in log


def test_404_is_generic(client):
    resp = client.get("/admin/../../etc/passwd")
    assert resp.status_code in (404, 302)


def test_oversized_request_rejected(client):
    resp = client.post("/login", data={"identifier": "a" * 20000, "password": "x"})
    assert resp.status_code == 413


def test_method_not_allowed(client):
    assert client.put("/login").status_code == 405


# ---------------- Rate limiting ----------------

def test_login_rate_limited(make_app):
    from app import limiter
    app = make_app(RATELIMIT_ENABLED=True)
    limiter.reset()
    c = app.test_client()
    codes = [c.post("/login", data={"identifier": "a@b.co", "password": "x"}).status_code for _ in range(12)]
    assert codes[:10] == [401] * 10
    assert codes[10] == 429
    assert events(app, "RATE_LIMITED")
    limiter.reset()


def test_unsafe_next_parameter_not_reflected(client):
    body = client.get('/login?next="><script>alert(1)</script>').data.decode()
    assert "alert(1)" not in body
    body = client.get("/login?next=https://evil.example").data.decode()
    assert "evil.example" not in body
    assert 'value="/profile/"' in client.get("/login?next=/profile/").data.decode()


def test_copied_cookie_cannot_be_replayed_after_logout(app, client, student, login):
    """Server-side revocation: a cookie stolen before logout is dead afterwards."""
    login()
    stolen = client.get_cookie(app.config["SESSION_COOKIE_NAME"]).value
    client.post("/logout")
    attacker = app.test_client()
    attacker.set_cookie(app.config["SESSION_COOKIE_NAME"], stolen)
    assert attacker.get("/profile/").status_code == 302


def test_copied_cookie_dead_after_timeout(app, client, student, login):
    login()
    with client.session_transaction() as s:
        s["last_seen"] = (datetime.now(timezone.utc) - timedelta(minutes=20)).isoformat()
    stolen = client.get_cookie(app.config["SESSION_COOKIE_NAME"]).value
    client.get("/profile/")  # triggers timeout -> server-side revoke
    attacker = app.test_client()
    attacker.set_cookie(app.config["SESSION_COOKIE_NAME"], stolen)
    with attacker.session_transaction() as s:
        s["last_seen"] = datetime.now(timezone.utc).isoformat()  # attacker refreshes the timestamp
    # (session_transaction re-signs with the real key, i.e. even a forger who knew
    #  the SECRET_KEY could not resurrect a revoked sid)
    assert attacker.get("/profile/").status_code == 302
