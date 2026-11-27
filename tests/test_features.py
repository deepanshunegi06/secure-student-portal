"""Tests for the Security Lab, monitoring dashboard, report page and profile
session management."""
import sqlite3

import pytest

from conftest import STUDENT, events


def _admin_login(client, admin_user):
    return client.post("/login", data={"identifier": admin_user["email"], "password": admin_user["password"]})


# ---------------- Security Lab: SQL injection sandbox ----------------

def test_lab_page_renders(client):
    r = client.get("/lab/")
    assert r.status_code == 200 and b"Security Lab" in r.data


@pytest.mark.parametrize("user,pw,expected", [
    ("' OR '1'='1", "' OR '1'='1", "bypassed"),
    ("admin'--", "anything", "bypassed"),
    ("asha", "sunflower22", "login"),
    ("nobody", "x", "failed"),
])
def test_lab_sqli_vulnerable_vs_secure(client, user, pw, expected):
    d = client.post("/lab/api/sqli", json={"username": user, "password": pw}).get_json()
    assert d["vulnerable"]["verdict"] == expected
    # the parameterised version only ever logs in with real credentials
    assert d["secure"]["verdict"] == ("login" if expected == "login" else "failed")


def test_lab_sqli_union_leaks_only_in_vulnerable_version(client):
    payload = "' UNION SELECT id, username || ' : ' || password, role FROM users --"
    d = client.post("/lab/api/sqli", json={"username": payload, "password": "x"}).get_json()
    leaked = [r[1] for r in d["vulnerable"]["rows"]]
    assert any("sunflower22" in x for x in leaked)
    assert d["secure"]["rows"] == []


def test_lab_sandbox_is_read_only_and_isolated(app, client):
    """Even a write that slips through the vulnerable query is denied by the
    SQLite authorizer, and the real portal DB is never touched."""
    from app.lab import _sandbox
    conn = _sandbox()
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("DELETE FROM users")
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("ATTACH DATABASE 'x.db' AS x")
    d = client.post("/lab/api/sqli", json={"username": "'; DROP TABLE users; --", "password": "x"}).get_json()
    assert d["vulnerable"]["verdict"] == "error"
    real = sqlite3.connect(app.config["DATABASE"])
    assert real.execute("SELECT name FROM sqlite_master WHERE name='users'").fetchone()


def test_lab_sandbox_stops_runaway_queries():
    from app.lab import _sandbox
    conn = _sandbox()
    # recursive CTEs are denied outright by the authorizer
    with pytest.raises(sqlite3.DatabaseError):
        conn.execute("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) SELECT count(*) FROM c").fetchall()
    # a huge cross join (3^14 rows) is interrupted by the instruction budget
    joins = ", ".join(f"users u{i}" for i in range(14))
    with pytest.raises(sqlite3.OperationalError, match="interrupted"):
        conn.execute(f"SELECT count(*) FROM {joins}").fetchall()


def test_lab_input_is_length_capped(client):
    d = client.post("/lab/api/sqli", json={"username": "a" * 5000, "password": ""}).get_json()
    assert len(d["secure"]["params"][0]) == 200


# ---------------- Security Lab: other experiments ----------------

def test_lab_hash_shows_salted_argon2(client):
    d = client.post("/lab/api/hash", json={"password": "sunflower22"}).get_json()
    assert d["argon1"].startswith("$argon2id$") and d["argon1"] != d["argon2"]
    assert d["md5"] == "f315f636260a77aa654d4b4f7975bb7c"
    assert d["slowdown"] > 100


def test_lab_hash_requires_input(client):
    assert client.post("/lab/api/hash", json={}).status_code == 400


def test_lab_bruteforce_locks_after_five(client):
    from app.lab import DEMO_LOGIN_PHRASE
    d = client.post("/lab/api/bruteforce", json={"guesses": ["a", "b", "c", "d", "e", DEMO_LOGIN_PHRASE]}).get_json()
    outcomes = [a["outcome"] for a in d["timeline"]]
    assert outcomes == ["failed"] * 4 + ["locked", "blocked"]
    assert d["locked"] is True


def test_lab_bruteforce_correct_password_before_lockout(client):
    from app.lab import DEMO_LOGIN_PHRASE
    d = client.post("/lab/api/bruteforce", json={"guesses": ["a", DEMO_LOGIN_PHRASE]}).get_json()
    assert [a["outcome"] for a in d["timeline"]] == ["failed", "success"]


@pytest.mark.parametrize("field,value,ok", [
    ("semester", "9", False), ("semester", "4", True), ("branch", "ADMIN", False), ("branch", "CSE", True),
    ("gender", "Robot", False), ("full_name", "Robert'); DROP TABLE users;--", False),
    ("email", "a@b.co", True), ("roll_number", "21CSE00123", True), ("phone", "12", False),
])
def test_lab_validate_uses_real_validators(client, field, value, ok):
    d = client.post("/lab/api/validate", json={"field": field, "value": value}).get_json()
    assert d["ok"] is ok


def test_lab_validate_unknown_field(client):
    assert client.post("/lab/api/validate", json={"field": "role", "value": "x"}).status_code == 400


def test_lab_xss_is_escaped(client):
    d = client.post("/lab/api/xss", json={"payload": "<script>alert(document.cookie)</script>"}).get_json()
    assert d["escaped"].startswith("&lt;script&gt;")
    assert "Script tag" in d["findings"] and d["name_rule_ok"] is False


def test_lab_password_strength(client):
    d = client.post("/lab/api/password-strength", json={"password": "purple tiger lamp river"}).get_json()
    assert d["rules"]["len"] and d["rules"]["common"] and d["score"] >= 3
    d = client.post("/lab/api/password-strength", json={"password": "short"}).get_json()
    assert not d["rules"]["len"] and d["score"] == 1
    d = client.post("/lab/api/password-strength",
                    json={"password": "ashaverma rocks the house", "email": "ashaverma@x.co"}).get_json()
    assert d["rules"]["personal"] is False


def test_lab_csrf_probe_requires_token(make_app):
    app = make_app(WTF_CSRF_ENABLED=True)
    c = app.test_client()
    assert c.post("/lab/api/csrf-probe", json={}).status_code == 400
    import re
    token = re.search(r'data-csrf="([^"]+)"', c.get("/lab/").get_data(as_text=True)).group(1)
    assert c.post("/lab/api/csrf-probe", json={}, headers={"X-CSRFToken": token}).status_code == 200


def test_lab_apis_are_rate_limited(make_app):
    from app import limiter
    app = make_app(RATELIMIT_ENABLED=True)
    limiter.reset()
    c = app.test_client()
    codes = [c.post("/lab/api/bruteforce", json={"guesses": ["x"]}).status_code for _ in range(12)]
    assert 429 in codes
    limiter.reset()


# ---------------- Monitoring dashboard ----------------

def test_dashboard_kpis_and_charts(client, admin_user, student):
    client.post("/login", data={"identifier": STUDENT["email"], "password": "wrong-password-here"})
    _admin_login(client, admin_user)
    body = client.get("/admin/security").get_data(as_text=True)
    assert "Security monitoring" in body
    assert '<svg class="chart"' in body and "Events per hour" in body
    assert "LOGIN_FAILED" in body


def test_admin_can_unlock_account(app, client, admin_user, student):
    for _ in range(5):
        client.post("/login", data={"identifier": STUDENT["email"], "password": "wrong-password-here"})
    _admin_login(client, admin_user)
    assert "Asha Verma" in client.get("/admin/security").get_data(as_text=True)
    uid = sqlite3.connect(app.config["DATABASE"]).execute(
        "SELECT id FROM users WHERE email=?", (STUDENT["email"],)).fetchone()[0]
    client.post(f"/admin/users/{uid}/unlock")
    assert events(app, "ADMIN_ACCOUNT_UNLOCKED")
    client.post("/logout")
    assert client.post("/login", data={"identifier": STUDENT["email"],
                                       "password": STUDENT["password"]}).status_code == 302


def test_admin_can_revoke_a_session(app, admin_user, student):
    victim = app.test_client()
    victim.post("/login", data={"identifier": STUDENT["email"], "password": STUDENT["password"]})
    assert victim.get("/profile/").status_code == 200
    adm = app.test_client()
    _admin_login(adm, admin_user)
    from app import db
    with app.app_context():
        sid = [s["sid"] for s in db.all_active_sessions() if s["email"] == STUDENT["email"]][0]
    adm.post(f"/admin/sessions/{sid}/revoke")
    assert victim.get("/profile/").status_code == 302
    assert events(app, "ADMIN_SESSION_REVOKED")


def test_revoke_unknown_session(client, admin_user):
    _admin_login(client, admin_user)
    r = client.post("/admin/sessions/does-not-exist/revoke", follow_redirects=True)
    assert b"not found" in r.data


def test_student_cannot_use_admin_actions(app, client, student):
    client.post("/login", data={"identifier": STUDENT["email"], "password": STUDENT["password"]})
    assert client.post("/admin/users/1/unlock").status_code == 403
    assert client.get("/admin/security/export.csv").status_code == 403


def test_csv_export_neutralises_formula_injection(client, admin_user):
    client.post("/login", data={"identifier": "=HYPERLINK(\"http://evil\",\"x\")", "password": "x"})
    _admin_login(client, admin_user)
    r = client.get("/admin/security/export.csv")
    assert r.status_code == 200 and r.mimetype == "text/csv"
    text = r.get_data(as_text=True)
    assert "'=HYPERLINK" in text
    assert ",=HYPERLINK" not in text


def test_csv_safe_helper():
    from app.admin import _csv_safe
    assert _csv_safe("=1+1") == "'=1+1"
    assert _csv_safe("+cmd") == "'+cmd"
    assert _csv_safe("@SUM(A1)") == "'@SUM(A1)"
    assert _csv_safe("normal") == "normal"
    assert _csv_safe(None) == ""


def test_charts_render_and_escape():
    from app.charts import event_type_bars, hourly_activity_chart
    svg = str(event_type_bars([{"event_type": "<script>", "n": 3}]))
    assert "&lt;script&gt;" in svg and "<script>" not in svg
    assert "No events" in str(event_type_bars([]))
    assert "<svg" in str(hourly_activity_chart([]))


# ---------------- Report page ----------------

def test_report_page_renders(client):
    r = client.get("/report")
    assert r.status_code == 200 and b"Security test report" in r.data


@pytest.mark.parametrize("name", ["../instance/secret_key", "..%2Finstance%2Fsecret_key", "summary.json",
                                  "secret_key", "app.py"])
def test_report_downloads_are_allow_listed(client, name):
    assert client.get(f"/report/files/{name}").status_code == 404


# ---------------- Profile sessions & activity ----------------

def test_profile_shows_activity_and_sessions(app, student):
    a, b = app.test_client(), app.test_client()
    a.post("/login", data={"identifier": STUDENT["email"], "password": "wrong-password-here"})
    for c in (a, b):
        c.post("/login", data={"identifier": STUDENT["email"], "password": STUDENT["password"]})
    body = a.get("/profile/").get_data(as_text=True)
    assert "Where you" in body and "This device" in body
    assert "Login Failed" in body


def test_sign_out_other_devices(app, student):
    a, b = app.test_client(), app.test_client()
    for c in (a, b):
        c.post("/login", data={"identifier": STUDENT["email"], "password": STUDENT["password"]})
    a.post("/profile/sessions/revoke-others")
    assert a.get("/profile/").status_code == 200
    assert b.get("/profile/").status_code == 302
    assert events(app, "SESSIONS_REVOKED")


def test_session_ping(client, student):
    assert client.post("/session/ping").status_code == 302  # not logged in
    client.post("/login", data={"identifier": STUDENT["email"], "password": STUDENT["password"]})
    r = client.post("/session/ping")
    assert r.status_code == 200 and r.get_json()["idle_seconds"] == 900


def test_breached_password_rejected_at_registration(make_app, monkeypatch):
    import app.validators as v
    monkeypatch.setattr(v, "check_breached_password", lambda pw, timeout=2.5: 1234)
    app = make_app(HIBP_ENABLED=True)
    r = app.test_client().post("/register", data=STUDENT)
    assert r.status_code == 400 and b"1,234 known data breaches" in r.data
