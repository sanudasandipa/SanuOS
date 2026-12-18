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

VERSION = "0.3.0"
IMAGE_NAME = f"SanuOS-Developer-{VERSION}-amd64.iso"

BASE = Path(__file__).resolve().parent
CONFIG = ["lb", "config", "--distribution", "trixie", "--architecture", "amd64",
          "--chroot-squashfs-compression-type", "zstd",
          "--chroot-squashfs-compression-level", "5",
          "--binary-image", "iso-hybrid", "--debian-installer", "none",
          "--archive-areas", "main", "--iso-application", "SanuOS Developer Live",
          "--iso-volume", "SANUOS_03", "--iso-publisher", "SanuOS personal project",
          "--bootappend-live", "boot=live components hostname=sanuos locales=en_US.UTF-8 "
                               "keyboard-layouts=us timezone=Asia/Colombo"]


def stage(config):
    pkg = config / "package-lists/sanuos.list.chroot"
    pkg.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BASE / "image/packages.txt", pkg)
    tree = config / "includes.chroot"
    app = tree / "opt/sanuos"
    app.mkdir(parents=True, exist_ok=True)
    for name in ("pulse.py", "worker.py", "runner.py", "info.py", "verify_live.py", "home.py", "home_model.py",
                 "metrics.py", "ui.py", "qt.py", "session.py"):
        shutil.copyfile(BASE / "app" / name, app / name)
    apps = tree / "usr/share/applications"
    apps.mkdir(parents=True, exist_ok=True)
    for entry, name in (("pulse.desktop", "sanuos-pulse.desktop"),
                        ("info.desktop", "sanuos-info.desktop"),
                        ("home.desktop", "sanuos-home.desktop")):
        shutil.copyfile(BASE / "image" / entry, apps / name)
    wallpaper = tree / "usr/share/wallpapers/SanuOS"
    wallpaper.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BASE / "image/wallpaper.svg", wallpaper / "wallpaper.svg")
    shutil.copyfile(BASE / "image/Afterglow.png", wallpaper / "Afterglow.png")
    shutil.copyfile(BASE / "image/layout.js", app / "layout.js")
    icons = tree / "usr/share/icons/hicolor/scalable/apps"
    icons.mkdir(parents=True, exist_ok=True)
    for name in ("home", "info", "pulse"):
        filename = f"sanuos-{name}.svg"
        shutil.copyfile(BASE / "image" / filename, icons / filename)
    splash = tree / "usr/share/plasma/look-and-feel/org.sanuos.afterglow"
    (splash / "contents/splash").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BASE / "image/metadata.json", splash / "metadata.json")
    shutil.copyfile(BASE / "image/Splash.qml", splash / "contents/splash/Splash.qml")

    # Use upstream login and lock code. Supply only the theme and wallpaper.
    picture = "/usr/share/wallpapers/SanuOS/Afterglow.png"
    defaults = {
        "etc/xdg/ksplashrc": "[KSplash]\nEngine=KSplashQML\nTheme=org.sanuos.afterglow\n",
        "etc/xdg/kscreenlockerrc": ("[Greeter][Wallpaper][org.kde.image][General]\n"
                                     f"Image=file://{picture}\n"),
        "etc/sddm.conf.d/75-sanuos.conf": "[Theme]\nCurrent=breeze\n",
        "usr/share/sddm/themes/breeze/theme.conf.user": (
            f"[General]\nbackground={picture}\ntype=image\n"
            "logo=/usr/share/icons/hicolor/scalable/apps/sanuos-home.svg\n"),
    }
    for path, content in defaults.items():
        target = tree / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8", newline="\n")
    first_login = tree / "usr/libexec/sanuos-first-login"
    first_login.parent.mkdir(parents=True, exist_ok=True)
    first_login.write_text((BASE / "image/first-login.sh").read_text(encoding="utf-8"),
                           encoding="utf-8", newline="\n")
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
    (tree / "etc/sanuos-release").write_text(f"SanuOS Developer Edition {VERSION} / Debian 13 / amd64\n")


def main():
    if sys.platform != "linux" or os.geteuid() != 0:
        sys.exit("Use sudo python3 build.py in a disposable Debian 13 amd64 VM.")
    osinfo = platform.freedesktop_os_release()
    if (osinfo["ID"], osinfo["VERSION_ID"], platform.machine()) != ("debian", "13", "x86_64"):
        sys.exit("This recipe targets Debian 13 amd64.")
    missing = [name for name in ("lb", "debootstrap", "xorriso", "mksquashfs",
                                  "dpkg-query") if not shutil.which(name)]
    if missing:
        sys.exit("Missing build commands: " + ", ".join(missing))
    lb_version = subprocess.check_output(
        ["dpkg-query", "-W", "-f=${Version}", "live-build"], text=True).strip()
    output = BASE / "dist"
    if output.is_symlink() or (output.exists() and any(output.iterdir())):
        sys.exit("Keep the previous dist directory as a backup. Build from a clean copy.")
    output.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="sanuos-", dir="/var/tmp"))
    print(f"Build directory: {work}", flush=True)
    subprocess.run(CONFIG, check=True, cwd=work)
    stage(work / "config")
    subprocess.run(["lb", "build"], check=True, cwd=work)
    images = [item for item in work.glob("*.iso") if item.is_file() and item.stat().st_size]
    if len(images) != 1:
        sys.exit(f"Expected one ISO, found {len(images)}. Inspect {work}")
    built_iso = images[0]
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
        "builder": platform.platform(), "live_build": lb_version,
        "build_directory": str(work), "iso_bytes": iso.stat().st_size,
        "requested_packages": (BASE / "image/packages.txt").read_text().splitlines(),
        "input_sha256": {
            path.relative_to(BASE).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in [BASE / "build.py", *sorted((BASE / "app").glob("*.py")),
                         *sorted((BASE / "image").glob("*"))] if path.is_file()
        },
    }
    (output / "build-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Image: {iso}\nSHA-256: {digest}")


if __name__ == "__main__":
    main()
