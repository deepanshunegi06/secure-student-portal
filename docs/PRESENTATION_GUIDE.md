# Presentation Guide: Secure Student Registration & Login Portal

Everything you need for the meeting: setup, a timed demo script, what to say,
and answers to the questions professors usually ask.

Logins and passwords are in **`docs/CREDENTIALS.md`** (kept out of git).

---

## 1. Thirty minutes before the meeting

Open **Terminal** and run these one at a time:

```bash
cd ~/Documents/Codex/2026-11-17/bro-give-me-a-prompt-for/claude-handoff/secure-student-portal
```

```bash
.venv312/bin/python scripts/seed_demo.py
```
This gives you a fresh database with the demo accounts and a realistic attack history.
It also locks Rahul's account on purpose, so you can show "unlock" live.

```bash
.venv312/bin/python run.py
```
Leave this window open. The app is now at **http://127.0.0.1:5050**.

Then in your browser (Chrome or Safari), open these tabs **in this order**:

| Tab | URL | Logged in as |
|---|---|---|
| 1 | http://127.0.0.1:5050/ | nobody |
| 2 | http://127.0.0.1:5050/lab/ | nobody |
| 3 | http://127.0.0.1:5050/login | nobody (you'll log in live) |
| 4 | http://127.0.0.1:5050/report | nobody |
| 5 | `security-reports/zap-report.html` (double-click the file) | - |

Also have open:
- The **slides**: `docs/Secure_Student_Portal_Presentation.pptx`
- The **report**: `docs/Secure_Student_Portal_Project_Report.docx`
- VS Code (or any editor) showing `app/db.py` and `app/validators.py`, in case they ask to see code

> Tip: zoom the browser to 110–125% (Cmd +) so people at the back can read it.

Optional, only if they want to see the real SonarQube UI (it takes ~2 minutes to start):
```bash
SONAR_JAVA_PATH=$(echo ~/capstone-tools/jdk21/*/Contents/Home/bin/java) ~/capstone-tools/sonarqube/sonarqube-26.11.0.134175/bin/macosx-universal-64/sonar.sh start
```
Then open http://127.0.0.1:9000 and log in with the SonarQube admin account from `CREDENTIALS.md`.

---

## 2. The demo script (12–15 minutes)

### Part A: Slides, 3 min (slides 1–6)
Say:
> "The brief asked for a student registration and login portal with password hashing,
> sessions, validation, SQL-injection protection, failed-login logging and session timeout.
> I built all of that, then went further: I mapped every control to the **OWASP Top 10 2025**,
> followed the **NIST 2025 password standard**, and verified it with **SonarQube, OWASP ZAP,
> Burp-style attack tests and 206 automated tests**."

### Part B: Live demo, 8 min

**1. Overview page (Tab 1), 30 sec**
Point at the scorecard: *"206 tests pass, 0 high-risk ZAP alerts, 45 of 45 attacks blocked."*
Scroll to the OWASP grid: *"Every one of the ten 2025 categories is addressed."*
Scroll to the pipeline: *"A login passes through eight independent checks."*

**2. Security Lab → SQL Injection (Tab 2), 2 min. This is your strongest moment.**
- Click **`' OR '1'='1`** →
  *"On the left is the code the brief warns about, string concatenation. The attacker logs in as admin without a password. On the right is my code, a parameterised query. Same input, attack blocked."*
- Click **UNION dump passwords** →
  *"Worse, the vulnerable version leaks every username and password. Mine treats it as plain text."*
- Click **DROP TABLE** → *"The vulnerable version even leaks a database error message."*

**3. Real login page (Tab 3), 1 min**
- Type `' OR '1'='1` in both fields → **"Invalid login details"**.
  *"The real app rejects it at three levels: validation, parameterised SQL, and a generic error."*
- Type `rahul.mehta@college.edu` with any password → same generic message.
  *"Rahul's account is locked after a brute-force attack, but the message doesn't reveal that, so attackers learn nothing."*

**4. Lab → Brute Force, 1 min**
Click **Launch brute-force attack**:
*"After 5 wrong guesses the account locks, and even the correct password is refused. Every attempt takes the same ~60 ms, so timing reveals nothing."*

**5. Lab → Password Hashing, 1 min**
Click **Hash it**:
*"MD5 gives the same hash every time and can be guessed millions of times per second. Argon2id uses a random salt, and on this laptop it's over 100,000 times slower for an attacker."*

**6. Registration (Tab 3 → Register), 1 min**
Type `Password123!` in the password box:
*"Live check against HaveIBeenPwned: this password appears in about 300,000 breaches, so it's rejected. Only the first 5 characters of its SHA-1 hash leave the server."*
Then type `orange kite piano meadow`: all ticks turn green.
*"NIST's 2025 standard says long passphrases beat complex short passwords."*

**7. Log in as admin → Monitoring dashboard, 1.5 min**
Log in with the admin account → click **Monitoring**:
*"Every failed login, lockout, CSRF attempt and tampering attempt we just made is logged here (OWASP A09)."*
- Point at **Top attacking IPs** and the **Events** charts.
- Click **Unlock** on Rahul → *"Admins can respond, not just watch."*
- Click **Revoke** on a session → *"And kill a stolen session server-side."*
- Point at the session timer in the top bar: *"15-minute idle timeout. A warning pops up at 60 seconds."*

**8. Lab → CSRF and Security Headers, 30 sec (if time allows)**
Click **Send forged request** → HTTP 400. Click **Inspect live headers** → grade **A+**.

### Part C: Testing evidence, 2 min (slides on testing + Tab 4/5)
- Open **Test Report** (Tab 4): *"SonarQube quality gate passed, 0 vulnerabilities; ZAP found 0 high risks; 45 of 45 simulated Burp-style attacks blocked."*
- Open the **ZAP HTML report** (Tab 5) to show it's a real scan.
- Explain the one ZAP Medium: *"'HTTP Only Site' is because the demo runs on local http. In production it runs behind HTTPS, and the app already sends HSTS and secure cookies when it does."*

### Part D: Close, 1 min (conclusion slide)
> "To summarise: every requirement in the brief is implemented, every OWASP 2025 category
> is covered, and the security is *proven* by four independent tools and 206 tests.
> Thank you. I'm happy to take questions."

---

## 3. Questions you are likely to be asked (with answers)

**Q1. Why Argon2id and not bcrypt or SHA-256?**
SHA-256 is fast, and fast is bad for passwords: a GPU tries billions per second. Argon2id won the
Password Hashing Competition and is OWASP's first choice. It is memory-hard (64 MiB per guess here),
which makes GPU and ASIC attacks expensive. bcrypt is acceptable but not memory-hard.

**Q2. What is a salt, and where is it stored?**
A random value (16 bytes) added to each password before hashing, so identical passwords get
different hashes and rainbow tables don't work. It's stored inside the hash string itself:
`$argon2id$v=19$m=65536,t=3,p=2$<salt>$<hash>`.

**Q3. How exactly does a parameterised query stop SQL injection?**
The SQL text (with `?` placeholders) and the data are sent to the database separately. The
database compiles the query structure first, then binds the values as pure data, so `' OR '1'='1`
can only ever be compared as a literal string. It can't change the query's logic.

**Q4. If you have parameterised queries, why validate input too?**
Defence in depth. Validation also protects against XSS, bad data, and logic bugs, and it
rejects attacks before any database work happens. Each layer covers the others' gaps.

**Q5. What is whitelist (allow-list) validation vs blacklist?**
An allow-list defines exactly what *is* allowed (semester ∈ {1..8}, branch ∈ fixed list,
name = letters and spaces) and rejects everything else. A blacklist tries to list bad inputs,
and attackers always find one you forgot.

**Q6. Why did you use 15 characters minimum when the brief says 8?**
The brief says *minimum* 8, so 15 still satisfies it. NIST SP 800-63B-4 (July 2025) requires 15 for
single-factor passwords and forbids composition rules ("must contain a symbol"), because length
adds far more strength. Example: `Str0ng!Passw0rd` looks complex but appears in 23 real breaches.

**Q7. How does the session timeout work?**
Each request records `last_seen`. If more than 15 minutes pass, the server ends the session
(idle timeout). There is also an 8-hour absolute limit. The browser shows a countdown and a
warning at 60 seconds, but the server enforces it, not the browser.

**Q8. What stops someone stealing the session cookie?**
The cookie is `HttpOnly` (JavaScript can't read it, so XSS can't steal it), `SameSite=Strict`
(not sent cross-site), signed (can't be forged), and `Secure` under HTTPS. It's also bound to a
server-side session record, so logout, timeout, password change or an admin "revoke" kills it
even if someone copied it.

**Q9. What is session fixation and how do you prevent it?**
An attacker plants a known session ID in the victim's browser before login, then reuses it after.
We clear the session and issue a brand-new random session ID at every login.

**Q10. What is CSRF?**
A malicious site makes your browser send a request to our site using your cookies. We require a
secret per-session token on every POST (the attacker's site can't read it) plus `SameSite=Strict` cookies.
In the lab you can see the forged request get HTTP 400.

**Q11. Why does the login say "Invalid login details" for everything?**
To prevent *user enumeration*: if we said "user not found" vs "wrong password", attackers could
learn which emails are registered. We even equalise response timing with a dummy hash check.

**Q12. Isn't account lockout a denial-of-service risk?**
Yes, an attacker could lock a victim out. That's why the lock is temporary (15 min), admins can
unlock immediately, and per-IP rate limiting slows mass lockouts. It's a deliberate, documented trade-off.

**Q13. Why is the Security Lab's vulnerable code safe to have in the app?**
It runs on a throw-away in-memory database with fake data, created per request. It's read-only
(an SQLite authorizer denies anything but SELECT), it has an instruction budget against runaway
queries, and it's rate limited. The real portal database is never touched.

**Q14. What did SonarQube / ZAP / Burp each find?**
- **SonarQube:** static code analysis. Quality gate passed: 0 bugs, 0 vulnerabilities, A ratings.
  It flagged the deliberate MD5 in the lab demo, which was reviewed and marked as an intentional exception.
- **ZAP:** dynamic scan of the running app (authenticated spider and active attacks). 0 High;
  1 Medium (HTTP only, which is a deployment matter).
- **Burp-style:** our script replays the manual Burp tests: SQLi, tampering, CSRF, IDOR,
  replaying a stolen cookie. 45/45 blocked. `docs/burp-suite-guide.md` shows how to do them by hand in Burp.

**Q15. What real problems did testing find during development?**
(Being honest here impresses examiners.)
1. pip-audit found 2 CVEs in `dnspython` (a dependency), fixed by upgrading Python 3.9 → 3.12.
2. Our attack test found the dev server leaking `Server: Werkzeug/3.1 Python/3.12`, fixed by switching to Waitress.
3. A cookie copied before logout could be replayed, fixed with a server-side session registry.
4. ZAP found the lab's demo forms could send values in the URL, fixed by switching them to POST.
5. A global rate limit blocked legitimate users behind a college NAT, replaced by per-endpoint limits.

**Q16. What is the CSP header doing?**
`Content-Security-Policy: script-src 'self'` tells the browser to run only scripts from our own
files: no inline scripts, no injected `<script>`, no `onerror=` handlers. Even if XSS slipped
through, it wouldn't execute. That's why the app has no inline JavaScript at all.

**Q17. How would you deploy this to production?**
Behind HTTPS (nginx or Caddy) with `SESSION_COOKIE_SECURE=1`, `SECRET_KEY` from a secrets manager,
Redis for rate-limit storage, PostgreSQL instead of SQLite for concurrency, logs shipped to a SIEM,
and the same scans in a CI pipeline.

**Q18. What would you add next?**
Multi-factor authentication (TOTP or passkeys), email verification and a password-reset flow,
and CAPTCHA after repeated failures.

---

## 4. If something goes wrong

| Problem | Fix |
|---|---|
| "Address already in use" when starting | Something is on port 5050. Run `lsof -ti tcp:5050 \| xargs kill` and start again |
| Brute-force lab says "Rate limited" | It's limited to 10 runs a minute (a feature!). Wait 60 seconds |
| Login says "Too many attempts" | Same thing, the login rate limit (10/min). Wait a minute, or say "and that's the rate limiter working" |
| Locked out of the admin account | Stop the app (Ctrl+C), run `seed_demo.py` again, then restart |
| HIBP breach check shows nothing | Internet is off. The check fails *open* by design, which is a good talking point |
| Session expired mid-demo | It's the 15-minute timeout working. Just log in again |
