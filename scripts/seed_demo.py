"""Prepare a clean demo database for the presentation.

    python scripts/seed_demo.py

* Moves any existing instance/portal.db aside (portal.db.bak-<timestamp>);
  nothing is deleted.
* Creates demo accounts (local demo values only; never use them anywhere real).
* Generates a realistic audit trail by sending REAL requests through the app
  (the same code paths an attacker would hit). Attacker traffic uses IPs from
  the documentation ranges 203.0.113.0/24 and 198.51.100.0/24 (RFC 5737), so
  it is clearly simulated.

Stop the running server before seeding, then start it again.
"""
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app, db  # noqa: E402
from app.security import hash_password  # noqa: E402

DEMO_ACCOUNTS = [
    # (name, email, roll, branch, sem, gender, phone, password, role)
    ("Portal Admin", "admin@college.edu", "ADMIN00001", "CSE", 1, "Prefer not to say", None,
     "bright copper lantern harbor", "admin"),
    ("Asha Verma", "asha.verma@college.edu", "21CSE00123", "CSE", 5, "Female", "9876543210",
     "purple mango river desk", "student"),
    ("Rahul Mehta", "rahul.mehta@college.edu", "21ECE00456", "ECE", 5, "Male", None,
     "silent orbit cactus parade", "student"),
    ("Neha Iyer", "neha.iyer@college.edu", "22AIML0789", "AIML", 3, "Female", "9123456780",
     "velvet thunder maple quiz", "student"),
]


def main():
    inst = ROOT / "instance"
    inst.mkdir(exist_ok=True)
    dbfile = inst / "portal.db"
    if dbfile.exists():
        backup = inst / f"portal.db.bak-{datetime.now():%Y%m%d-%H%M%S}"
        shutil.move(str(dbfile), str(backup))
        print(f"Existing database moved to {backup.name}")

    app = create_app(overrides={"RATELIMIT_ENABLED": False, "WTF_CSRF_ENABLED": True, "HIBP_ENABLED": False})
    with app.app_context():
        db.init_db()
        for name, email, roll, br, sem, gen, phone, pw, role in DEMO_ACCOUNTS:
            db.create_user({"full_name": name, "email": email, "roll_number": roll, "branch": br,
                            "semester": sem, "gender": gen, "phone": phone}, hash_password(pw), role=role)
    print(f"Created {len(DEMO_ACCOUNTS)} demo accounts")

    import re

    def client(ip):
        c = app.test_client()
        c.environ_base["REMOTE_ADDR"] = ip
        c.environ_base["HTTP_USER_AGENT"] = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) Chrome/131.0 Safari/537.36" \
            if ip.startswith("10.") else "python-requests/2.32 (attack-tool)"
        return c

    def token(c, path="/login"):
        m = re.search(r'name="csrf_token" value="([^"]+)"', c.get(path).get_data(as_text=True))
        return m.group(1)

    def login(c, ident, pw):
        return c.post("/login", data={"identifier": ident, "password": pw, "csrf_token": token(c)})

    # Normal student activity
    for (name, email, *_rest, pw, role), ip in zip(DEMO_ACCOUNTS[1:], ["10.0.4.21", "10.0.4.37", "10.0.6.12"]):
        c = client(ip)
        login(c, email, pw)
    c = client("10.0.4.21")
    login(c, "asha.verma@college.edu", "purple mango river desk")
    c.post("/profile/edit", data={"full_name": "Asha Verma", "branch": "CSE", "semester": "6",
                                  "phone": "9876543210", "csrf_token": token(c, "/profile/edit")})

    # Attacker 1: SQL injection attempts on the login form
    atk = client("203.0.113.66")
    for p in ["' OR '1'='1", "admin'--", "' UNION SELECT NULL--", "'; DROP TABLE users; --", "\" OR \"\"=\""]:
        login(atk, p, p)

    # Attacker 2: brute force against Rahul -> lockout
    bf = client("198.51.100.23")
    for guess in ["123456", "password", "rahul123", "qwerty", "iloveyou", "rahul@2024"]:
        login(bf, "rahul.mehta@college.edu", guess)

    # Attacker 3: password spraying + forged requests (no CSRF token)
    sp = client("203.0.113.140")
    for email in ["asha.verma@college.edu", "neha.iyer@college.edu", "admin@college.edu"]:
        login(sp, email, "Welcome@123")
    for _ in range(4):
        sp.post("/login", data={"identifier": "admin@college.edu", "password": "x"})  # CSRF rejected

    # Insider: student tampering with the profile form (mass assignment) + admin page probing
    ins = client("10.0.6.12")
    login(ins, "neha.iyer@college.edu", "velvet thunder maple quiz")
    ins.post("/profile/edit", data={"full_name": "Neha Iyer", "branch": "AIML", "semester": "3", "phone": "",
                                    "role": "admin", "csrf_token": token(ins, "/profile/edit")})
    ins.get("/admin/security")

    # Admin signs in from the office
    adm = client("10.0.1.5")
    login(adm, "admin@college.edu", "bright copper lantern harbor")

    with app.app_context():
        counts = {r["event_type"]: r["n"] for r in db.event_counts()}
    print("Audit trail generated:", counts)
    lines = ["Demo accounts (local demo only - created by scripts/seed_demo.py)"]
    lines += [f"{role:8} {email:28} {pw}" for name, email, *_r, pw, role in DEMO_ACCOUNTS]
    cred = inst / "demo-credentials.txt"
    cred.write_text("\n".join(lines) + "\n")
    cred.chmod(0o600)
    print("\nDemo accounts (local demo only, also saved to instance/demo-credentials.txt):")
    for name, email, *_rest, pw, role in DEMO_ACCOUNTS:
        print(f"  {role:8} {email:28} {pw}")
    print("\nNote: Rahul's account is locked for 15 minutes (brute-force demo); unlock it from the dashboard.")


if __name__ == "__main__":
    main()
