from pathlib import Path
from .env_runner import make_venv, install_requirements, run_pytest, run_bandit, run_mypy
from .parsers import parse_pytest_json, parse_bandit_json, parse_mypy_text
from .explain import explain_failure, suggest_fix
import html, datetime

def analyze_project(workdir: Path, report_path: Path, update=lambda s: None):
    update("Creating virtual environment…")
    venv = make_venv(workdir)

    update("Installing requirements…")
    install_requirements(venv, workdir)

    update("Running Pytest…")
    py_res = run_pytest(venv, workdir)

    update("Running Bandit (security scan)…")
    bd_res = run_bandit(venv, workdir)

    update("Running Mypy (type checks)…")
    my_res = run_mypy(venv, workdir)

    update("Generating report…")
    pytest_data = parse_pytest_json(workdir)
    bandit_data = parse_bandit_json(bd_res["out"])
    mypy_data = parse_mypy_text((my_res.get("out") or "") + "\n" + (my_res.get("err") or ""))

    # Build cards
    failure_cards = []
    for f in pytest_data["failures"]:
        e = explain_failure(f)
        failure_cards.append({
            **f, **e
        })

    static_cards = []
    for it in bandit_data:
        static_cards.append({
            "title": f"[Bandit {it['test_id']}] {it['issue']}",
            "file": it["file"], "line": it["line"],
            **suggest_fix({"issue": it["issue"], "test_id": it["test_id"]})
        })
    for it in mypy_data:
        static_cards.append({
            "title": f"[mypy] {it['msg']}",
            "file": it["file"], "line": it["line"],
            **suggest_fix({"msg": it["msg"]})
        })

    report_path.write_text(
        render_html(workdir.name, failure_cards, static_cards),
        encoding="utf-8"
    )
    return {"ok": True, "report": str(report_path)}


def render_html(project_name, failures, static_issues):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def section(title, body):
        return f"<section class='section'><h3>{html.escape(title)}</h3>{body}</section>"

    # runtime section
    fail_html = "".join([
        f"""
        <div class='card error'>
          <b>{html.escape(card['title'])}</b><br>
          <p>{html.escape(card.get('clue',''))}</p>
        </div>
        """ for card in failures
    ]) or "<div class='card clean'>✅ No runtime failures detected.</div>"

    # static section
    static_html = "".join([
        f"""
        <div class='card warn'>
          <b>{html.escape(card['title'])}</b><br>
          <p>{html.escape(card['patch_hint'])}</p>
          <small>{html.escape(str(card.get('file','')))}:{html.escape(str(card.get('line','')))}</small>
        </div>
        """ for card in static_issues
    ]) or "<div class='card clean'>✅ No static issues detected.</div>"

    # 🔁 Scan another + ⬇️ Save buttons
    buttons_html = """
    <div style="display:flex; gap:12px; align-items:center;">
      <a href="/" class="btn-neon" style="padding:10px 16px; text-decoration:none; border-radius:10px;">🔁 Scan another</a>
      <a href="#" onclick="window.print(); return false;" class="btn-neon" style="padding:10px 16px; text-decoration:none; border-radius:10px;">⬇️ Save/Print report</a>
    </div>
    """

    return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>BugSmith Report</title>
  <link rel="stylesheet" href="/static/style.css">
</head>
<body>
  <div style="max-width:1100px;margin:20px auto;padding:18px;">
    <div style="display:flex; justify-content:space-between; align-items:center; gap:12px;">
      <h2 class="neon">🐞 BugSmith Report — {html.escape(project_name)}</h2>
      {buttons_html}
    </div>

    <small>Generated {html.escape(ts)}</small>

    {section("Runtime Failures", fail_html)}
    {section("Static Issues", static_html)}
  </div>
</body>
</html>"""
