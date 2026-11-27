"""Black-box attack simulation against a RUNNING portal.

This automates what the capstone brief asks you to do manually with Burp Suite
(intercept & tamper with login/profile requests) so the results are repeatable.

    python scripts/attack_simulation.py --base http://127.0.0.1:5050 \
        --report security-reports/attack-simulation-report.md

Only run this against your own local instance.
"""
import argparse
import re
import time
from datetime import datetime

import requests

import secrets

# Fresh random passphrase each run (NIST 800-63B-4: 15+ chars, not breached)
PASSWORD = f"attack sim {secrets.token_hex(6)} passphrase"


class Portal:
    def __init__(self, base):
        self.base = base.rstrip("/")
        self.s = requests.Session()

    def url(self, path):
        return self.base + path

    def csrf(self, path="/login"):
        html = self.s.get(self.url(path)).text
        m = re.search(r'name="csrf_token" value="([^"]+)"', html)
        return m.group(1) if m else ""

    def post(self, path, data, with_csrf=True, csrf_page=None, wait_on_429=True, **kw):
        while True:
            payload = dict(data)
            if with_csrf:
                payload["csrf_token"] = self.csrf(csrf_page or path)
            r = self.s.post(self.url(path), data=payload, allow_redirects=False, **kw)
            if r.status_code == 429 and wait_on_429:
                wait = int(r.headers.get("Retry-After", "60")) + 1
                print(f"      (rate limited - waiting {wait}s, as a real attacker would have to)")
                time.sleep(wait)
                continue
            return r

    def login(self, ident, pw, **kw):
        return self.post("/login", {"identifier": ident, "password": pw}, **kw)

    def logged_in(self):
        return self.s.get(self.url("/profile/"), allow_redirects=False).status_code == 200


results = []


def check(category, name, passed, evidence):
    results.append((category, name, passed, evidence))
    print(f"  [{'PASS' if passed else 'FAIL'}] {name} :: {evidence}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:5050")
    ap.add_argument("--report", default="security-reports/attack-simulation-report.md")
    args = ap.parse_args()

    stamp = datetime.now().strftime("%H%M%S")
    victim = {"full_name": "Victim Student", "email": f"victim{stamp}@college.edu",
              "roll_number": f"VIC{stamp}000"[:12], "branch": "CSE", "semester": "3",
              "gender": "Male", "phone": "", "password": PASSWORD, "confirm_password": PASSWORD}
    other = dict(victim, full_name="Other Student", email=f"other{stamp}@college.edu",
                 roll_number=f"OTH{stamp}000"[:12])

    print("\n# Setup")
    p = Portal(args.base)
    for acct in (victim, other):
        r = p.post("/register", acct)
        check("Setup", f"register {acct['email']}", r.status_code == 302, f"HTTP {r.status_code}")

    # -------------------------------------------------------------- SQLi
    print("\n# A03 Injection - SQL injection on login")
    for payload in ["' OR '1'='1", "' OR '1'='1' --", "admin'--", f"{victim['email']}'--",
                    "' UNION SELECT NULL--", "'; DROP TABLE users; --"]:
        a = Portal(args.base)
        r = a.login(payload, payload)
        check("SQL injection", f"login identifier={payload!r}", r.status_code == 401 and not a.logged_in(),
              f"HTTP {r.status_code}, authenticated={a.logged_in()}")
    a = Portal(args.base)
    r = a.login(victim["email"], "' OR '1'='1")
    check("SQL injection", "password=' OR '1'='1 for real account", r.status_code == 401, f"HTTP {r.status_code}")
    a = Portal(args.base)
    check("SQL injection", "users table still intact after DROP attempt",
          a.login(victim["email"], PASSWORD).status_code == 302, "victim can still log in")
    r = Portal(args.base).post("/register", dict(victim, email="x@y.co", roll_number="' OR 1=1 --"))
    check("SQL injection", "SQL payload in registration roll number rejected", r.status_code == 400, f"HTTP {r.status_code}")

    # -------------------------------------------------------------- Auth
    print("\n# A07 Identification & Authentication failures")
    a, b = Portal(args.base), Portal(args.base)
    r1 = a.login(victim["email"], "Wrong!Pass1")
    r2 = b.login("nobody-here@college.edu", "Wrong!Pass1")
    same = (r1.status_code == r2.status_code and "Invalid login details" in r1.text and "Invalid login details" in r2.text)
    check("Authentication", "no user enumeration (same msg for bad pw vs unknown user)", same,
          f"{r1.status_code}/{r2.status_code}")

    t = Portal(args.base)
    for _ in range(5):
        t.login(other["email"], "Wrong!Pass1")
    r = t.login(other["email"], PASSWORD)
    check("Authentication", "account locked after 5 failed attempts (correct pw refused)",
          r.status_code == 401 and not t.logged_in(), f"HTTP {r.status_code}")

    rl = Portal(args.base)
    codes = [rl.login(f"spray{i}@college.edu", "x", wait_on_429=False).status_code for i in range(12)]
    check("Authentication", "login rate limiting (10/min/IP)", 429 in codes, f"codes={codes}")
    if 429 in codes:
        print("      waiting 61s for the rate-limit window to reset ...")
        time.sleep(61)

    # -------------------------------------------------------------- Session
    print("\n# Session management")
    v = Portal(args.base)
    v.s.get(v.url("/login"))
    pre = v.s.cookies.get("ssp_session")
    r = v.login(victim["email"], PASSWORD)
    post = r.cookies.get("ssp_session")
    check("Session", "session cookie rotated at login (anti-fixation)", pre != post and post is not None, "cookie changed")
    sc = r.headers.get("Set-Cookie", "")
    check("Session", "cookie HttpOnly", "HttpOnly" in sc, sc[:90] + "...")
    check("Session", "cookie SameSite=Strict", "SameSite=Strict" in sc, "")
    r = v.s.get(v.url("/logout"), allow_redirects=False)
    check("Session", "logout via GET refused (needs POST+CSRF)", r.status_code == 405, f"HTTP {r.status_code}")
    stolen = v.s.cookies.get("ssp_session")
    v.post("/logout", {}, csrf_page="/profile/")
    check("Session", "after logout, browser session no longer authenticated", not v.logged_in(), "")
    replay = Portal(args.base)
    replay.s.cookies.set("ssp_session", stolen)
    check("Session", "cookie copied before logout cannot be replayed (server-side revocation)",
          not replay.logged_in(), f"replayed cookie authenticated={replay.logged_in()}")
    r = v.s.get(v.url("/profile/"), allow_redirects=False)
    check("Session", "Cache-Control: no-store on authenticated pages", "no-store" in r.headers.get("Cache-Control", ""), r.headers.get("Cache-Control"))

    # -------------------------------------------------------------- CSRF
    print("\n# CSRF (A01)")
    c = Portal(args.base)
    c.login(victim["email"], PASSWORD)
    r = c.post("/profile/edit", {"full_name": "Hacked", "branch": "ME", "semester": "1"}, with_csrf=False)
    check("CSRF", "profile update without CSRF token rejected", r.status_code == 400, f"HTTP {r.status_code}")
    r = c.post("/profile/edit", {"full_name": "Hacked", "branch": "ME", "semester": "1", "csrf_token": "forged"},
               with_csrf=False)
    check("CSRF", "profile update with forged token rejected", r.status_code == 400, f"HTTP {r.status_code}")

    # -------------------------------------------------------------- Access control
    print("\n# Broken access control (A01) - Burp-style request tampering")
    r = c.post("/profile/edit", {"full_name": "Victim Student", "branch": "CSE", "semester": "3", "phone": "",
                                 "role": "admin", "email": "attacker@evil.com", "roll_number": "HACKED0000"},
               csrf_page="/profile/edit")
    prof = c.s.get(c.url("/profile/")).text
    check("Access control", "mass assignment (role=admin, email change) ignored",
          "attacker@evil.com" not in prof and ">student<" in prof, "role still student, email unchanged")
    r = c.s.get(c.url("/admin/security"), allow_redirects=False)
    check("Access control", "student forbidden from /admin/security", r.status_code == 403, f"HTTP {r.status_code}")
    for path in ["/profile/?id=1", "/profile/?user_id=1", "/profile/1"]:
        r = c.s.get(c.url(path), allow_redirects=False)
        own = other["email"] not in r.text
        check("Access control", f"IDOR attempt {path}", own, f"HTTP {r.status_code}, other user's data leaked={not own}")
    r = c.post("/login", {"identifier": victim["email"], "password": PASSWORD, "next": "https://evil.example"})
    check("Access control", "open redirect via ?next= blocked",
          "evil.example" not in r.headers.get("Location", ""), r.headers.get("Location", ""))

    # -------------------------------------------------------------- Input validation
    print("\n# Input validation (whitelist)")
    cases = [("semester", "9"), ("semester", "1 OR 1=1"), ("branch", "HACKING"), ("full_name", "<script>alert(1)</script>"),
             ("phone", "12345"), ("full_name", "A" * 100)]
    for field, value in cases:
        data = {"full_name": "Victim Student", "branch": "CSE", "semester": "3", "phone": ""}
        data[field] = value
        r = c.post("/profile/edit", data, csrf_page="/profile/edit")
        check("Validation", f"{field}={value[:30]!r} rejected", r.status_code == 400, f"HTTP {r.status_code}")
    r = Portal(args.base).post("/register", dict(victim, email="weak@college.edu", roll_number="WEAKPW0001",
                                                 password="password", confirm_password="password"))
    check("Validation", "weak password 'password' rejected at registration", r.status_code == 400, f"HTTP {r.status_code}")

    # -------------------------------------------------------------- XSS / headers / errors
    print("\n# XSS, headers and error handling")
    r = Portal(args.base).login("\"><script>alert(1)</script>", "x")
    check("XSS", "reflected payload in login not echoed raw", "<script>alert(1)</script>" not in r.text, "")
    h = requests.get(args.base + "/").headers
    for name in ["Content-Security-Policy", "X-Frame-Options", "X-Content-Type-Options", "Referrer-Policy",
                 "Permissions-Policy"]:
        check("Headers", name, name in h, h.get(name, "missing")[:70])
    check("Headers", "Server header does not disclose stack",
          "Werkzeug" not in h.get("Server", "") and "Python" not in h.get("Server", ""), h.get("Server", ""))
    r = requests.get(args.base + "/this-page-does-not-exist")
    check("Errors", "404 page is generic (no stack trace)", "Traceback" not in r.text and r.status_code == 404, "")
    r = requests.post(args.base + "/login", data={"identifier": "a" * 40000, "password": "x"})
    check("Errors", "oversized body rejected (413)", r.status_code == 413, f"HTTP {r.status_code}")

    # -------------------------------------------------------------- Report
    total = len(results)
    passed = sum(1 for r in results if r[2])
    lines = [
        "# Attack Simulation Report", "",
        f"Target: `{args.base}`  ", f"Run at: {datetime.now().isoformat(timespec='seconds')}  ",
        f"**Result: {passed}/{total} checks passed**", "",
        "| # | Category | Test | Result | Evidence |", "|---|---|---|---|---|",
    ]
    for i, (cat, name, ok, ev) in enumerate(results, 1):
        ev = str(ev).replace("|", "\\|")
        name = name.replace("|", "\\|")
        lines.append(f"| {i} | {cat} | {name} | {'✅ PASS' if ok else '❌ FAIL'} | {ev} |")
    with open(args.report, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\n{passed}/{total} checks passed. Report written to {args.report}")
    raise SystemExit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
