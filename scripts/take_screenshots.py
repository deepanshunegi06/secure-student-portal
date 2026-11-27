"""Capture high-resolution screenshots of every page for the report & slides.

    python scripts/take_screenshots.py      (demo server must be running on :5050)

Credentials are read from instance/demo-credentials.txt (local demo accounts).
"""
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:5050"

creds = {}
for line in (ROOT / "instance" / "demo-credentials.txt").read_text().splitlines()[1:]:
    m = re.match(r"(\w+)\s+(\S+)\s+(.+)", line)
    if m:
        creds[m.group(2)] = m.group(3).strip()


def shot(page, name, full=False, clip=None):
    page.wait_for_timeout(350)
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=full, clip=clip)
    print("saved", name)


def login(page, email):
    page.goto(BASE + "/login")
    page.fill("input[name=identifier]", email)
    page.fill("input[name=password]", creds[email])
    page.click("button[type=submit]")
    page.wait_for_load_state("networkidle")


def logout(page):
    page.click("form[action='/logout'] button")
    page.wait_for_load_state("networkidle")


with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
    page = ctx.new_page()

    page.goto(BASE + "/")
    shot(page, "01_home_hero")
    page.evaluate("window.scrollTo(0, 760)")
    shot(page, "02_home_owasp")
    page.evaluate("window.scrollTo(0, 1250)")
    shot(page, "03_home_pipeline")

    page.goto(BASE + "/login")
    shot(page, "04_login")
    page.fill("input[name=identifier]", "' OR '1'='1")
    page.fill("input[name=password]", "' OR '1'='1")
    page.click("button[type=submit]")
    page.wait_for_load_state("networkidle")
    shot(page, "05_login_sqli_blocked")

    page.goto(BASE + "/register")
    page.fill("input[name=full_name]", "Priya Sharma")
    page.fill("input[name=email]", "priya.sharma@college.edu")
    page.fill("input[name=password]", "Password123!")
    page.wait_for_timeout(2200)
    shot(page, "06_register_breached_password")
    page.fill("input[name=password]", "")
    page.type("input[name=password]", "orange kite piano meadow", delay=10)
    page.wait_for_timeout(2200)
    shot(page, "07_register_strong_password")

    # --- Security Lab
    page.goto(BASE + "/lab/")
    page.click("text=UNION dump passwords")
    page.wait_for_timeout(900)
    page.evaluate("window.scrollTo(0, 230)")
    shot(page, "08_lab_sqli_union")
    page.click("[data-u=\"' OR '1'='1\"]")
    page.wait_for_timeout(900)
    shot(page, "09_lab_sqli_bypass")

    page.goto(BASE + "/lab/#hash")
    page.click("[data-run=hash]")
    page.wait_for_timeout(2500)
    page.evaluate("window.scrollTo(0, 150)")
    shot(page, "10_lab_hashing")

    page.goto(BASE + "/lab/#brute")
    page.click("[data-run=brute]")
    page.wait_for_timeout(3000)
    page.evaluate("window.scrollTo(0, 260)")
    shot(page, "11_lab_bruteforce")

    page.goto(BASE + "/lab/#validate")
    page.click("text=semester = 1 OR 1=1")
    page.wait_for_timeout(800)
    shot(page, "12_lab_validation")

    page.goto(BASE + "/lab/#xss")
    page.click("[data-run=xss]")
    page.wait_for_timeout(900)
    page.evaluate("window.scrollTo(0, 150)")
    shot(page, "13_lab_xss")

    page.goto(BASE + "/lab/#csrf")
    page.click("[data-csrf-demo=forged]")
    page.wait_for_timeout(600)
    page.click("[data-csrf-demo=legit]")
    page.wait_for_timeout(900)
    shot(page, "14_lab_csrf")

    page.goto(BASE + "/lab/#headers")
    page.click("[data-run=headers]")
    page.wait_for_timeout(1200)
    page.evaluate("window.scrollTo(0, 150)")
    shot(page, "15_lab_headers")

    page.goto(BASE + "/report")
    shot(page, "16_test_report")
    page.evaluate("window.scrollTo(0, 820)")
    shot(page, "17_test_report_checks")

    page.goto(BASE + "/this-page-does-not-exist")
    shot(page, "18_error_page")

    # --- Student
    login(page, "asha.verma@college.edu")
    shot(page, "19_student_profile")
    page.goto(BASE + "/profile/edit")
    shot(page, "20_edit_profile")
    page.goto(BASE + "/admin/security")
    shot(page, "21_student_denied_admin")
    logout(page)

    # --- Admin
    login(page, "admin@college.edu")
    page.goto(BASE + "/admin/security")
    shot(page, "22_admin_dashboard")
    page.evaluate("window.scrollTo(0, 640)")
    shot(page, "23_admin_tables")
    page.evaluate("window.scrollTo(0, 1250)")
    shot(page, "24_admin_audit_log")
    logout(page)

    # --- ZAP report (static file)
    page.goto((ROOT / "security-reports" / "zap-report.html").as_uri())
    shot(page, "25_zap_report")
    browser.close()
print("All screenshots in", OUT)
