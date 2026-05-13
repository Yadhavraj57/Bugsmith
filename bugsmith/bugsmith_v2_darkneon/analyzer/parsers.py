import json, re
from pathlib import Path

def parse_pytest_json(workdir: Path):
    rpt = workdir / ".report.json"
    if not rpt.exists():
        return {"failures": [], "summary": {}}
    data = json.loads(rpt.read_text(encoding="utf-8"))
    failures = []
    for t in data.get("tests", []):
        if t.get("outcome") == "failed":
            failures.append({
                "nodeid": t.get("nodeid"),
                "call_longrepr": t.get("call", {}).get("longrepr", ""),
                "file": t.get("nodeid", "").split("::")[0],
            })
    return {"failures": failures, "summary": data.get("summary", {})}

def parse_bandit_json(raw):
    try:
        data = json.loads(raw)
    except Exception:
        return []
    issues = []
    for obj in data.get("results", []):
        issues.append({
            "file": obj.get("filename"),
            "line": obj.get("line_number"),
            "test_id": obj.get("test_id"),
            "issue": obj.get("issue_text"),
            "severity": obj.get("issue_severity"),
            "confidence": obj.get("issue_confidence"),
            "code": obj.get("code"),
        })
    return issues

def parse_mypy_text(raw):
    issues = []
    for line in raw.splitlines():
        m = re.match(r"(.+?):(\d+): (error|note): (.+)", line.strip())
        if m:
            issues.append({"file": m.group(1), "line": int(m.group(2)), "kind": m.group(3), "msg": m.group(4)})
    return issues
