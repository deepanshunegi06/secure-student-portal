# Attack Simulation Report

Target: `http://127.0.0.1:5051`  
Run at: 2026-11-24T20:09:21  
**Result: 45/45 checks passed**

| # | Category | Test | Result | Evidence |
|---|---|---|---|---|
| 1 | Setup | register victim200717@college.edu | ✅ PASS | HTTP 302 |
| 2 | Setup | register other200717@college.edu | ✅ PASS | HTTP 302 |
| 3 | SQL injection | login identifier="' OR '1'='1" | ✅ PASS | HTTP 401, authenticated=False |
| 4 | SQL injection | login identifier="' OR '1'='1' --" | ✅ PASS | HTTP 401, authenticated=False |
| 5 | SQL injection | login identifier="admin'--" | ✅ PASS | HTTP 401, authenticated=False |
| 6 | SQL injection | login identifier="victim200717@college.edu'--" | ✅ PASS | HTTP 401, authenticated=False |
| 7 | SQL injection | login identifier="' UNION SELECT NULL--" | ✅ PASS | HTTP 401, authenticated=False |
| 8 | SQL injection | login identifier="'; DROP TABLE users; --" | ✅ PASS | HTTP 401, authenticated=False |
| 9 | SQL injection | password=' OR '1'='1 for real account | ✅ PASS | HTTP 401 |
| 10 | SQL injection | users table still intact after DROP attempt | ✅ PASS | victim can still log in |
| 11 | SQL injection | SQL payload in registration roll number rejected | ✅ PASS | HTTP 400 |
| 12 | Authentication | no user enumeration (same msg for bad pw vs unknown user) | ✅ PASS | 401/401 |
| 13 | Authentication | account locked after 5 failed attempts (correct pw refused) | ✅ PASS | HTTP 401 |
| 14 | Authentication | login rate limiting (10/min/IP) | ✅ PASS | codes=[401, 401, 401, 401, 429, 429, 429, 429, 429, 429, 429, 429] |
| 15 | Session | session cookie rotated at login (anti-fixation) | ✅ PASS | cookie changed |
| 16 | Session | cookie HttpOnly | ✅ PASS | ssp_session=.eJx9j01Lw0AQhv9KmKtp2Y80tnvTIiheiikVkbIkm2ldTXbjzkaU0v_uBqFHTy88PDPzzgn0oavpD... |
| 17 | Session | cookie SameSite=Strict | ✅ PASS |  |
| 18 | Session | logout via GET refused (needs POST+CSRF) | ✅ PASS | HTTP 405 |
| 19 | Session | after logout, browser session no longer authenticated | ✅ PASS |  |
| 20 | Session | cookie copied before logout cannot be replayed (server-side revocation) | ✅ PASS | replayed cookie authenticated=False |
| 21 | Session | Cache-Control: no-store on authenticated pages | ✅ PASS | no-store, max-age=0 |
| 22 | CSRF | profile update without CSRF token rejected | ✅ PASS | HTTP 400 |
| 23 | CSRF | profile update with forged token rejected | ✅ PASS | HTTP 400 |
| 24 | Access control | mass assignment (role=admin, email change) ignored | ✅ PASS | role still student, email unchanged |
| 25 | Access control | student forbidden from /admin/security | ✅ PASS | HTTP 403 |
| 26 | Access control | IDOR attempt /profile/?id=1 | ✅ PASS | HTTP 200, other user's data leaked=False |
| 27 | Access control | IDOR attempt /profile/?user_id=1 | ✅ PASS | HTTP 200, other user's data leaked=False |
| 28 | Access control | IDOR attempt /profile/1 | ✅ PASS | HTTP 404, other user's data leaked=False |
| 29 | Access control | open redirect via ?next= blocked | ✅ PASS | /profile/ |
| 30 | Validation | semester='9' rejected | ✅ PASS | HTTP 400 |
| 31 | Validation | semester='1 OR 1=1' rejected | ✅ PASS | HTTP 400 |
| 32 | Validation | branch='HACKING' rejected | ✅ PASS | HTTP 400 |
| 33 | Validation | full_name='<script>alert(1)</script>' rejected | ✅ PASS | HTTP 400 |
| 34 | Validation | phone='12345' rejected | ✅ PASS | HTTP 400 |
| 35 | Validation | full_name='AAAAAAAAAAAAAAAAAAAAAAAAAAAAAA' rejected | ✅ PASS | HTTP 400 |
| 36 | Validation | weak password 'password' rejected at registration | ✅ PASS | HTTP 400 |
| 37 | XSS | reflected payload in login not echoed raw | ✅ PASS |  |
| 38 | Headers | Content-Security-Policy | ✅ PASS | default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self |
| 39 | Headers | X-Frame-Options | ✅ PASS | DENY |
| 40 | Headers | X-Content-Type-Options | ✅ PASS | nosniff |
| 41 | Headers | Referrer-Policy | ✅ PASS | no-referrer |
| 42 | Headers | Permissions-Policy | ✅ PASS | geolocation=(), camera=(), microphone=(), payment=() |
| 43 | Headers | Server header does not disclose stack | ✅ PASS | SSP |
| 44 | Errors | 404 page is generic (no stack trace) | ✅ PASS |  |
| 45 | Errors | oversized body rejected (413) | ✅ PASS | HTTP 413 |
