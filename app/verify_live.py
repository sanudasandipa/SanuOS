"""Run as the normal desktop user from Konsole inside a booted SanuOS image."""
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

import runner


def compare(normal, quiet):
    if normal["mode"] != "normal" or quiet["mode"] != "quota":
        raise ValueError("Expected normal and Linux quota modes")
    if normal["size"] != 32 * 1024**2 or any(normal[k] != quiet[k]
            for k in ("fingerprint", "size", "packed")):
        raise ValueError("Scan inputs or results differ")
    return [{k: result[k] for k in ("mode", "elapsed", "cpu", "size", "fingerprint")}
            for result in (normal, quiet)]


def main():
    if sys.platform != "linux" or os.geteuid() == 0:
        sys.exit("Run from Konsole in the live desktop as the ordinary live user.")
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    results = {"kernel": platform.release(),
               "firmware": "UEFI" if Path("/sys/firmware/efi").is_dir() else "BIOS",
               "session": os.environ.get("XDG_SESSION_TYPE", "unknown"),
               "manual_review": ["Visible wallpaper", "Visible centered dock and top status panel",
                                 "Launch Home, Project Pulse and System Information",
                                 "Check each dock pin and watch for an unknown application error",
                                 "Pause the charts, filter processes and export both reports",
                                 "Try light and dark modes and a second login"]}
    checks = {
        "live_boot": "boot=live" in Path("/proc/cmdline").read_text().split(),
        "release": Path("/etc/sanuos-release").is_file(),
        "plasma": "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")
                  and subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "plasmashell"],
                                     stdout=subprocess.DEVNULL).returncode == 0,
        "first_login_marker": (config / "sanuos/.defaults-applied").is_file(),
        "launchers": all(Path(f"/usr/share/applications/sanuos-{app}.desktop").is_file()
                         for app in ("info", "pulse", "home")),
    }
    checks["phase3_release"] = checks["release"] and "0.3.0" in Path("/etc/sanuos-release").read_text()
    checks["wallpaper_file"] = Path("/usr/share/wallpapers/SanuOS/Afterglow.png").is_file()
    results["layout_request_sent"] = (config / "sanuos/.layout-sent").exists()
    for tool in ("home", "info", "pulse"):
        try:
            test = subprocess.run([sys.executable, f"/opt/sanuos/{tool}.py", "--smoke"],
                                  capture_output=True, text=True, timeout=20)
            checks[tool + "_qt"] = test.returncode == 0
            if test.returncode:
                results[tool + "_error"] = test.stderr[-500:]
        except (OSError, subprocess.TimeoutExpired) as exc:
            checks[tool + "_qt"] = False
            results[tool + "_error"] = str(exc)
    try:
        import metrics
        import time
        source = metrics.Sampler()
        source.sample()
        time.sleep(.4)
        snapshot = source.sample()
        checks["resources"] = all(snapshot[k] is not None for k in
                                  ("cpu", "memory", "disk", "uptime_s"))
        checks["processes"] = any(pid == os.getpid() for pid, *_ in metrics.processes())
    except Exception as exc:
        checks["resources"] = checks["processes"] = False
        results["monitor_error"] = str(exc)
    try:
        results["runs"] = compare(runner.run(None, False), runner.run(None, True))
        checks["kernel_quota_and_same_work"] = True
    except Exception as exc:
        checks["kernel_quota_and_same_work"] = False
        results["quota_error"] = str(exc)
    results["checks"] = checks
    print(json.dumps(results, indent=2))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
