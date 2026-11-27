#!/usr/bin/env bash
# One-shot full verification against a SEPARATE scan instance (port 5051,
# instance/scan.db) so the demo database stays clean.
#   scripts/full_verification.sh     (~6-8 minutes; run in the background)
set -uo pipefail
cd "$(dirname "$0")/.."
PY=.venv312/bin
export JAVA_HOME="${JAVA_HOME:-$(echo ~/capstone-tools/jdk21/*/Contents/Home)}"
rm -f instance/scan.db
DATABASE_PATH="$PWD/instance/scan.db" PORT=5051 $PY/python run.py > logs/scan-instance.log 2>&1 &
SCAN_PID=$!
trap 'kill $SCAN_PID 2>/dev/null' EXIT
for i in $(seq 1 30); do curl -sf http://127.0.0.1:5051/health >/dev/null && break; sleep 1; done
echo "[1/4] tests, Bandit, Semgrep, pip-audit, attack simulation"
BASE=http://127.0.0.1:5051 scripts/run_security_checks.sh --live
echo "[2/4] OWASP ZAP"
TARGET=http://127.0.0.1:5051 JAVA_HOME="$(echo ~/capstone-tools/jdk/*/Contents/Home)" scripts/zap_scan.sh > logs/zap.log 2>&1 \
  && echo "ZAP ok" || echo "ZAP failed (see logs/zap.log)"
echo "[3/4] SonarQube"
if curl -sf http://127.0.0.1:9000/api/system/status | grep -q UP && [ -f ~/capstone-tools/sonar-token.txt ]; then
  ~/capstone-tools/scanner/sonar-scanner-*/bin/sonar-scanner -Dsonar.host.url=http://127.0.0.1:9000 \
    -Dsonar.token="$(cat ~/capstone-tools/sonar-token.txt)" > logs/sonar.log 2>&1 && $PY/python scripts/sonar_report.py | head -20 || echo "Sonar failed"
else
  echo "SonarQube server not running - skipped"
fi
echo "[4/4] summary"
$PY/python scripts/build_summary.py | tail -3
echo "VERIFICATION COMPLETE"
