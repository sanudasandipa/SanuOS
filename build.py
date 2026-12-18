"""Build a live ISO on a disposable Debian 13 amd64 VM. Run as root there only."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

VERSION = "0.1.0"
IMAGE_NAME = f"SanuOS-Developer-{VERSION}-amd64.iso"

BASE = Path(__file__).resolve().parent
CONFIG = ["lb", "config", "--distribution", "trixie", "--architecture", "amd64",
          "--binary-image", "iso-hybrid", "--debian-installer", "none",
          "--archive-areas", "main", "--iso-application", "SanuOS Developer Live",
          "--iso-volume", "SANUOS_01", "--iso-publisher", "SanuOS personal project",
          "--bootappend-live", "boot=live components hostname=sanuos locales=en_US.UTF-8 "
                               "keyboard-layouts=us timezone=Asia/Colombo"]


def stage(config):
    pkg = config / "package-lists/sanuos.list.chroot"
    pkg.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BASE / "image/packages.txt", pkg)
    tree = config / "includes.chroot"
    app = tree / "opt/sanuos"
    app.mkdir(parents=True, exist_ok=True)
    for name in ("pulse.py", "worker.py", "runner.py", "info.py"):
        shutil.copyfile(BASE / "app" / name, app / name)
    apps = tree / "usr/share/applications"
    apps.mkdir(parents=True, exist_ok=True)
    for entry, name in (("pulse.desktop", "sanuos-pulse.desktop"),
                        ("info.desktop", "sanuos-info.desktop")):
        shutil.copyfile(BASE / "image" / entry, apps / name)
    wallpaper = tree / "usr/share/wallpapers/SanuOS"
    wallpaper.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BASE / "image/wallpaper.svg", wallpaper / "wallpaper.svg")
    first_login = tree / "usr/libexec/sanuos-first-login"
    first_login.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BASE / "image/first-login.sh", first_login)
    first_login.chmod(0o755)
    autostart = tree / "etc/xdg/autostart"
    autostart.mkdir(parents=True, exist_ok=True)
    (autostart / "sanuos-defaults.desktop").write_text(
        "[Desktop Entry]\nType=Application\nName=SanuOS first-login defaults\n"
        "Exec=/usr/libexec/sanuos-first-login\nX-KDE-autostart-after=panel\n"
        "X-GNOME-Autostart-enabled=true\n", encoding="utf-8")
    # Enable the CPU controller for user scopes inside this live image.
    dropin = tree / "etc/systemd/system/user@.service.d"
    dropin.mkdir(parents=True, exist_ok=True)
    (dropin / "60-sanuos.conf").write_text("[Service]\nDelegate=cpu memory pids\n")
    (tree / "etc/sanuos-release").write_text("SanuOS Developer Edition 0.1.0 / Debian 13 / amd64\n")


def main():
    if sys.platform != "linux" or os.geteuid() != 0:
        sys.exit("Use sudo python3 build.py in a disposable Debian 13 amd64 VM.")
    osinfo = platform.freedesktop_os_release()
    if (osinfo["ID"], osinfo["VERSION_ID"], platform.machine()) != ("debian", "13", "x86_64"):
        sys.exit("This recipe targets Debian 13 amd64.")
    if not shutil.which("lb"):
        sys.exit("Install live-build first.")
    output = BASE / "dist"
    output.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="sanuos-", dir="/var/tmp"))
    print(f"Build directory: {work}", flush=True)
    subprocess.run(CONFIG, check=True, cwd=work)
    stage(work / "config")
    subprocess.run(["lb", "build"], check=True, cwd=work)
    built_iso, = work.glob("*.iso")
    iso = output / IMAGE_NAME
    shutil.copy2(built_iso, iso)
    with iso.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    (output / "SHA256SUMS").write_text(f"{digest}  {iso.name}\n", encoding="utf-8")
    manifest = {
        "name": "SanuOS Developer Edition", "version": VERSION,
        "distribution": "Debian 13 (trixie)", "architecture": "amd64",
        "desktop": "KDE Plasma 6", "image": iso.name, "sha256": digest,
        "built_at_utc": datetime.now(timezone.utc).isoformat(),
        "builder": platform.platform(), "live_build": subprocess.check_output(
            ["lb", "--version"], text=True).strip(),
        "build_directory": str(work), "source_revision": "unavailable (no Git repository)",
    }
    (output / "build-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Image: {iso}\nSHA-256: {digest}")


if __name__ == "__main__":
    main()
