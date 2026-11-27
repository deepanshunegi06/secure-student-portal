#!/usr/bin/env bash
# Runs every automated security check and writes results to security-reports/.
# Usage: scripts/run_security_checks.sh            (unit tests + SAST + dependency audit)
#        scripts/run_security_checks.sh --live     (also attack simulation; app must be running on :5050)
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv312/bin
mkdir -p security-reports

echo "== 1. Unit / security test suite (pytest + coverage)"
$PY/pytest --cov=app --cov-report=term --cov-report=xml:coverage.xml | tee security-reports/pytest-report.txt

echo "== 2. Bandit (Python SAST)"
$PY/bandit -r app -q -f txt -o security-reports/bandit-report.txt || true
grep -A4 "Total issues (by severity)" security-reports/bandit-report.txt

echo "== 3. Semgrep (OWASP Top 10, Flask, secrets rules)"
$PY/semgrep scan --config p/python --config p/flask --config p/owasp-top-ten --config p/secrets \
  --metrics=off --text --output security-reports/semgrep-report.txt app 2> /tmp/semgrep-stderr.txt || true
grep -E "^Ran [0-9]+ rules" /tmp/semgrep-stderr.txt >> security-reports/semgrep-report.txt || true
tail -2 security-reports/semgrep-report.txt

echo "== 4. pip-audit (known CVEs in dependencies)"
$PY/pip-audit -r requirements.txt | tee security-reports/pip-audit-report.txt

if [[ "${1:-}" == "--live" ]]; then
  echo "== 5. Live attack simulation (Burp-style tampering, automated)"
  $PY/python scripts/attack_simulation.py --base "${BASE:-http://127.0.0.1:5050}" \
    --report security-reports/attack-simulation-report.md
fi
$PY/python scripts/build_summary.py > /dev/null
echo "Done. Reports are in security-reports/ (summary.json updated)"
