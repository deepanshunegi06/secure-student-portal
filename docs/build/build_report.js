// Builds docs/Secure_Student_Portal_Project_Report.docx
// Run: NODE_PATH=~/capstone-tools/deck/node_modules node docs/build/build_report.js
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell,
  WidthType, ShadingType, ImageRun, PageBreak, LevelFormat, TableOfContents, Footer, Header,
  PageNumber, BorderStyle,
} = require("docx");

const ROOT = path.resolve(__dirname, "..", "..");
const S = JSON.parse(fs.readFileSync(path.join(ROOT, "security-reports", "summary.json"), "utf8"));
const SHOTS = path.join(ROOT, "docs", "screenshots");
const NAVY = "12234A", BLUE = "2A78D6", GREY = "5B6577", LIGHT = "EEF5FE", GOOD = "0B6B1B";
const FONT = "Calibri";
const W = 9026; // A4 text width in DXA with 1" margins

// ---------- helpers ----------
const p = (text, opts = {}) => new Paragraph({
  spacing: { after: 120, line: 300 }, ...opts,
  children: Array.isArray(text) ? text : [new TextRun({ text, font: FONT, size: 22 })],
});
const r = (text, o = {}) => new TextRun({ text, font: o.mono ? "Consolas" : FONT, size: o.size || 22, ...o });
const b = (text) => r(text, { bold: true });
const code = (text) => r(text, { mono: true, size: 19, color: "1C3D7A" });
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)], pageBreakBefore: true });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const h3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(t)] });
const bullet = (children, level = 0) => new Paragraph({
  numbering: { reference: "bullets", level }, spacing: { after: 60, line: 280 },
  children: typeof children === "string" ? [r(children)] : children,
});
const num = (children) => new Paragraph({
  numbering: { reference: "numbers", level: 0 }, spacing: { after: 60, line: 280 },
  children: typeof children === "string" ? [r(children)] : children,
});
const codeBlock = (lines) => lines.map((l, i) => new Paragraph({
  style: "CodeBlock",
  shading: { type: ShadingType.CLEAR, fill: "F3F5F9", color: "auto" },
  spacing: { after: i === lines.length - 1 ? 160 : 0, line: 260 },
  indent: { left: 200, right: 200 },
  children: [new TextRun({ text: l || " ", font: "Consolas", size: 18, color: "1F2937" })],
}));
const caption = (t) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 },
  children: [new TextRun({ text: t, italics: true, size: 19, color: GREY, font: FONT })] });

let figN = 0;
function figure(file, title, widthPx = 600) {
  const fp = path.join(SHOTS, file);
  if (!fs.existsSync(fp)) return [p(`[missing screenshot: ${file}]`)];
  figN += 1;
  const buf = fs.readFileSync(fp);
  const ratio = buf.readUInt32BE(20) / buf.readUInt32BE(16); // PNG IHDR height/width
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true,
      children: [new ImageRun({ type: "png", data: buf, transformation: { width: widthPx, height: Math.round(widthPx * ratio) },
        altText: { title, description: title, name: file } })] }),
    caption(`Figure ${figN}: ${title}`),
  ];
}

let tabN = 0;
function table(headers, rows, widths, title) {
  tabN += 1;
  const border = { style: BorderStyle.SINGLE, size: 4, color: "D5DCE6" };
  const borders = { top: border, bottom: border, left: border, right: border };
  const cell = (text, i, head) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, borders,
    shading: head ? { type: ShadingType.CLEAR, fill: NAVY, color: "auto" } : undefined,
    margins: { top: 70, bottom: 70, left: 110, right: 110 },
    children: [new Paragraph({ spacing: { after: 0, line: 260 }, children: (Array.isArray(text) ? text : [String(text)]).map(t =>
      typeof t === "string" ? new TextRun({ text: t, font: FONT, size: 19, bold: head, color: head ? "FFFFFF" : "1F2937" }) : t) })],
  });
  const out = [];
  if (title) out.push(new Paragraph({ spacing: { before: 160, after: 80 }, keepNext: true,
    children: [new TextRun({ text: `Table ${tabN}: ${title}`, bold: true, size: 19, color: GREY, font: FONT })] }));
  out.push(new Table({
    width: { size: widths.reduce((a, c) => a + c, 0), type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, children: headers.map((h, i) => cell(h, i, true)) }),
      ...rows.map(row => new TableRow({ cantSplit: true, children: row.map((c, i) => cell(c, i, false)) }))],
  }));
  out.push(new Paragraph({ spacing: { after: 120 }, children: [] }));
  return out;
}
const ok = (t = "Done") => new TextRun({ text: "✔ " + t, color: GOOD, bold: true, font: FONT, size: 19 });

// ---------- content ----------
const today = new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });
const zapAlerts = S.zap.alerts || [];
const atk = S.attack_sim;

const TEAM = JSON.parse(fs.readFileSync(path.join(__dirname, "team.json"), "utf8"));
function teamTable() {
  const border = { style: BorderStyle.SINGLE, size: 4, color: "D5DCE6" };
  const borders = { top: border, bottom: border, left: border, right: border };
  const widths = [600, 3400, 2400];
  const cell = (t, i, head) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, borders,
    shading: head ? { type: ShadingType.CLEAR, fill: NAVY, color: "auto" } : undefined,
    margins: { top: 80, bottom: 80, left: 140, right: 140 },
    children: [new Paragraph({ spacing: { after: 0 }, alignment: i === 1 ? AlignmentType.LEFT : AlignmentType.CENTER,
      children: [new TextRun({ text: t, font: FONT, size: 22, bold: head, color: head ? "FFFFFF" : "1F2937" })] })],
  });
  return new Table({
    width: { size: 6400, type: WidthType.DXA }, columnWidths: widths, alignment: AlignmentType.CENTER,
    rows: [new TableRow({ children: ["S.No.", "Name", "Roll Number"].map((h, i) => cell(h, i, true)) }),
      ...TEAM.members.map((m, n) => new TableRow({ children: [String(n + 1), m.name, m.roll].map((c, i) => cell(c, i, false)) }))],
  });
}

const cover = [
  new Paragraph({ spacing: { before: 1000, after: 200 }, alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "CAPSTONE PROJECT REPORT", bold: true, size: 26, color: BLUE, font: FONT, characterSpacing: 60 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 },
    children: [new TextRun({ text: TEAM.project, bold: true, size: 52, color: NAVY, font: FONT })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 700 },
    children: [new TextRun({ text: "Design, implementation and security verification of a web application built against the OWASP Top 10:2025", italics: true, size: 26, color: GREY, font: FONT })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 },
    children: [new TextRun({ text: "Submitted by", bold: true, size: 26, color: NAVY, font: FONT })] }),
  teamTable(),
  new Paragraph({ spacing: { after: 500 }, children: [] }),
  ...[["Course", "Secure Software Development"], ["Technology", "Python 3.12, Flask 3.1, SQLite, Argon2id"],
    ["Date", today]].map(([k, v]) =>
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 },
      children: [new TextRun({ text: `${k}:  `, bold: true, size: 24, font: FONT, color: NAVY }), new TextRun({ text: v, size: 24, font: FONT })] })),
];

const body = [];
const add = (...xs) => xs.flat().forEach(x => body.push(x));

// Abstract
add(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Abstract")] }));
add(p("Web applications that handle student data are a frequent target of credential stuffing, SQL injection and session hijacking. This project designs and builds a Secure Student Registration and Login Portal in which a student can register, log in, view their profile and update a limited set of profile fields, with security treated as the primary requirement rather than an afterthought."));
add(p([r("All controls required by the capstone brief are implemented: password hashing, session management, input validation with allow-lists, parameterised SQL, failed-login logging, generic error handling and automatic session timeout. The project goes beyond the brief by following the newest standards: every control is mapped to the "), b("OWASP Top 10:2025"), r(", the password policy follows "), b("NIST SP 800-63B-4 (July 2025)"), r(" including a HaveIBeenPwned breach check, and sessions are revocable server-side.")]));
add(p([r("The application includes an interactive "), b("Security Lab"), r(" that demonstrates attacks against vulnerable and secure code side by side, and an admin "), b("Security Monitoring Dashboard"), r(". Security was verified with SonarQube (quality gate "), b(S.sonarqube.gate), r("), OWASP ZAP authenticated active scanning ("), b(`${S.zap.high} high-risk alerts`), r("), an automated Burp-style attack simulation ("), b(`${atk.passed}/${atk.total} attacks blocked`), r("), Bandit, Semgrep, pip-audit and "), b(`${S.tests.passed} automated tests with ${S.tests.coverage}% code coverage`), r(".")]));

add(new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: [new TextRun("Table of Contents")] }));
add(new TableOfContents("Table of Contents", { hyperlink: true, headingStyleRange: "1-2" }));
add(p([r("(If page numbers are missing, right-click the table in Word and choose ", { italics: true, color: GREY }), r("Update Field", { italics: true, bold: true, color: GREY }), r(".)", { italics: true, color: GREY })]));

// 1 Introduction
add(h1("1. Introduction"));
add(h2("1.1 Background"));
add(p("Authentication systems are the front door of every web application. The OWASP Top 10:2025, built from vulnerability data on more than 2.8 million applications, lists Broken Access Control, Security Misconfiguration, Cryptographic Failures, Injection and Authentication Failures among the most critical risks. A student portal must defend against all of them while staying simple to use."));
add(h2("1.2 Project team"));
add(p("This project was carried out by a team of five students:"));
TEAM.members.forEach(m => add(bullet([b(m.name), r(`  (Roll No. ${m.roll})`)])));
add(h2("1.3 Problem statement"));
add(p("Build a small web application where a student can register, log in, view their profile and update limited profile information, and prove, with industry tools, that it resists common web attacks such as SQL injection (for example the classic payload ' OR '1'='1), brute-force login, session hijacking, cross-site request forgery and cross-site scripting."));
add(h2("1.4 Objectives"));
["Implement every feature and security control listed in the capstone brief.",
  "Apply defence in depth: no single control should be the only barrier against an attack.",
  "Follow current standards: OWASP Top 10:2025, OWASP Cheat Sheets and NIST SP 800-63B-4.",
  "Verify security with static analysis (SonarQube), dynamic scanning (OWASP ZAP) and request tampering (Burp Suite-style tests).",
  "Make the security visible and demonstrable through an interactive lab and a monitoring dashboard."].forEach(t => add(num(t)));
add(h2("1.5 Scope"));
add(p("In scope: registration, login/logout, profile view and limited edit, password change, session handling, an admin monitoring role, and security testing. Out of scope: email verification, password reset by email and multi-factor authentication, which are listed as future work."));

// 2 Requirements
add(h1("2. Requirements and Compliance"));
add(p("Table 1 lists each requirement from the capstone brief, how it was implemented, and its status."));
add(table(["Requirement (from brief)", "Implementation", "Status"], [
  ["User registration", "Validated form, duplicate email/roll check, CSRF token", [ok()]],
  ["Login / logout", "Login by email or roll number; logout is POST + CSRF", [ok()]],
  ["Password hashing", "Argon2id (64 MiB, t=3, p=2), random 16-byte salt, auto-rehash", [ok()]],
  ["Session management", "Signed HttpOnly SameSite=Strict cookie + server-side session registry", [ok()]],
  ["Profile page", "Shows only the logged-in user's data; no IDs in URLs", [ok()]],
  ["Input validation", "Server-side allow-list validation for every field", [ok()]],
  ["Whitelist: branch, semester, gender", "Fixed allow-lists; any other value is rejected", [ok()]],
  ["SQL-injection protection", "100% parameterised, fully static SQL statements", [ok()]],
  ["Failed-login logging", "Database table + JSON log file; admin dashboard", [ok()]],
  ["Error handling", "Generic error pages; stack traces only in logs/error.log", [ok()]],
  ["Automatic session timeout", "15-minute idle + 8-hour absolute timeout, server-enforced", [ok()]],
  ["SonarQube testing", `Quality gate ${S.sonarqube.gate}; ${S.sonarqube.vulnerabilities} vulnerabilities`, [ok()]],
  ["OWASP ZAP testing", `Authenticated active scan; ${S.zap.high} High alerts`, [ok()]],
  ["Burp Suite testing", `Automated tampering suite (${atk.passed}/${atk.total}) + manual Burp guide`, [ok()]],
  ["Manual SQLi test ' OR '1'='1", "Blocked on login, registration and in the lab", [ok()]],
], [2600, 4900, 1526], "Brief requirements and implementation status"));
add(h2("2.1 Validation rules"));
add(table(["Field", "Rule (allow-list)", "Example rejected input"], [
  ["Name", "Letters and single spaces only, ≤ 60 characters", "Robert'); DROP TABLE users;--"],
  ["Email", "RFC-valid address (email-validator), ≤ 254 characters", "' OR '1'='1"],
  ["Roll number", "10–12 alphanumeric characters", "21-CSE-001"],
  ["Semester", "Exactly one of 1–8 (rejects 01, 3.0, +3)", "9  /  1 OR 1=1"],
  ["Branch", "CSE, IT, ECE, EEE, ME, CE, AIML, DS", "ADMIN"],
  ["Gender", "Male, Female, Other, Prefer not to say", "Robot"],
  ["Phone (optional)", "10-digit Indian mobile starting 6–9", "12345"],
  ["Password", "15–128 characters, not common, not personal, not breached (NIST SP 800-63B-4)", "Password123!"],
], [1700, 4300, 3026], "Server-side validation rules"));
add(p([b("Note on password length. "), r("The brief asks for a minimum of 8 characters. The portal requires 15, which still satisfies \"minimum 8\" and follows NIST SP 800-63B-4 (2025): passwords used as a single factor SHALL be at least 15 characters, and composition rules such as \"must contain a symbol\" SHALL NOT be imposed. For example, Str0ng!Passw0rd looks complex but appears in 23 known data breaches.")]));

// 3 Design
add(h1("3. System Design"));
add(h2("3.1 Technology stack"));
add(table(["Layer", "Technology", "Why"], [
  ["Language / framework", "Python 3.12, Flask 3.1", "Small, readable, syllabus-aligned; 3.12 is supported (3.9 is end-of-life)"],
  ["Database", "SQLite 3", "Zero setup; parameterised queries via sqlite3"],
  ["Password hashing", "argon2-cffi (Argon2id)", "OWASP's first recommendation; memory-hard"],
  ["CSRF", "Flask-WTF CSRFProtect", "Synchroniser tokens on every POST"],
  ["Rate limiting", "Flask-Limiter", "Per-IP limits on login and registration"],
  ["Email validation", "email-validator", "Standards-compliant parsing"],
  ["Web server", "Waitress (WSGI)", "Production-grade; no version disclosure"],
  ["Testing", "pytest, SonarQube, OWASP ZAP, Bandit, Semgrep, pip-audit", "Static, dynamic and dependency analysis"],
], [2200, 3000, 3826], "Technology stack"));
add(h2("3.2 Architecture"));
add(p("The application follows Flask's application-factory pattern with one blueprint per concern. All security-relevant settings are in a single configuration file so they can be reviewed in one place."));
add(...codeBlock([
  "app/",
  "  __init__.py     application factory, CSRF, rate limiter, error handlers",
  "  config.py       every security setting in one place",
  "  db.py           schema + all parameterised queries",
  "  validators.py   allow-list validation + NIST password policy + HIBP",
  "  security.py     Argon2id, sessions, timeouts, headers, audit logging",
  "  auth.py         register / login / logout",
  "  profile.py      profile view / edit / change password / devices",
  "  admin.py        security monitoring dashboard (admin role)",
  "  lab.py          Security Lab (sandboxed attack demonstrations)",
  "  charts.py       server-rendered SVG charts (no external JavaScript)",
  "tests/            " + S.tests.passed + " pytest tests",
  "scripts/          attack simulation, ZAP / SonarQube runners, demo seeding",
]));
add(h2("3.3 Database schema"));
add(table(["Table", "Key columns", "Purpose"], [
  ["users", "id, full_name, email (unique), roll_number (unique), branch, semester (CHECK 1–8), gender, phone, password_hash, role (CHECK student|admin), failed_attempts, locked_until, session_version", "Student and admin accounts"],
  ["user_sessions", "sid (random 256-bit), user_id, created_at, ip, user_agent", "Server-side session registry, enabling revocation"],
  ["security_events", "ts, event_type, user_id, identifier, ip, user_agent, detail", "Audit log for monitoring (OWASP A09)"],
], [1700, 5000, 2326], "Database tables"));
add(p("Database constraints (UNIQUE, CHECK) enforce the same rules as the application as a final safety net."));
add(h2("3.4 The login flow: defence in depth"));
add(p("Every login request passes through eight independent layers. An attacker must defeat all of them; the system needs only one to hold."));
["Rate limit: 10 POSTs per minute per IP (HTTP 429).",
  "CSRF check: the token must match the session.",
  "Allow-list validation of the identifier (email or roll number).",
  "Parameterised lookup of the user.",
  "Lockout check: 5 failures lock the account for 15 minutes.",
  "Argon2id verification (a dummy hash is verified for unknown users to equalise timing).",
  "A new session is issued: old data cleared, new random session ID stored server-side.",
  "Audit log entry written to the database and the JSON log file."].forEach(t => add(num(t)));
add(figure("03_home_pipeline.png", "The eight login defence layers as shown in the application"));

// 4 Implementation
add(h1("4. Implementation of Security Controls"));
add(h2("4.1 Password storage: Argon2id"));
add(p("Passwords are hashed with Argon2id using 64 MiB of memory, 3 iterations and 2 lanes, which is above the OWASP baseline (19 MiB, t=2, p=1). Each hash includes a random 16-byte salt and its own parameters, so parameters can be raised later; old hashes are upgraded transparently at the next login. Passwords are never logged or echoed back into forms."));
add(...codeBlock(["$argon2id$v=19$m=65536,t=3,p=2$<16-byte salt>$<32-byte hash>"]));
add(h2("4.2 SQL injection prevention"));
add(p("Every query uses ? placeholders, and every SQL statement in the application is static text, so user input can never change a query's structure. Compare the vulnerable pattern from the brief with the implementation:"));
add(...codeBlock([
  "# VULNERABLE (from the brief) - never used in this project",
  "\"SELECT * FROM users WHERE username = '\" + username + \"' AND password = '\" + password + \"'\"",
  "",
  "# SECURE (app/db.py)",
  "get_db().execute(\"SELECT * FROM users WHERE email = ? OR roll_number = ?\", (identifier, identifier))",
]));
add(h2("4.3 Session management"));
["Session cookie: HttpOnly, SameSite=Strict, signed with a random secret key (Secure flag under HTTPS).",
  "Session fixation prevention: the session is cleared and a new random session ID is issued at login.",
  "Server-side registry: logout, timeout, password change or an admin revoke deletes the record, so a copied cookie cannot be replayed.",
  "Idle timeout of 15 minutes and absolute timeout of 8 hours, enforced on the server; the browser shows a countdown and a warning at 60 seconds.",
  "Password change logs out every device; users can also sign out other devices from their profile."].forEach(t => add(bullet(t)));
add(h2("4.4 Brute-force and enumeration protection"));
["Account lockout after 5 failures for 15 minutes; admins can unlock early.",
  "Per-IP rate limits: 10 login and 5 registration POSTs per minute.",
  "Identical message for unknown user, wrong password and locked account (\"Invalid login details\").",
  "Equal response timing: a dummy Argon2id verification runs when the user does not exist."].forEach(t => add(bullet(t)));
add(h2("4.5 Password policy (NIST SP 800-63B-4)"));
["Minimum 15 characters, maximum 128; spaces and Unicode allowed (passphrases).",
  "No composition rules, as required by NIST.",
  "Blocklist of 38,458 common passwords (SecLists) plus service-specific words.",
  "Must not contain the user's name or email name.",
  "Breach check through the HaveIBeenPwned k-anonymity API: only the first five characters of the SHA-1 hash leave the server, so the password itself is never sent. The check fails open if the service is unreachable.",
  "A live checklist and strength meter in the registration and change-password forms."].forEach(t => add(bullet(t)));
add(h2("4.6 Cross-site scripting, CSRF and security headers"));
add(p("Jinja2 auto-escapes every value. The Content-Security-Policy allows scripts and styles only from the application's own origin, which is why the application contains no inline JavaScript or CSS at all. CSRF tokens protect every state-changing request."));
add(table(["Header", "Value", "Protects against"], [
  ["Content-Security-Policy", "default-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none' …", "XSS, injection, clickjacking"],
  ["X-Frame-Options", "DENY", "Clickjacking"],
  ["X-Content-Type-Options", "nosniff", "MIME sniffing"],
  ["Referrer-Policy", "no-referrer", "URL leakage"],
  ["Permissions-Policy", "geolocation=(), camera=(), microphone=(), payment=()", "Abuse of browser APIs"],
  ["Cross-Origin-*-Policy", "same-origin / require-corp", "Cross-origin attacks"],
  ["Cache-Control", "no-store", "Viewing pages from cache after logout"],
  ["Strict-Transport-Security", "max-age=31536000 (over HTTPS)", "Protocol downgrade"],
  ["Server", "SSP (generic)", "Version disclosure"],
], [2400, 3900, 2726], "HTTP security headers"));
add(h2("4.7 Access control"));
["No user IDs appear in any URL; every profile operation acts on the session's own user, which eliminates IDOR.",
  "Profile editing accepts only four fields (name, branch, semester, phone); extra fields such as role=admin are ignored and logged as TAMPERING_DETECTED.",
  "The admin area requires the admin role (HTTP 403 otherwise, logged as ACCESS_DENIED). Admins are created only from the command line.",
  "Open-redirect protection: the ?next= parameter accepts only same-site relative paths."].forEach(t => add(bullet(t)));
add(h2("4.8 Logging, monitoring and error handling"));
add(p("Every security event (successful and failed logins, lockouts, CSRF rejections, rate-limit hits, tampering, access denials, timeouts, password changes and admin actions) is written both to the database and to a rotating JSON log file. Unhandled errors show a generic page (\"Unable to process your request\") while the full stack trace is written to logs/error.log. The admin CSV export neutralises spreadsheet formula injection by prefixing cells that begin with =, +, - or @."));

// 5 UI
add(h1("5. Application and User Interface"));
add(p("The interface uses a custom design system (Inter typeface, Lucide icons, colour-blind-safe chart palette), entirely self-hosted so that the strict Content-Security-Policy is preserved."));
add(figure("01_home_hero.png", "Landing page with the verified security scorecard"));
add(figure("02_home_owasp.png", "OWASP Top 10:2025 coverage shown on the landing page"));
add(figure("04_login.png", "Login page"));
add(figure("05_login_sqli_blocked.png", "Login with ' OR '1'='1 is rejected with a generic message"));
add(figure("06_register_breached_password.png", "Registration: live breach check rejects Password123!"));
add(figure("07_register_strong_password.png", "Registration: a passphrase satisfies every NIST rule"));
add(figure("19_student_profile.png", "Student profile with signed-in devices and account activity"));
add(figure("20_edit_profile.png", "Limited profile editing; identity fields are locked"));
add(figure("21_student_denied_admin.png", "A student requesting the admin area receives a generic 403 page"));

// 6 Security Lab
add(h1("6. Security Lab: Interactive Demonstrations"));
add(p("The Security Lab runs real attacks against deliberately vulnerable code and the portal's secure implementation side by side. It is safe by design: each request uses a throw-away in-memory database with fake data, the connection is read-only (an SQLite authorizer denies everything except SELECT), runaway queries are interrupted by an instruction budget, and every endpoint is rate limited."));
add(figure("08_lab_sqli_union.png", "UNION injection dumps every password from the vulnerable version; the parameterised query blocks it"));
add(figure("09_lab_sqli_bypass.png", "The ' OR '1'='1 authentication bypass"));
add(figure("10_lab_hashing.png", "MD5 vs Argon2id, with attack speed measured live"));
add(figure("11_lab_bruteforce.png", "Brute-force attack: the account locks after five failures and the correct password is refused"));
add(figure("12_lab_validation.png", "Allow-list validation playground using the real validators"));
add(figure("13_lab_xss.png", "Three layers against XSS: validation, output encoding and CSP"));
add(figure("14_lab_csrf.png", "Real forged request rejected with HTTP 400; legitimate request accepted"));
add(figure("15_lab_headers.png", "Live inspection of the security headers (grade A+)"));

// 7 Monitoring
add(h1("7. Security Monitoring Dashboard"));
add(p("Administrators see key indicators for the last 24 hours, an hourly chart of allowed versus blocked events, events by type, the top attacking IP addresses, locked accounts (with an Unlock action), active sessions (with a Revoke action) and a filterable audit log with CSV export. This addresses OWASP A09:2025, Security Logging and Alerting Failures: events are not only recorded but surfaced to someone who can respond."));
add(figure("22_admin_dashboard.png", "Monitoring dashboard: KPIs and charts"));
add(figure("23_admin_tables.png", "Top attacking IPs, locked accounts and active sessions"));
add(figure("24_admin_audit_log.png", "Audit log"));

// 8 Testing
add(h1("8. Testing and Verification"));
add(table(["Tool", "Type", "Result"], [
  ["pytest", "Unit, functional and attack tests", `${S.tests.passed} passed, ${S.tests.failed} failed, ${S.tests.coverage}% coverage`],
  ["SonarQube 26.11", "Static analysis (SAST)", `Quality gate ${S.sonarqube.gate}; ${S.sonarqube.bugs} bugs, ${S.sonarqube.vulnerabilities} vulnerabilities, ${S.sonarqube.hotspots} hotspots; ratings ${S.sonarqube.security_rating}/${S.sonarqube.reliability_rating}/${S.sonarqube.maintainability_rating}`],
  ["OWASP ZAP 2.17", "Dynamic scan (DAST), authenticated", `${S.zap.high} High, ${S.zap.medium} Medium, ${S.zap.low} Low, ${S.zap.info} Informational`],
  ["Attack simulation", "Burp Suite-style request tampering", `${atk.passed}/${atk.total} attacks blocked`],
  ["Bandit", "Python security linter", `${S.bandit.high} High, ${S.bandit.medium} Medium, ${S.bandit.low} Low (reviewed)`],
  ["Semgrep", "OWASP Top 10, Flask and secrets rules", `${S.semgrep.findings} findings (${S.semgrep.rules} rules)`],
  ["pip-audit", "Dependency CVE scan", `${S.pip_audit.vulns} known vulnerabilities`],
], [1900, 3000, 4126], "Summary of verification results"));
add(h2("8.1 Automated test suite"));
add(p(`The ${S.tests.passed} pytest tests cover every validation rule (valid and malicious values), registration and login flows, nine SQL-injection payloads on both login fields, a direct database-layer injection test, XSS escaping, CSRF enforcement, cookie flags, session fixation, idle and absolute timeouts, cookie replay after logout, tampered and foreign-key-signed cookies, role-based access, every security header, generic error pages, request-size limits, rate limiting, the Security Lab sandbox (including read-only enforcement), CSV formula-injection protection and the report download allow-list.`));
add(h2("8.2 SonarQube"));
add(p(`SonarQube Community Build 26.11 analysed ${S.tests.passed ? "the full source with coverage data" : "the source"}. The quality gate result is ${S.sonarqube.gate}, with security rating ${S.sonarqube.security_rating}. The only security-relevant items it raised were the deliberately weak MD5/SHA-1 calls used as the counter-example in the Security Lab and the SHA-1 required by the HaveIBeenPwned protocol. Both were reviewed and documented as intentional exceptions (usedforsecurity=False), since neither is used to store passwords.`));
add(h2("8.3 OWASP ZAP"));
add(p(`ZAP's Automation Framework ran an authenticated spider, an unauthenticated spider, passive scanning and a full active scan, handling anti-CSRF tokens. Results: ${S.zap.high} High, ${S.zap.medium} Medium and ${S.zap.low} Low alerts.`));
add(table(["Risk", "Alert", "Assessment"], zapAlerts.map(a => [a.risk, a.name,
  a.name === "HTTP Only Site" ? "Expected in local HTTP demo. In production the app runs behind HTTPS; HSTS and Secure cookies are already implemented." :
  a.note ? a.note : "Informational only; no vulnerability"]),
  [1400, 3400, 4226], "OWASP ZAP alerts and assessment"));
add(h3("Investigating a false positive"));
add(p("An earlier scan reported a High \"SQL Injection\" (medium confidence) on the gender field of /register and on the Security Lab page. ZAP had sent boolean payloads (Male AND 1=1 --, Male OR 1=1 --) and seen different responses. This was investigated rather than dismissed: the attack requests were replayed and the responses compared after normalising the CSRF token. All three responses were byte-for-byte identical, because the gender allow-list rejects the payload before any SQL runs. The difference ZAP saw was the CSRF token, which is re-signed with a timestamp on every request. The Security Lab hits came from its demo inputs being real HTML forms, which ZAP crawled; they were converted to plain JavaScript widgets. The next full scan reported 0 High alerts."));
add(figure("25_zap_report.png", "OWASP ZAP HTML report"));
add(h2("8.4 Burp Suite-style attack simulation"));
add(p(`The script scripts/attack_simulation.py automates the request tampering the brief asks for in Burp Suite, against a running instance, and records each result. ${atk.passed} of ${atk.total} attacks were blocked. A step-by-step manual Burp Suite guide (docs/burp-suite-guide.md) is included for live demonstration.`));
const cats = {};
atk.checks.forEach(c => { cats[c.category] = cats[c.category] || { n: 0, ok: 0, ex: [] }; cats[c.category].n++; if (c.passed) cats[c.category].ok++; if (cats[c.category].ex.length < 2) cats[c.category].ex.push(c.name); });
add(table(["Category", "Checks", "Examples"], Object.entries(cats).map(([k, v]) => [k, `${v.ok}/${v.n} blocked`, v.ex.join("; ")]),
  [1900, 1500, 5626], "Attack simulation results by category"));
add(figure("17_test_report_checks.png", "In-app test report listing every attack check"));
add(h2("8.5 Issues found and fixed during testing"));
add(p("Testing found real issues, each of which was fixed and re-verified:"));
add(table(["#", "Found by", "Issue", "Fix"], [
  ["1", "pip-audit", "2 CVEs in dnspython (dependency of email-validator)", "Upgraded runtime from Python 3.9 (end-of-life) to 3.12 and dnspython to 2.9.2"],
  ["2", "Attack simulation", "Dev server disclosed \"Werkzeug/3.1.9 Python/3.12\"", "Switched to the Waitress WSGI server with a generic Server header"],
  ["3", "Code review", "A cookie copied before logout could be replayed (client-side sessions)", "Server-side session registry; logout, timeout and password change revoke"],
  ["4", "Bandit", "Dynamic UPDATE statement (B608)", "Rewritten as a fully static SQL statement"],
  ["5", "ZAP", "Scanner blocked by a global 300/hour rate limit, which also hurt users behind college NAT", "Replaced with per-endpoint limits on login and registration"],
  ["6", "ZAP", "Lab demo forms could submit values in the URL when JavaScript was disabled", "Forms changed to POST"],
  ["7", "ZAP", "?next= value reflected into a hidden field", "Only safe relative paths are rendered"],
  ["8", "SonarQube", "autofocus accessibility smell; dynamic autocomplete", "Removed / emitted as literal values"],
  ["9", "ZAP", "Lab demo inputs were HTML forms, so the scanner crawled and attacked them (false-positive SQLi, missing-CSRF warning)", "Converted to JavaScript-only widgets; replay test proved no injection"],
  ["10", "Attack simulation", "Old test password Str0ng!Passw0rd rejected by the new policy (found in 23 breaches)", "Script now uses a random passphrase per run"],
], [500, 1700, 3400, 3426], "Issues found by testing and their fixes"));

// 9 OWASP mapping
add(h1("9. OWASP Top 10:2025 Mapping"));
add(table(["Category", "Controls in this project"], [
  ["A01 Broken Access Control", "No IDs in URLs (no IDOR); RBAC admin area; mass-assignment blocking; CSRF tokens; safe redirects"],
  ["A02 Security Misconfiguration", "Strict CSP and 9 security headers; debugger off; generic Server header; request-size limit"],
  ["A03 Software Supply Chain Failures", "Pinned dependencies; pip-audit with 0 known vulnerabilities; supported Python 3.12"],
  ["A04 Cryptographic Failures", "Argon2id with random salts; random secret key with 0600 permissions; HSTS/Secure cookies over HTTPS"],
  ["A05 Injection", "Static parameterised SQL; allow-list validation; Jinja auto-escaping; CSP"],
  ["A06 Insecure Design", "Threat-modelled login flow; lockout and rate limiting; re-authentication for password change"],
  ["A07 Authentication Failures", "NIST 800-63B-4 passphrases; breach check; lockout; anti-enumeration; session fixation defence; revocation"],
  ["A08 Software or Data Integrity Failures", "Signed sessions bound to a server-side registry; CSRF tokens"],
  ["A09 Security Logging & Alerting Failures", "DB + JSON audit log; monitoring dashboard; admin response actions"],
  ["A10 Mishandling of Exceptional Conditions", "Generic error pages; logged stack traces; fail-safe defaults; HIBP fails open safely"],
], [3100, 5926], "OWASP Top 10:2025 coverage"));

// 10 Conclusion
add(h1("10. Conclusion and Future Work"));
add(h2("10.1 Conclusion"));
add(p(`The project delivers every feature and control in the capstone brief and exceeds it by aligning with the OWASP Top 10:2025 and NIST SP 800-63B-4, adding server-side session revocation, a breach-aware password policy, a monitoring dashboard and an interactive Security Lab. Its security is supported by evidence: the SonarQube quality gate ${S.sonarqube.gate === "PASSED" ? "passed" : "result is " + S.sonarqube.gate}, ZAP reported ${S.zap.high} high-risk alerts, ${atk.passed} of ${atk.total} simulated attacks were blocked, and ${S.tests.passed} automated tests pass with ${S.tests.coverage}% coverage.`));
add(h2("10.2 Limitations"));
["The demonstration runs over local HTTP; production deployment requires TLS (behind nginx or Caddy).",
  "In-memory rate-limit storage suits a single process; multiple workers need Redis.",
  "SQLite is suitable for a department-scale portal; larger deployments should use PostgreSQL.",
  "Account lockout can be abused to lock out a victim temporarily; this is mitigated by a short duration, admin unlock and rate limiting."].forEach(t => add(bullet(t)));
add(h2("10.3 Future work"));
["Multi-factor authentication (TOTP or passkeys / WebAuthn).",
  "Email verification and a secure password-reset flow.",
  "CAPTCHA or proof-of-work after repeated failures.",
  "Continuous integration running the full test and scan suite on every commit.",
  "Alerting (email or chat) on lockout spikes."].forEach(t => add(bullet(t)));

// References
add(h1("References"));
["OWASP Foundation. OWASP Top 10:2025. https://owasp.org/Top10/2025/",
  "NIST. SP 800-63B-4, Digital Identity Guidelines: Authentication and Authenticator Management, July 2025. https://pages.nist.gov/800-63-4/",
  "OWASP Cheat Sheet Series: Password Storage. https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html",
  "OWASP Cheat Sheet Series: Session Management, SQL Injection Prevention, CSRF Prevention, Input Validation.",
  "Biryukov, Dinu, Khovratovich. RFC 9106: Argon2 Memory-Hard Function, 2021.",
  "Troy Hunt. Pwned Passwords k-anonymity API. https://haveibeenpwned.com/API/v3#PwnedPasswords",
  "OWASP ZAP Automation Framework documentation. https://www.zaproxy.org/docs/automate/",
  "SonarSource. SonarQube Community Build documentation. https://docs.sonarsource.com/",
  "Pallets Projects. Flask 3.1 documentation. https://flask.palletsprojects.com/",
  "Daniel Miessler. SecLists: common credentials list. https://github.com/danielmiessler/SecLists"].forEach(t => add(num(t)));

// Appendix
add(h1("Appendix A: How to Run"));
add(...codeBlock([
  "cd secure-student-portal",
  ".venv312/bin/python scripts/seed_demo.py      # fresh demo database",
  ".venv312/bin/python run.py                    # http://127.0.0.1:5050",
  ".venv312/bin/pytest                           # run the test suite",
  "scripts/full_verification.sh                  # tests + SAST + attack simulation + ZAP + SonarQube",
]));
add(p("Demo account credentials are kept in docs/CREDENTIALS.md, which is excluded from version control."));

// ---------- document ----------
const doc = new Document({
  creator: TEAM.members.map(m => m.name).join(", "), title: "Secure Student Registration and Login Portal - Project Report",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "CodeBlock", name: "Code Block", basedOn: "Normal", next: "Normal",
        run: { font: "Consolas", size: 18 }, paragraph: { spacing: { after: 0 } } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 34, bold: true, color: NAVY }, paragraph: { spacing: { before: 120, after: 200 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 27, bold: true, color: BLUE }, paragraph: { spacing: { before: 280, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 23, bold: true, color: NAVY }, paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering: { config: [
    { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
    { reference: "numbers", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 540, hanging: 340 } } } }] },
  ] },
  features: { updateFields: true },
  sections: [
    { properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
      children: cover },
    { properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1300, left: 1440, right: 1440 } } },
      headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT,
        children: [new TextRun({ text: "Secure Student Registration and Login Portal", size: 17, color: GREY, font: FONT })] })] }) },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
        children: [new TextRun({ children: ["Page ", PageNumber.CURRENT], size: 18, color: GREY, font: FONT })] })] }) },
      children: body },
  ],
});
const out = path.join(ROOT, "docs", "Secure_Student_Portal_Project_Report.docx");
Packer.toBuffer(doc).then(buf => { fs.writeFileSync(out, buf); console.log("Wrote", out, (buf.length / 1024 / 1024).toFixed(1) + " MB"); });
