// Builds docs/Secure_Student_Portal_Presentation.pptx
// Run: PPTX_SKILL=<pptx skill dir> NODE_PATH=~/capstone-tools/deck/node_modules node docs/build/build_deck.js
// Style: plain academic deck - white slides, one accent colour, real screenshots
// and tables; no icon bubbles, emoji or decorative cards.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const ROOT = path.resolve(__dirname, "..", "..");
const S = JSON.parse(fs.readFileSync(path.join(ROOT, "security-reports", "summary.json"), "utf8"));
const TEAM = JSON.parse(fs.readFileSync(path.join(__dirname, "team.json"), "utf8"));
const SHOT = (f) => path.join(ROOT, "docs", "screenshots", f);
const atk = S.attack_sim;

const THEME = {
  name: "Secure Portal Academic",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1F2937", lt1: "FFFFFF", dk2: "1B2B4B", lt2: "F3F5F8",
    accent1: "1F5FA8", accent2: "2E7D32", accent3: "B3261E", accent4: "6B7280",
    accent5: "D6E2F3", accent6: "E5E7EB", hlink: "1F5FA8", folHlink: "1B2B4B",
  },
};
const HEX = { navy: "1B2B4B", blue: "1F5FA8", line: "D1D5DB", grey: "6B7280", band: "F3F5F8" };

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.title = TEAM.project;
pres.author = TEAM.members.map((m) => m.name).join(", ");
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "TITLE",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.9, w: 5.2, h: 1.7, fontSize: 32, bold: true, color: C.background1, valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 2.75, w: 5.0, h: 0.9, fontSize: 15, color: C.accent5, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECTION",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.9, w: 8.8, h: 1.0, fontSize: 36, bold: true, color: C.background1, valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 3.0, w: 8.8, h: 0.8, fontSize: 16, color: C.accent5, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.4, 0.5, 0.45, 0.5],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.6, fontSize: 26, bold: true, color: C.text2, valign: "middle", margin: 0 }, text: "" } },
    { line: { x: 0.5, y: 5.2, w: 9.0, h: 0, line: { color: HEX.line, width: 0.75 } } },
    { text: { text: TEAM.project, options: { x: 0.5, y: 5.25, w: 6, h: 0.25, fontSize: 9, color: C.accent4, margin: 0 } } },
  ],
  slideNumber: { x: 9.1, y: 5.25, w: 0.4, h: 0.25, fontSize: 9, color: HEX.grey, align: "right" },
});

// ---------- helpers ----------
function txt(slide, text, o) { slide.addText(text, { isTextBox: true, margin: 0, fontSize: 15, color: C.text1, valign: "top", ...o }); }
function bullets(slide, items, o) {
  txt(slide, items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 7 } })), o);
}
function shot(slide, file, x, y, w, name) {
  const h = w / 1.6;
  slide.addImage({ path: SHOT(file), x, y, w, h, objectName: name, altText: name });
  slide.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { type: "none" }, line: { color: HEX.line, width: 0.75 }, objectName: name + "-border" });
  return h;
}
function caption(slide, t, x, y, w) { txt(slide, t, { x, y, w, h: 0.4, fontSize: 11, italic: true, color: C.accent4 }); }
function table(slide, rows, o) {
  const body = rows.map((r, i) => r.map((c) => ({
    text: c,
    options: i === 0
      ? { bold: true, color: "FFFFFF", fill: { color: HEX.navy } }
      : { color: "1F2937", fill: { color: i % 2 ? "FFFFFF" : HEX.band } },
  })));
  slide.addTable(body, { fontFace: "Calibri", fontSize: 12, border: { type: "solid", pt: 0.5, color: HEX.line }, valign: "middle", margin: [0.04, 0.08, 0.04, 0.08], ...o });
}
const content = (title, section) => { const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section }); s.addText(title, { placeholder: "title" }); return s; };

// ===== 1. Title =====
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "TITLE", sectionTitle: "Introduction" });
txt(s, "CAPSTONE PROJECT  |  SECURE SOFTWARE DEVELOPMENT", { x: 0.6, y: 0.55, w: 5.2, h: 0.3, fontSize: 11, bold: true, color: C.accent5, charSpacing: 1 });
s.addText(TEAM.project, { placeholder: "title" });
s.addText("A Flask and SQLite web application built and tested against the OWASP Top 10:2025", { placeholder: "body" });
s.addShape(pres.shapes.RECTANGLE, { x: 6.15, y: 0.9, w: 3.35, h: 3.85, fill: { color: "FFFFFF", transparency: 92 }, line: { color: "FFFFFF", transparency: 70, width: 0.75 }, objectName: "team-panel" });
txt(s, "Submitted by", { x: 6.4, y: 1.08, w: 2.9, h: 0.3, fontSize: 12, bold: true, color: C.accent5 });
TEAM.members.forEach((m, i) => {
  txt(s, [{ text: m.name, options: { bold: true, color: "FFFFFF", breakLine: true } }, { text: m.roll, options: { fontSize: 11, color: C.accent5 } }],
    { x: 6.4, y: 1.5 + i * 0.62, w: 2.9, h: 0.55, fontSize: 14 });
});
s.addNotes("Good morning. We are presenting our capstone project, the Secure Student Registration and Login Portal. I am Deepanshu Negi, and my teammates are Devansh Garg, Yash Chauhan, Kush Vats and Satyam Kumar. The brief asked for a small web app where students register, log in and manage their profile securely. We built every requirement, followed the current 2025 security standards, and tested the result with SonarQube, OWASP ZAP and Burp-style attack tests.");

// ===== 2. Agenda =====
s = content("Agenda", "Introduction");
const agenda = ["Problem statement and objectives", "Requirements from the brief", "System design", "Security controls", "Application features", "Testing and results", "Live demonstration", "Conclusion and future work"];
agenda.forEach((a, i) => {
  const col = i < 4 ? 0 : 1, row = i % 4;
  const x = 0.5 + col * 4.6, y = 1.25 + row * 0.9;
  txt(s, String(i + 1).padStart(2, "0"), { x, y, w: 0.6, h: 0.5, fontSize: 24, bold: true, color: C.accent1 });
  txt(s, a, { x: x + 0.7, y: y + 0.07, w: 3.7, h: 0.45, fontSize: 17, color: C.text2 });
});
s.addNotes("This is the order of the presentation. We will spend most of the time on the security controls and a short live demo.");

// ===== 3. Problem & objectives =====
s = content("Problem statement and objectives", "Introduction");
txt(s, "Problem", { x: 0.5, y: 1.15, w: 4.2, h: 0.35, fontSize: 17, bold: true, color: C.accent1 });
txt(s, "Student portals hold personal data and are a common target for SQL injection, password guessing and session hijacking. The brief asks for a portal where a student can register, log in, view their profile and update limited details, with security designed in from the start.",
  { x: 0.5, y: 1.55, w: 4.2, h: 2.6, fontSize: 15, paraSpaceAfter: 6 });
txt(s, "Objectives", { x: 5.2, y: 1.15, w: 4.3, h: 0.35, fontSize: 17, bold: true, color: C.accent1 });
bullets(s, ["Implement every feature and control in the brief", "Apply defence in depth, so no single control is the only barrier", "Follow OWASP Top 10:2025 and NIST SP 800-63B-4", "Verify with SonarQube, OWASP ZAP and Burp-style tests", "Make the security visible in a live demo"],
  { x: 5.2, y: 1.55, w: 4.3, h: 3.3, fontSize: 15 });
s.addNotes("The problem: student portals are a common target. Our objectives were to deliver every requirement, layer the defences, follow current standards and prove the result with testing tools.");

// ===== 4. Requirements =====
pres.addSection({ title: "Design" });
s = content("Requirements from the brief and how we met them", "Design");
table(s, [
  ["Requirement", "Implementation"],
  ["Registration and login / logout", "Validated forms; login by email or roll number; logout is POST with a CSRF token"],
  ["Password hashing", "Argon2id with a random 16-byte salt per password"],
  ["Session management and timeout", "HttpOnly, SameSite=Strict cookie; 15-minute idle and 8-hour absolute timeout"],
  ["Profile page, limited update", "Own data only; only name, branch, semester and phone are editable"],
  ["Input and whitelist validation", "Server-side allow-lists for name, email, roll number, semester (1-8), branch, gender"],
  ["SQL-injection protection", "Every query parameterised; all SQL statements are static"],
  ["Failed-login logging and error handling", "Database and JSON log; generic error pages, details only in logs"],
  ["SonarQube, OWASP ZAP, Burp Suite testing", "All three run; results on the testing slides"],
], { x: 0.5, y: 1.1, w: 9.0, colW: [3.0, 6.0], rowH: 0.42 });
s.addNotes("Every item the brief listed is implemented. The left column is the brief, the right column is how we built it.");

// ===== 5. Architecture =====
s = content("Architecture and technology stack", "Design");
const flow = [["Browser", "HTML, CSS, JS\nstrict CSP"], ["Waitress", "production\nWSGI server"], ["Flask application", "auth, profile, admin,\nlab, security"], ["SQLite", "parameterised\nstatic SQL"]];
flow.forEach((f, i) => {
  const x = 0.5 + i * 2.35;
  s.addShape(pres.shapes.RECTANGLE, { x, y: 1.2, w: 1.95, h: 1.15, fill: { color: i === 2 ? HEX.navy : "FFFFFF" }, line: { color: HEX.navy, width: 1 }, objectName: "flow-" + i });
  txt(s, [{ text: f[0], options: { bold: true, breakLine: true, fontSize: 15 } }, { text: f[1], options: { fontSize: 11 } }],
    { x: x + 0.08, y: 1.25, w: 1.79, h: 1.05, align: "center", valign: "middle", color: i === 2 ? "FFFFFF" : C.text2 });
  if (i < 3) s.addShape(pres.shapes.LINE, { x: x + 1.97, y: 1.775, w: 0.36, h: 0, line: { color: HEX.navy, width: 1.25, endArrowType: "triangle" }, objectName: "flow-arrow-" + i });
});
table(s, [
  ["Layer", "Technology", "Reason"],
  ["Language / framework", "Python 3.12, Flask 3.1", "Readable; Python 3.9 is end-of-life"],
  ["Password hashing", "Argon2id (argon2-cffi)", "OWASP's first recommendation"],
  ["CSRF / rate limiting", "Flask-WTF, Flask-Limiter", "Tokens on every form; per-IP limits"],
  ["Testing", "pytest, SonarQube, ZAP, Bandit, Semgrep, pip-audit", "Static, dynamic and dependency checks"],
], { x: 0.5, y: 2.7, w: 9.0, colW: [2.1, 3.7, 3.2], rowH: 0.42 });
s.addNotes("Four layers: browser, the Waitress server, the Flask application and SQLite. We moved from Python 3.9 to 3.12 because 3.9 is end-of-life and one dependency had known vulnerabilities.");

// ===== 6. Login pipeline =====
s = content("Defence in depth: what happens at login", "Design");
const steps = [["Rate limit", "10 attempts per minute per IP"], ["CSRF check", "token must match the session"], ["Validate", "allow-list email or roll number"], ["Lookup", "parameterised query"],
  ["Lockout check", "5 failures lock for 15 minutes"], ["Argon2id verify", "dummy check for unknown users"], ["New session", "fresh ID, stored server-side"], ["Audit log", "database and JSON log"]];
steps.forEach((st, i) => {
  const col = i < 4 ? 0 : 1, row = i % 4;
  const x = 0.5 + col * 4.6, y = 1.2 + row * 0.92;
  s.addShape(pres.shapes.OVAL, { x, y: y + 0.05, w: 0.48, h: 0.48, fill: { color: HEX.navy }, line: { type: "none" }, objectName: "step-dot-" + i });
  txt(s, String(i + 1), { x, y: y + 0.05, w: 0.48, h: 0.48, fontSize: 15, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
  txt(s, [{ text: st[0], options: { bold: true, color: C.text2, breakLine: true } }, { text: st[1], options: { fontSize: 13, color: C.accent4 } }],
    { x: x + 0.65, y, w: 3.7, h: 0.75, fontSize: 16 });
});
s.addNotes("Every login request passes eight independent checks. An attacker has to defeat all of them; the system only needs one to hold.");

// ===== 7. SQL injection =====
pres.addSection({ title: "Security controls" });
s = content("SQL injection: concatenation vs parameters", "Security controls");
txt(s, "Vulnerable pattern from the brief", { x: 0.5, y: 1.1, w: 4.3, h: 0.3, fontSize: 14, bold: true, color: C.accent3 });
txt(s, "\"SELECT * FROM users WHERE username = '\" + username + \"' AND password = '\" + password + \"'\"",
  { x: 0.5, y: 1.45, w: 4.3, h: 0.75, fontSize: 11, fontFace: "Courier New", fill: { color: "FBEAEA" }, margin: 0.08 });
txt(s, "Our implementation", { x: 0.5, y: 2.4, w: 4.3, h: 0.3, fontSize: 14, bold: true, color: C.accent2 });
txt(s, "execute(\"SELECT * FROM users WHERE email = ? OR roll_number = ?\", (identifier, identifier))",
  { x: 0.5, y: 2.75, w: 4.3, h: 0.75, fontSize: 11, fontFace: "Courier New", fill: { color: "EAF4EB" }, margin: 0.08 });
txt(s, "The query structure and the data reach the database separately, so ' OR '1'='1 is only compared as text. Allow-list validation rejects it before any query runs.",
  { x: 0.5, y: 3.7, w: 4.3, h: 1.2, fontSize: 14 });
shot(s, "08_lab_sqli_union.png", 5.1, 1.15, 4.4, "sqli-screenshot");
caption(s, "Security Lab: the UNION payload dumps all passwords from the vulnerable query; the parameterised query returns nothing.", 5.1, 4.0, 4.4);
s.addNotes("This is the exact vulnerable query from the brief. Concatenation lets ' OR '1'='1 change the logic. We use placeholders, so input can never change the query. In our Security Lab a UNION attack dumps every password from the vulnerable version, and our version blocks it.");

// ===== 8. Passwords =====
s = content("Password storage and password policy", "Security controls");
bullets(s, [
  "Argon2id hashing: 64 MiB memory, 3 passes, random salt",
  "Measured on our laptop: over 100,000 times slower to attack than MD5",
  "NIST SP 800-63B-4 (July 2025): passphrases of 15+ characters, no forced symbols",
  "Blocklist of 38,000 common passwords",
  "Breach check with HaveIBeenPwned; only 5 characters of the hash leave the server",
], { x: 0.5, y: 1.15, w: 4.3, h: 3.8, fontSize: 15 });
shot(s, "06_register_breached_password.png", 5.1, 1.15, 4.4, "pw-screenshot");
caption(s, "Registration rejects Password123!, which appears in about 300,000 data breaches.", 5.1, 4.0, 4.4);
s.addNotes("Passwords are hashed with Argon2id, which is memory-hard and slow for attackers. The policy follows NIST's July 2025 standard: long passphrases instead of complexity rules, plus a live breach check.");

// ===== 9. Sessions & brute force =====
s = content("Sessions and brute-force protection", "Security controls");
bullets(s, [
  "HttpOnly, SameSite=Strict, signed session cookie",
  "New session ID at every login (prevents session fixation)",
  "Sessions stored server-side, so logout, timeout or an admin revoke ends a stolen cookie",
  "15-minute idle timeout with a warning; 8-hour absolute limit",
  "5 failed logins lock the account for 15 minutes",
  "Same message and timing for every failure, so attackers cannot tell which accounts exist",
], { x: 0.5, y: 1.15, w: 4.3, h: 3.9, fontSize: 14 });
shot(s, "11_lab_bruteforce.png", 5.1, 1.15, 4.4, "brute-screenshot");
caption(s, "After five wrong guesses the account locks; even the correct password is refused.", 5.1, 4.0, 4.4);
s.addNotes("Sessions are signed, HttpOnly and stored on the server, so a copied cookie stops working after logout. Five wrong passwords lock the account, and every failure looks the same.");

// ===== 10. XSS / CSRF / headers =====
s = content("XSS, CSRF and HTTP security headers", "Security controls");
table(s, [
  ["Threat", "Controls", "Result"],
  ["Cross-site scripting (XSS)", "Allow-list validation; Jinja auto-escaping; Content-Security-Policy blocks inline scripts", "Script payloads rejected and escaped"],
  ["Cross-site request forgery (CSRF)", "Secret token on every form; SameSite=Strict cookies", "Forged requests get HTTP 400"],
  ["Clickjacking and sniffing", "X-Frame-Options DENY; X-Content-Type-Options nosniff", "Headers present on every page"],
  ["Information leakage", "Referrer-Policy no-referrer; Cache-Control no-store; generic Server header", "No versions or cached pages exposed"],
  ["Error details", "Generic error pages; stack traces written only to logs", "No technical details shown to users"],
], { x: 0.5, y: 1.15, w: 9.0, colW: [2.3, 4.3, 2.4], rowH: 0.6 });
s.addNotes("XSS is blocked by validation, output escaping and the Content-Security-Policy. CSRF tokens protect every form. Nine security headers are sent on every response; our live header check grades A-plus.");

// ===== 11. Access control & logging =====
s = content("Access control and logging", "Security controls");
txt(s, "Access control", { x: 0.5, y: 1.15, w: 4.3, h: 0.35, fontSize: 17, bold: true, color: C.accent1 });
bullets(s, ["No user IDs in URLs, so one student cannot open another's profile", "Extra fields such as role=admin are ignored and logged", "Admin area requires the admin role (HTTP 403 otherwise)", "Admins are created only from the command line"],
  { x: 0.5, y: 1.6, w: 4.3, h: 3.3, fontSize: 15 });
txt(s, "Logging", { x: 5.2, y: 1.15, w: 4.3, h: 0.35, fontSize: 17, bold: true, color: C.accent1 });
bullets(s, ["Every failed login, lockout, CSRF rejection and tampering attempt is logged", "Stored in the database and a rotating JSON log file", "Passwords are never written to any log", "Shown to the admin on the monitoring dashboard"],
  { x: 5.2, y: 1.6, w: 4.3, h: 3.3, fontSize: 15 });
s.addNotes("Students can only ever see their own data because no IDs appear in URLs. Every security event is logged and passwords are never written to logs.");

// ===== 12. Security Lab =====
pres.addSection({ title: "Features" });
s = content("Security Lab: attacks demonstrated side by side", "Features");
shot(s, "09_lab_sqli_bypass.png", 0.5, 1.1, 5.9, "lab-screenshot");
txt(s, "Seven experiments", { x: 6.7, y: 1.1, w: 2.8, h: 0.35, fontSize: 16, bold: true, color: C.text2 });
bullets(s, ["SQL injection", "Password hashing", "Brute force", "Input validation", "Cross-site scripting", "CSRF (real requests)", "Security headers"], { x: 6.7, y: 1.5, w: 2.8, h: 2.4, fontSize: 14 });
caption(s, "Runs on an in-memory, read-only test database, separate from real data.", 6.7, 3.95, 2.8);
s.addNotes("The Security Lab runs real attacks against vulnerable code and our code side by side. It uses a throw-away read-only database, so it is safe to demonstrate.");

// ===== 13. Monitoring =====
s = content("Admin monitoring dashboard", "Features");
shot(s, "22_admin_dashboard.png", 0.5, 1.1, 5.9, "dash-screenshot");
bullets(s, ["Failed logins and blocked attacks in the last 24 hours", "Hourly chart of allowed and blocked events", "Top attacking IP addresses", "Unlock accounts and revoke sessions", "CSV export of the audit log"],
  { x: 6.7, y: 1.1, w: 2.8, h: 3.6, fontSize: 14 });
s.addNotes("OWASP 2025 lists logging and alerting failures as a top risk. The dashboard shows every attack and lets the admin respond by unlocking accounts or revoking sessions.");

// ===== 14. Student pages =====
s = content("Student experience", "Features");
shot(s, "07_register_strong_password.png", 0.5, 1.1, 4.35, "register-screenshot");
caption(s, "Registration with a live password checklist", 0.5, 3.88, 4.35);
shot(s, "19_student_profile.png", 5.15, 1.1, 4.35, "profile-screenshot");
caption(s, "Profile with signed-in devices and recent activity", 5.15, 3.88, 4.35);
s.addNotes("For students: registration shows each password rule as it is met, and the profile page lists where they are signed in and their recent account activity.");

// ===== 15. Testing results =====
pres.addSection({ title: "Testing" });
s = content("Testing results", "Testing");
table(s, [
  ["Tool", "Type of testing", "Result"],
  ["SonarQube 26.11", "Static code analysis", `Quality gate ${S.sonarqube.gate}; ${S.sonarqube.bugs} bugs, ${S.sonarqube.vulnerabilities} vulnerabilities, security rating ${S.sonarqube.security_rating}`],
  ["OWASP ZAP 2.17", "Dynamic scan while logged in", `${S.zap.high} High, ${S.zap.medium} Medium (HTTP-only demo), ${S.zap.low} Low`],
  ["Burp-style attack script", "Request tampering", `${atk.passed} of ${atk.total} attacks blocked`],
  ["pytest", "Automated tests", `${S.tests.passed} passed, ${S.tests.coverage}% code coverage`],
  ["Bandit and Semgrep", "Python security rules", `${S.bandit.high} High, ${S.bandit.medium} Medium; ${S.semgrep.findings} Semgrep findings`],
  ["pip-audit", "Dependency vulnerabilities", `${S.pip_audit.vulns} known vulnerabilities`],
], { x: 0.5, y: 1.1, w: 9.0, colW: [2.1, 2.3, 4.6], rowH: 0.44 });
txt(s, "The one ZAP Medium (\"HTTP Only Site\") is expected because the demo runs on local HTTP; in production the app runs behind HTTPS.",
  { x: 0.5, y: 4.62, w: 9.0, h: 0.45, fontSize: 12, color: C.accent4 });
s.addNotes("SonarQube passed with zero vulnerabilities. ZAP found no high-risk issues; the one Medium is only because the demo runs on HTTP. The attack script blocked " + atk.passed + " of " + atk.total + " attacks, and all " + S.tests.passed + " tests pass.");

// ===== 16. Issues found =====
s = content("Issues found during testing, and fixes", "Testing");
table(s, [
  ["Found by", "Issue", "Fix"],
  ["pip-audit", "2 known vulnerabilities in the dnspython dependency", "Upgraded Python 3.9 to 3.12"],
  ["Attack script", "Server header showed Werkzeug and Python versions", "Switched to the Waitress server"],
  ["Code review", "A copied cookie still worked after logout", "Server-side session registry"],
  ["Bandit", "Dynamically built UPDATE statement", "Rewritten as static SQL"],
  ["OWASP ZAP", "High SQL-injection alert on a demo form", "Investigated: false positive; demo inputs changed"],
  ["OWASP ZAP", "Global rate limit blocked users on a shared network", "Per-endpoint limits instead"],
], { x: 0.5, y: 1.15, w: 9.0, colW: [1.7, 4.0, 3.3], rowH: 0.52 });
s.addNotes("Testing found real problems, and we fixed each one. For example, pip-audit found two vulnerabilities in a library, and ZAP raised a SQL-injection alert that we replayed and proved was a false positive.");

// ===== 17. OWASP mapping =====
s = content("OWASP Top 10:2025 coverage", "Testing");
table(s, [
  ["Category", "How it is addressed", "Category", "How it is addressed"],
  ["A01 Broken Access Control", "No IDs in URLs; admin role; CSRF", "A06 Insecure Design", "Lockout, rate limits, re-login for password change"],
  ["A02 Security Misconfiguration", "CSP and 9 headers; debug off", "A07 Authentication Failures", "NIST 2025 policy; breach check; lockout"],
  ["A03 Supply Chain Failures", "pip-audit: 0 known vulnerabilities", "A08 Integrity Failures", "Signed, server-side sessions"],
  ["A04 Cryptographic Failures", "Argon2id with random salts", "A09 Logging and Alerting", "Audit log and dashboard"],
  ["A05 Injection", "Static parameterised SQL; escaping", "A10 Exceptional Conditions", "Generic errors; details in logs"],
], { x: 0.5, y: 1.15, w: 9.0, colW: [2.05, 2.45, 2.05, 2.45], rowH: 0.62, fontSize: 11 });
s.addNotes("All ten categories of the OWASP Top 10 2025 are covered. A03 and A10 are new in the 2025 list.");

// ===== 18. Demo =====
pres.addSection({ title: "Close" });
s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Close" });
s.addText("Live demonstration", { placeholder: "title" });
s.addText("Security Lab  |  Login attacks  |  Breach check  |  Monitoring dashboard", { placeholder: "body" });
s.addNotes("Switch to the browser now and follow the demo guide: Security Lab SQL injection, the real login page, the breach check on registration, then the admin dashboard.");

// ===== 19. Conclusion =====
s = content("Conclusion and future work", "Close");
txt(s, "Conclusion", { x: 0.5, y: 1.15, w: 4.3, h: 0.35, fontSize: 17, bold: true, color: C.accent1 });
bullets(s, ["Every requirement in the brief is implemented", "Aligned with OWASP Top 10:2025 and NIST SP 800-63B-4", `Verified by SonarQube, OWASP ZAP, an attack script and ${S.tests.passed} tests`, "Issues found in testing were fixed and re-verified"],
  { x: 0.5, y: 1.6, w: 4.3, h: 3.3, fontSize: 15 });
txt(s, "Future work", { x: 5.2, y: 1.15, w: 4.3, h: 0.35, fontSize: 17, bold: true, color: C.accent1 });
bullets(s, ["Two-factor authentication (OTP app or passkeys)", "Email verification and password reset", "Deployment behind HTTPS", "PostgreSQL and Redis for more users", "Automatic scans on every code change"],
  { x: 5.2, y: 1.6, w: 4.3, h: 3.3, fontSize: 15 });
s.addNotes("To conclude: every requirement is delivered and the security is backed by test results. Next steps would be two-factor authentication, email verification and HTTPS deployment.");

// ===== 20. Thank you =====
s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Close" });
s.addText("Thank you", { placeholder: "title" });
s.addText(TEAM.members.map((m) => m.name).join("   |   "), { placeholder: "body" });
s.addNotes("Thank you. We are happy to take questions.");

(async () => {
  const out = path.join(ROOT, "docs", "Secure_Student_Portal_Presentation.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("Wrote", out);
})();
