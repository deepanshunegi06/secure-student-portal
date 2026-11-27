# Burp Suite – Manual Testing Guide

The brief asks you to use Burp Suite to inspect login requests. Burp is a GUI tool,
so these steps are for you to do by hand (for viva screenshots). Every test below
is also automated in `scripts/attack_simulation.py`, so you can compare your
manual results with the automated report in `security-reports/attack-simulation-report.md`.

## Setup (Burp Suite Community Edition, free)
1. Download from https://portswigger.net/burp/communitydownload and install.
2. Start the app: `.venv312/bin/python run.py` → http://127.0.0.1:5050 (demo logins in `docs/CREDENTIALS.md`)
3. In Burp: **Proxy → Intercept → Open Browser** (Burp's built-in Chromium is already proxied).
4. In that browser, open `http://127.0.0.1:5050`.

## Test 1 – Inspect the login request
1. Turn **Intercept on**, submit the login form.
2. Observe the request:
   ```
   POST /login HTTP/1.1
   Content-Type: application/x-www-form-urlencoded
   Cookie: ssp_session=...

   csrf_token=IjU2...&identifier=asha.verma%40college.edu&password=purple+mango+river+desk
   ```
3. **What to note in the report:**
   - The password travels in the body (never in the URL). In production this is protected by HTTPS.
   - There is a `csrf_token` field. Delete it and **Forward** → you get *400 Bad request*.
4. Look at the response in **HTTP history**:
   - `Set-Cookie: ssp_session=...; HttpOnly; Path=/; SameSite=Strict`
   - `Content-Security-Policy`, `X-Frame-Options: DENY`, `Cache-Control: no-store`, `Server: SSP`.

## Test 2 – SQL injection via Repeater
1. Right-click the login request → **Send to Repeater**.
2. Replace `identifier=` with each payload (URL-encode with Ctrl+U):
   - `' OR '1'='1`
   - `admin'--`
   - `' UNION SELECT NULL--`
3. Get a fresh `csrf_token` each time (reload `/login` and copy it), then click **Send**.
4. Expected: **401** + "Invalid login details" every time. No SQL error is ever shown.

## Test 3 – Brute force with Intruder
1. Send the login request to **Intruder**, mark the `password` value as the payload position.
2. Load 10 wrong passwords and start the attack.
3. Expected: after 5 failures, the account locks (even the right password is refused),
   and after 10 requests per minute you get **429 Too Many Requests**.
4. Log in as admin and open **Security Dashboard** to see `LOGIN_FAILED`, `ACCOUNT_LOCKED`, `RATE_LIMITED` events.

## Test 4 – Privilege escalation by tampering (mass assignment)
1. Log in as a student, open **Edit profile**, intercept the save request.
2. Append `&role=admin&email=evil%40x.com` to the body and forward.
3. Expected: profile saves, but role and email are **unchanged**; the admin dashboard
   shows a `TAMPERING_DETECTED` event.

## Test 5 – Session handling
1. Note the `ssp_session` cookie before login and after login – it changes (session fixation defence).
2. Log out, then use Repeater to replay the old cookie on `GET /profile/` after a password change
   → redirected to login (server-side session revocation).
3. Change `semester=5` to `semester=9` or `branch=CSE` to `branch=HACK` → 400 with a validation error.
