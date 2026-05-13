from flask import Flask, render_template, request, redirect, url_for, send_file, jsonify
from pathlib import Path
import zipfile, uuid, threading, json, time
from analyzer.analyze import analyze_project

app = Flask(__name__)
BASE = Path(__file__).parent
UPLOADS = BASE / "uploads"
REPORTS = BASE / "reports"
PROGRESS = BASE / "progress"
for p in [UPLOADS, REPORTS, PROGRESS]:
    p.mkdir(exist_ok=True, parents=True)


def background_analysis(job_id, workdir, report_path):
    progress_file = PROGRESS / f"{job_id}.json"
    def update(step):
        progress_file.write_text(json.dumps({"step": step}), encoding="utf-8")

    try:
        update("Setting up environment…")
        time.sleep(0.5)
        update("Installing dependencies…")
        time.sleep(0.5)
        result = analyze_project(workdir, report_path, update)
        update("Complete!")
    except Exception as e:
        progress_file.write_text(json.dumps({"step": f"Error: {e}"}))


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("zipfile")
    if not file:
        return "No file", 400
    job_id = str(uuid.uuid4())
    workdir = UPLOADS / job_id
    workdir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(file, "r") as z:
        z.extractall(workdir)
    report_path = REPORTS / f"{job_id}.html"
    threading.Thread(target=background_analysis, args=(job_id, workdir, report_path), daemon=True).start()
    return redirect(url_for("loading", job_id=job_id))


@app.route("/loading/<job_id>")
def loading(job_id):
    return render_template("loading.html", job_id=job_id)


@app.route("/progress/<job_id>")
def get_progress(job_id):
    pfile = PROGRESS / f"{job_id}.json"
    if pfile.exists():
        return send_file(pfile)
    return jsonify({"step": "Starting…"})


@app.route("/report/<job_id>")
def report(job_id):
    rpt = REPORTS / f"{job_id}.html"
    if rpt.exists():
        return send_file(rpt)
    return "Report not ready", 202


if __name__ == "__main__":
    app.run(debug=True)
