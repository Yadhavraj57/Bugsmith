import subprocess, os
from pathlib import Path
from venv import EnvBuilder

def run(cmd, cwd, env=None, timeout=600):
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    return {"code": p.returncode, "out": p.stdout, "err": p.stderr}

def make_venv(workdir: Path) -> dict:
    venv_dir = workdir / ".bugsmith-venv"
    EnvBuilder(with_pip=True, clear=True).create(venv_dir)
    python = venv_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    pip = venv_dir / ("Scripts/pip.exe" if os.name == "nt" else "bin/pip")
    env = os.environ.copy()
    env["VIRTUAL_ENV"] = str(venv_dir)
    env["PATH"] = f"{python.parent}{os.pathsep}{env['PATH']}"
    return {"venv": venv_dir, "python": str(python), "pip": str(pip), "env": env}

def install_requirements(venv, workdir: Path) -> dict:
    req = workdir / "requirements.txt"
    if req.exists():
        return run([venv["pip"], "install", "-r", str(req)], cwd=workdir, env=venv["env"], timeout=900)
    return {"code": 0, "out": "No requirements.txt", "err": ""}

def run_pytest(venv, workdir: Path) -> dict:
    run([venv["pip"], "install", "pytest", "pytest-json-report"], cwd=workdir, env=venv["env"])
    return run([venv["python"], "-m", "pytest", "--maxfail=1", "--json-report"], cwd=workdir, env=venv["env"])

def run_bandit(venv, workdir: Path) -> dict:
    run([venv["pip"], "install", "bandit"], cwd=workdir, env=venv["env"])
    return run([venv["python"], "-m", "bandit", "-r", ".", "-f", "json"], cwd=workdir, env=venv["env"])

def run_mypy(venv, workdir: Path) -> dict:
    run([venv["pip"], "install", "mypy"], cwd=workdir, env=venv["env"])
    return run([venv["python"], "-m", "mypy", "."], cwd=workdir, env=venv["env"])
