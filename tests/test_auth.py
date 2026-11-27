"""Functional tests: registration, login/logout, profile, lockout, sessions."""
import json
import sqlite3

from conftest import STUDENT, events


# ---------------- Registration ----------------

def test_register_success_and_password_is_hashed(app, register):
    resp = register()
    assert resp.status_code == 302 and resp.headers["Location"].endswith("/login")
    conn = sqlite3.connect(app.config["DATABASE"])
    stored = conn.execute("SELECT password_hash, role FROM users WHERE email=?", (STUDENT["email"],)).fetchone()
    assert stored[0].startswith("$argon2id$")
    assert STUDENT["password"] not in stored[0]
    assert stored[1] == "student"


def test_same_password_produces_different_hashes(app, register):
    register()
    register(email="second@college.edu", roll_number="21CSE00999")
    conn = sqlite3.connect(app.config["DATABASE"])
    h = [r[0] for r in conn.execute("SELECT password_hash FROM users")]
    assert len(h) == 2 and h[0] != h[1]  # unique random salts


def test_register_duplicate_rejected(register, app):
    register()
    resp = register(roll_number="21CSE00777")       # same email
    assert resp.status_code == 400
    assert b"already exists" in resp.data
    resp = register(email="new@college.edu")        # same roll (case-insensitive)
    assert resp.status_code == 400


def test_register_invalid_fields_show_errors(register):
    resp = register(full_name="R2D2", semester="9", branch="HACK", password="short", confirm_password="short")
    assert resp.status_code == 400
    body = resp.data.decode()
    assert "only letters and spaces" in body
    assert "between 1 and 8" in body
    assert "valid branch" in body
    assert "at least 15 characters" in body


def test_register_cannot_self_assign_admin_role(app, register):
    register(role="admin")
    conn = sqlite3.connect(app.config["DATABASE"])
    assert conn.execute("SELECT role FROM users").fetchone()[0] == "student"


def test_password_not_echoed_back_on_error(register):
    resp = register(full_name="Bad1")
    assert STUDENT["password"].encode() not in resp.data


# ---------------- Login / logout ----------------

def test_login_with_email_and_roll_number(client, student, login):
    resp = login()
    assert resp.status_code == 302 and "/profile" in resp.headers["Location"]
    client.post("/logout")
    resp = login(identifier="21cse00123")
    assert resp.status_code == 302


def test_profile_shows_own_data(client, student, login):
    login()
    body = client.get("/profile/").data.decode()
    assert "Asha Verma" in body and "21CSE00123" in body and "CSE" in body


def test_wrong_password_and_unknown_user_get_identical_message(client, student, login):
    r1 = login(password="Wrong!Passw0rd")
    r2 = login(identifier="nobody@college.edu")
    r3 = login(identifier="' OR '1'='1")
    assert r1.status_code == r2.status_code == r3.status_code == 401
    msg = b"Invalid login details"
    assert msg in r1.data and msg in r2.data and msg in r3.data


def test_failed_logins_are_logged_to_db_and_file(app, student, login):
    login(password="Wrong!Passw0rd")
    login(identifier="ghost@college.edu", password="x")
    failed = events(app, "LOGIN_FAILED")
    assert len(failed) == 2
    assert {e["detail"] for e in failed} == {"wrong password", "unknown account"}
    assert all(e["ip"] for e in failed)
    lines = (app.config["LOG_DIR"] / "security.log").read_text().splitlines()
    entries = [json.loads(line) for line in lines]
    assert sum(1 for e in entries if e.get("event_type") == "LOGIN_FAILED") == 2
    # Passwords are never written to logs
    raw = (app.config["LOG_DIR"] / "security.log").read_text()
    assert "Wrong!Passw0rd" not in raw and STUDENT["password"] not in raw


def test_logout_requires_post(client, student, login):
    login()
    assert client.get("/logout").status_code == 405
    resp = client.post("/logout")
    assert resp.status_code == 302
    assert client.get("/profile/").status_code == 302  # back to login


def test_profile_requires_login(client):
    resp = client.get("/profile/")
    assert resp.status_code == 302 and "/login" in resp.headers["Location"]


def test_account_lockout_after_5_failures(app, client, student, login):
    for _ in range(5):
        assert login(password="Wrong!Passw0rd").status_code == 401
    # Correct password is now refused too, with the same generic message
    resp = login()
    assert resp.status_code == 401
    assert b"Invalid login details" in resp.data
    assert len(events(app, "ACCOUNT_LOCKED")) == 1
    assert len(events(app, "LOGIN_BLOCKED_LOCKED")) == 1


def test_lockout_expires(app, client, student, login):
    for _ in range(5):
        login(password="Wrong!Passw0rd")
    conn = sqlite3.connect(app.config["DATABASE"])
    conn.execute("UPDATE users SET locked_until='2000-01-01T00:00:00+00:00'")
    conn.commit()
    assert login().status_code == 302


def test_successful_login_resets_failure_counter(app, student, login, client):
    for _ in range(4):
        login(password="Wrong!Passw0rd")
    login()
    client.post("/logout")
    conn = sqlite3.connect(app.config["DATABASE"])
    assert conn.execute("SELECT failed_attempts FROM users").fetchone()[0] == 0


def test_open_redirect_blocked(client, student, login):
    for evil in ["https://evil.example", "//evil.example", "/\\evil.example"]:
        resp = login(next=evil)
        assert resp.headers["Location"].endswith("/profile/"), evil
        client.post("/logout")
    resp = login(next="/profile/edit")
    assert resp.headers["Location"].endswith("/profile/edit")


# ---------------- Profile editing ----------------

def test_edit_profile_success(client, student, login):
    login()
    resp = client.post("/profile/edit", data={"full_name": "Asha Rani Verma", "branch": "IT",
                                              "semester": "6", "phone": ""})
    assert resp.status_code == 302
    body = client.get("/profile/").data.decode()
    assert "Asha Rani Verma" in body and "IT" in body


def test_edit_profile_mass_assignment_blocked(app, client, student, login):
    login()
    client.post("/profile/edit", data={"full_name": "Asha Verma", "branch": "CSE", "semester": "5",
                                       "phone": "", "role": "admin", "email": "evil@x.com",
                                       "roll_number": "HACKED0000"})
    conn = sqlite3.connect(app.config["DATABASE"])
    role, email, roll = conn.execute("SELECT role, email, roll_number FROM users").fetchone()
    assert (role, email, roll) == ("student", STUDENT["email"], "21CSE00123")
    assert events(app, "TAMPERING_DETECTED")


def test_edit_profile_validation(client, student, login):
    login()
    resp = client.post("/profile/edit", data={"full_name": "<b>x</b>", "branch": "CSE", "semester": "12"})
    assert resp.status_code == 400
    assert b"only letters" in resp.data and b"between 1 and 8" in resp.data


# ---------------- Password change ----------------

def test_change_password_flow(client, student, login):
    login()
    resp = client.post("/profile/password", data={"current_password": STUDENT["password"],
                                                  "new_password": "N3w!Secure#Pass",
                                                  "confirm_password": "N3w!Secure#Pass"})
    assert resp.status_code == 302
    assert client.get("/profile/").status_code == 302          # logged out
    assert login().status_code == 401                          # old password dead
    assert login(password="N3w!Secure#Pass").status_code == 302


def test_change_password_requires_current_password(client, student, login):
    login()
    resp = client.post("/profile/password", data={"current_password": "nope",
                                                  "new_password": "N3w!Secure#Pass",
                                                  "confirm_password": "N3w!Secure#Pass"})
    assert resp.status_code == 400 and b"incorrect" in resp.data


def test_password_change_revokes_other_sessions(app, student):
    a, b = app.test_client(), app.test_client()
    for c in (a, b):
        c.post("/login", data={"identifier": STUDENT["email"], "password": STUDENT["password"]})
        assert c.get("/profile/").status_code == 200
    a.post("/profile/password", data={"current_password": STUDENT["password"],
                                      "new_password": "N3w!Secure#Pass", "confirm_password": "N3w!Secure#Pass"})
    assert b.get("/profile/").status_code == 302  # device B kicked out
