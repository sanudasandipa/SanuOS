"""Run on a disposable Debian 13 amd64 builder as an ordinary sudo user."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

import build

ROOT = Path(__file__).resolve().parent


def verify_files(directory):
    manifest = json.loads((directory / "build-manifest.json").read_text(encoding="utf-8"))
    image = directory / build.IMAGE_NAME
    with image.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if not image.stat().st_size or (directory / "SHA256SUMS").read_text().splitlines() != [
            f"{digest}  {image.name}"]:
        raise ValueError("Image is empty or checksum does not match")
    if (manifest["image"], manifest["sha256"], manifest["iso_bytes"]) != (
            image.name, digest, image.stat().st_size):
        raise ValueError("Image and build manifest disagree")
    return image


def inspect_layout(listing, catalog):
    paths = {line.strip().strip("'").lstrip("/") for line in listing.splitlines()}
    for stem in ("filesystem.squashfs", "vmlinuz", "initrd.img"):
        if not any(re.fullmatch(r"live/" + re.escape(stem) + r"(-[^/]+)?", p) for p in paths):
            raise ValueError(f"Missing live/{stem}")
    modes = set(re.findall(r"El Torito boot img\s*:\s*\d+\s+(BIOS|UEFI)\s+y\b", catalog))
    if not modes:
        raise ValueError("No bootable BIOS or UEFI catalog entry")
    return sorted(modes)


def main():
    if sys.platform != "linux" or os.geteuid() == 0:
        sys.exit("Run python3 phase4.py as an ordinary user in a Debian 13 amd64 VM.")
    system = platform.freedesktop_os_release()
    if (system["ID"], system["VERSION_ID"], platform.machine()) != ("debian", "13", "x86_64"):
        sys.exit("This builder requires Debian 13 amd64.")
    tools = ["sudo", "xvfb-run", "xauth", "xorriso", "lb", "debootstrap", "mksquashfs", "node"]
    path = os.defpath + ":/usr/sbin:/sbin:" + os.environ.get("PATH", "")
    missing = [name for name in tools if not shutil.which(name, path=path)]
    if missing:
        sys.exit("Missing tools: " + ", ".join(missing) + ". See NEXT_STEPS.md")
    if subprocess.run(["/usr/bin/python3", "-c", "import PyQt6.QtWidgets"]).returncode:
        sys.exit("Run sudo apt install python3-pyqt6 in the builder VM.")
    print("Free space in /var/tmp (GiB):", round(shutil.disk_usage("/var/tmp").free / 2**30, 1))
    if (ROOT / "dist").exists():
        sys.exit("Use a clean project copy. A dist directory already exists.")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log = ROOT / f"phase4-{stamp}.log"
    report = ROOT / f"phase4-report-{stamp}.json"
    data = {"boot_test": "pending", "live_session": "pending", "version": build.VERSION, "log": log.name}
    def execute(stage, cmd):
        print(stage, flush=True)
        data[stage] = "failed"
        with log.open("a", encoding="utf-8") as out:
            out.write(f"\n-- {stage} --\n")
            out.flush()
            with subprocess.Popen(cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, errors="replace") as process:
                for line in process.stdout:
                    print(line, end="", flush=True)
                    out.write(line)
                if process.wait():
                    raise subprocess.CalledProcessError(process.returncode, cmd)
        data[stage] = "passed"
    try:
        execute("unit_tests", ["xvfb-run", "-a", "/usr/bin/python3", "-m",
                               "unittest", "discover", "-s", "tests", "-v"])
        execute("panel_model", ["node", "tests/layout.cjs"])
        for tool in ("home", "info", "pulse", "workspace"):
            execute("qt_" + tool, ["xvfb-run", "-a", "/usr/bin/python3", f"app/{tool}.py",
                                   "--smoke", "--capture"])
        execute("start_syntax", ["/bin/sh", "-n", "start.sh"])
        execute("shell_syntax", ["/bin/sh", "-n", "image/first-login.sh"])
        execute("build", ["sudo", "/usr/bin/python3", "-u", "build.py"])
        image = verify_files(ROOT / "dist")
        data["digest_and_manifest"] = "passed"
        def query(*args):
            return subprocess.check_output(["xorriso", "-indev", str(image), *args],
                                           text=True, env={**os.environ, "LC_ALL": "C"})
        listing = query("-find", "/live", "-type", "f", "-exec", "echo", "--")
        catalog = query("-report_el_torito", "plain")
        with log.open("a", encoding="utf-8") as out:
            out.write(listing + "\n" + catalog)
        data["catalog_entries"] = inspect_layout(listing, catalog)
        data["layout"] = "passed"
        print("ISO structure checked. Test the desktop in a separate VM.")
    except Exception as error:
        data["error"] = str(error)
        raise
    finally:
        report.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print("Report:", report)


if __name__ == "__main__":
    main()
