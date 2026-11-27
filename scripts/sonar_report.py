"""Pull SonarQube results into security-reports/sonarqube-report.md.
Token is read from ~/capstone-tools/sonar-token.txt (never committed)."""
import base64, json, time, urllib.request
from datetime import datetime
from pathlib import Path

HOST = "http://127.0.0.1:9000"
TOKEN = (Path.home() / "capstone-tools" / "sonar-token.txt").read_text().strip()
AUTH = {"Authorization": "Basic " + base64.b64encode(f"{TOKEN}:".encode()).decode()}


def get(path):
    req = urllib.request.Request(HOST + path, headers=AUTH)
    with urllib.request.urlopen(req, timeout=20) as r:  # nosec B310 - local SonarQube
        return json.load(r)


for _ in range(30):  # wait for background analysis task to finish
    if not get("/api/ce/component?component=secure-student-portal").get("queue"):
        break
    time.sleep(2)
gate = get("/api/qualitygates/project_status?projectKey=secure-student-portal")["projectStatus"]["status"]
keys = "bugs,vulnerabilities,security_hotspots,code_smells,coverage,duplicated_lines_density,ncloc,security_rating,reliability_rating,sqale_rating"
measures = get(f"/api/measures/component?component=secure-student-portal&metricKeys={keys}")["component"]["measures"]
issues = get("/api/issues/search?componentKeys=secure-student-portal&resolved=false&ps=100")["issues"]
hotspots = get("/api/hotspots/search?project=secure-student-portal&ps=100").get("hotspots", [])
R = {"1.0": "A", "2.0": "B", "3.0": "C", "4.0": "D", "5.0": "E"}
out = ["# SonarQube Analysis Report", "",
       f"Server: SonarQube Community Build 26.11 (local) · Scanner 8.5 · {datetime.now():%Y-%m-%d %H:%M}", "",
       f"**Quality Gate: {'PASSED' if gate == 'OK' else gate}**", "", "| Metric | Value |", "|---|---|"]
for m in sorted(measures, key=lambda m: m["metric"]):
    v = m.get("value")
    out.append(f"| {m['metric']} | {R.get(v, v) if m['metric'].endswith('rating') else v} |")
out += ["", f"Open issues: {len(issues)}"]
out += [f"- {i.get('severity')} {i['rule']} {i['component'].split(':')[-1]}:{i.get('line')} {i['message']}" for i in issues]
out += ["", f"Security hotspots to review: {len(hotspots)}"]
out += [f"- {h['vulnerabilityProbability']} {h['securityCategory']} {h['component'].split(':')[-1]}:{h.get('line')} {h['message']}" for h in hotspots]
Path("security-reports/sonarqube-report.md").write_text("\n".join(out) + "\n")
print("\n".join(out[:20]))
