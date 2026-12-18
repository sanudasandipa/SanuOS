"""Launch one read-only scan in a separate process."""
import json
from pathlib import Path
import subprocess
import sys


def command(folder, quiet, linux):
    mode = ("quota" if linux else "paced") if quiet else "normal"
    prefix = ["systemd-run", "--user", "--scope", "--quiet",
              "--property=CPUQuota=25%", "--"] if mode == "quota" else []
    args = [sys.executable, "-I", str(Path(__file__).with_name("worker.py")), "--mode", mode]
    if folder:
        args += ["--folder", str(folder)]
    return prefix + args


def run(folder, quiet):
    result = subprocess.run(command(folder, quiet, sys.platform == "linux"),
                            capture_output=True, encoding="utf-8", errors="replace",
                            timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"Worker exited with code {result.returncode}")
    return json.loads(result.stdout)
