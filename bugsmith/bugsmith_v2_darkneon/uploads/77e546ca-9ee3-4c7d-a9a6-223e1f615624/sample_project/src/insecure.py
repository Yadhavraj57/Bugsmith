import subprocess

def list_all():
    # Intentional security issue for Bandit: shell=True
    subprocess.call("dir" if __import__("os").name == "nt" else "ls -la *", shell=True)
