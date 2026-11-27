# Secure Student Registration & Login Portal

> **Presenting this project?** Start with [`docs/PRESENTATION_GUIDE.md`](docs/PRESENTATION_GUIDE.md).
> Deliverables: [`docs/Secure_Student_Portal_Project_Report.docx`](docs/Secure_Student_Portal_Project_Report.docx) ·
> [`docs/Secure_Student_Portal_Presentation.pptx`](docs/Secure_Student_Portal_Presentation.pptx) ·
> logins in `docs/CREDENTIALS.md` (not committed).

Capstone project: a Flask + SQLite web application where students register, log in,
view their profile and update limited profile information, built and tested against
the OWASP Top 10.

## Quick start

```bash
cd secure-student-portal
.venv312/bin/python scripts/seed_demo.py   # fresh demo database + demo accounts
.venv312/bin/python run.py                 # http://127.0.0.1:5050
```

Pages: **Overview** `/` · **Security Lab** `/lab/` (7 live attack demos) · **Test Report** `/report` ·
**My Profile** `/profile/` · **Monitoring** `/admin/security` (admin only).

Fresh machine setup (Python 3.10+):

```bash
python3 -m venv .venv312
.venv312/bin/pip install -r requirements.txt pytest pytest-cov bandit semgrep pip-audit requests
.venv312/bin/python run.py
```

Create an administrator (CLI only, never via the web):

```bash
.venv312/bin/flask --app run create-admin
```

## Features

| Brief requirement | How it is implemented | Where |
|---|---|---|
| User registration | Validated form, duplicate email/roll check | `app/auth.py` |
| Login / logout | Login by email **or** roll number; logout is POST + CSRF | `app/auth.py` |
| Password hashing | **Argon2id** (memory-hard, random salt), auto-rehash on login | `app/security.py` |
| Session management | Signed HttpOnly/SameSite=Strict cookie + **server-side session registry** | `app/security.py` |
| Profile page | Shows only the logged-in user's data (no IDs in URLs, so no IDOR) | `app/profile.py` |
| Input validation | Allow-list regex / choice validation for every field, server-side | `app/validators.py` |
| Whitelist: branch, semester, gender | Fixed tuples; anything else is rejected | `app/validators.py` |
| SQL injection protection | 100% parameterised queries, all static SQL | `app/db.py` |
| Failed-login logging | DB table + JSON log file `logs/security.log` | `app/security.py` |
| Error handling | Generic pages to users, stack traces only in `logs/error.log` | `app/__init__.py` |
| Automatic session timeout | 15-minute idle timeout + 8-hour absolute limit | `app/security.py` |

Validation rules, as specified in the brief:

| Field | Rule |
|---|---|
| Name | Letters and single spaces only, ≤ 60 chars |
| Email | RFC-valid format (email-validator), ≤ 254 chars |
| Roll number | 10–12 alphanumeric characters |
| Semester | Exactly `1`–`8` (rejects `01`, `3.0`, `+3`, `9`) |
| Branch / Gender | Allow-list: CSE, IT, ECE, EEE, ME, CE, AIML, DS / Male, Female, Other, Prefer not to say |
| Phone (optional) | 10-digit Indian mobile starting 6–9 |
| Password | NIST SP 800-63B-4 (2025): 15–128 chars (satisfies the brief's "minimum 8"), no composition rules, not in a 38k common-password blocklist, not containing name/email, not found in HaveIBeenPwned breaches (k-anonymity) |

### Extras beyond the brief

- **Account lockout**: 5 failed logins lock the account for 15 minutes.
- **Rate limiting**: 10 login POSTs and 5 registrations per minute per IP (HTTP 429).
- **No user enumeration**: one identical message for every login failure, and timing is equalised with a dummy hash.
- **CSRF tokens** on every form (Flask-WTF).
- **Session fixation defence**: the session is regenerated at login.
- **Server-side revocation**: logout, timeout and password change kill the session on the server, so a stolen cookie can't be replayed.
- **Password change logs out every device.**
- **Mass-assignment protection**: extra fields such as `role=admin` are ignored and logged as `TAMPERING_DETECTED`.
- **Role-based access control**: an admin-only **Security Monitoring Dashboard** shows all security events.
- **Security headers**: strict CSP (no inline JS/CSS), X-Frame-Options DENY, nosniff, Referrer-Policy, Permissions-Policy, COOP/CORP/COEP, HSTS over HTTPS, `Cache-Control: no-store`.
- **Open-redirect protection** on `?next=`.
- **Request size limit** (HTTP 413).
- **Production WSGI server** (Waitress) that doesn't disclose its version.
- **Secret key** is never hard-coded: it comes from an environment variable or a 0600 file.
- **Security Lab**: sandboxed side-by-side demos (SQLi, hashing, brute force, validation, XSS, CSRF, headers).
- **Monitoring dashboard**: KPIs, SVG charts, top attacking IPs, unlock accounts, revoke sessions, CSV export (formula-injection safe).
- **Profile security**: signed-in devices, "sign out other devices", recent account activity, session countdown with warning.

## Security testing

| Tool (brief) | What we ran | Result | Report |
|---|---|---|---|
| **SonarQube** | SonarQube Community Build 26.11 + scanner, with coverage | Quality Gate **PASSED**: 0 bugs, 0 vulnerabilities, 0 hotspots, A/A/A, 93% coverage | `security-reports/sonarqube-report.md` |
| **OWASP ZAP** | ZAP 2.17 authenticated spider + passive + **active** scan (Automation Framework) | **0 High, 0 Low**; 1 Medium = "HTTP only" (local dev, no TLS) | `security-reports/zap-report.html` |
| **Burp Suite** | Manual guide, plus the same tests automated in Python | 45/45 attacks blocked | `docs/burp-suite-guide.md`, `security-reports/attack-simulation-report.md` |
| Manual SQLi `' OR '1'='1` | Automated in tests + live script + side-by-side demo | Blocked everywhere | `demos/sqli_comparison.py` |
| Extra: Bandit | Python SAST | 0 High / 0 Medium (3 Low false positives: error strings containing "password") | `security-reports/bandit-report.txt` |
| Extra: Semgrep | 257 rules (OWASP Top 10, Flask, secrets) | 0 findings | `security-reports/semgrep-report.txt` |
| Extra: pip-audit | Dependency CVE scan | 0 known vulnerabilities | `security-reports/pip-audit-report.txt` |
| Extra: pytest | 206 unit/functional/security tests | All pass, 94% coverage | `security-reports/pytest-report.txt` |

Re-run everything (uses a separate scan instance on :5051, so demo data stays clean):

```bash
scripts/full_verification.sh            # tests, Bandit, Semgrep, pip-audit, attack sim, ZAP, SonarQube
scripts/run_security_checks.sh          # quick: tests + Bandit + Semgrep + pip-audit
.venv312/bin/python demos/sqli_comparison.py
```

## Project layout

```
app/
  __init__.py      app factory, CSRF, rate limiter, error handlers
  config.py        every security setting in one place
  db.py            schema + all (parameterised) queries
  validators.py    allow-list validation rules
  security.py      Argon2id, sessions, timeouts, headers, audit log
  auth.py          register / login / logout
  profile.py       view / edit / change password
  admin.py         security monitoring dashboard (admin role)
  templates/, static/
tests/             206 pytest tests (validators, auth flows, attacks, lab, dashboard)
scripts/           attack simulation, security-check runner, ZAP runner
demos/             vulnerable vs parameterised SQL demo
zap/               ZAP automation plan
security-reports/  every tool's output
docs/              report (.docx), slides (.pptx), presentation guide, Burp guide, screenshots
```

## Production notes

- Serve behind HTTPS (nginx/Caddy) and set `SESSION_COOKIE_SECURE=1`; HSTS is sent automatically over HTTPS. This clears ZAP's only Medium finding.
- Set `SECRET_KEY` from a secrets manager.
- Use Redis for `RATELIMIT_STORAGE_URI` when running several processes.
