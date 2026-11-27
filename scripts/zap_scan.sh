#!/usr/bin/env bash
# OWASP ZAP authenticated DAST scan via the Automation Framework.
# Needs: app running on :5050, ZAP installed, Java 17+.
#   ZAP_HOME=~/capstone-tools/zap/ZAP_2.17.0 JAVA_HOME=... scripts/zap_scan.sh
set -euo pipefail
cd "$(dirname "$0")/.."
ZAP_HOME="${ZAP_HOME:-$HOME/capstone-tools/zap/ZAP_2.17.0}"
TARGET="${TARGET:-http://127.0.0.1:5050}"   # use a separate scan instance to keep demo data clean
export TARGET
# Create the throw-away scan account (ignored if it already exists).
.venv312/bin/python - <<'PY'
import re, requests
import os
s = requests.Session(); b = os.environ.get("TARGET", "http://127.0.0.1:5050")
t = re.search(r'name="csrf_token" value="([^"]+)"', s.get(b + "/register").text).group(1)
s.post(b + "/register", data=dict(csrf_token=t, full_name="Zap Scanner", email="zapscan@college.edu",
       roll_number="ZAPSCAN001", branch="CSE", semester="4", gender="Other", phone="",
       password="zap scanner passphrase 2026", confirm_password="zap scanner passphrase 2026"))
PY
sed -e "s|reportDir: .*|reportDir: $PWD/security-reports|" -e "s|http://127.0.0.1:5050|$TARGET|g" zap/zap-plan.yaml > /tmp/zap-plan.yaml
"$ZAP_HOME/zap.sh" -cmd -config start.checkForUpdates=false -autorun /tmp/zap-plan.yaml
