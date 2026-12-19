"""Build from Windows via the user's existing SSH forward, then verify the ISO."""
from datetime import datetime
import argparse
import tempfile
from pathlib import Path
import shutil
import re
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

import build
import phase4

ROOT = Path(__file__).resolve().parent
HOST = "vboxuser@127.0.0.1"
PORT = "2222"


def source_files(root):
    for pattern in ("app/*.py", "image/*", "tests/*.py", "tests/layout.cjs"):
        for path in sorted(root.glob(pattern)):
            if path.is_file() and not path.is_symlink():
                yield path
    for name in ("build.py", "start.sh", "phase4.py", "transfer.py"):
        yield root / name


def transfer(output, tag, run=subprocess.run):
    # tag comes from the timestamp below. Validate it before interpolation.
    if not tag.isascii() or not tag.isdigit() or len(tag) != 14:
        raise ValueError("Invalid build timestamp")
    name = f"SanuOS-{build.VERSION}-{tag}"
    dest = output / name
    dest.mkdir(parents=True, exist_ok=False)
    kit = dest / "source.zip"
    with ZipFile(kit, "x", compression=ZIP_DEFLATED) as archive:
        for path in source_files(ROOT):
            archive.write(path, path.relative_to(ROOT).as_posix())
    print("Windows output:", dest, flush=True)
    print("Debian working folder: ~/" + name, flush=True)
    print("Enter the builder account password when SSH, SCP or sudo asks.", flush=True)
    run(["scp", "-P", PORT, str(kit), f"{HOST}:{name}.zip"], check=True)
    run(["ssh", "-tt", "-p", PORT, HOST,
         f"mkdir {name} && cd {name} && unzip -q ../{name}.zip && bash start.sh"], check=True)
    return retrieve(output, tag, run)


def retrieve(output, tag, run=subprocess.run):
    if not re.fullmatch(r"[0-9]{14}", tag):
        raise ValueError("Use the 14 digits after SanuOS-0.4.0-")
    name = f"SanuOS-{build.VERSION}-{tag}"
    dest = output / name
    dest.mkdir(parents=True, exist_ok=True)
    if dest.is_symlink() or dest.is_junction():
        raise ValueError("Choose a normal Downloads folder.")
    try:
        verified = phase4.verify_files(dest)
    except (OSError, ValueError, KeyError):
        verified = None
    if verified:
        print("Verified existing ISO:", verified)
        return verified
    if any((dest / n).exists() for n in (build.IMAGE_NAME, "build-manifest.json", "SHA256SUMS")):
        dest = Path(tempfile.mkdtemp(prefix=name + "-retry-", dir=output))
    print("Copying the finished ISO. If interrupted, use Retry-Download.cmd with", tag, flush=True)
    with tempfile.TemporaryDirectory(prefix="incoming-", dir=dest) as incoming:
        run(["scp", "-P", PORT, f"{HOST}:{name}/dist/*", incoming], check=True)
        stage = Path(incoming)
        phase4.verify_files(stage)
        for filename in ("build-manifest.json", "SHA256SUMS", build.IMAGE_NAME):
            (stage / filename).rename(dest / filename)
    image = dest / build.IMAGE_NAME
    print("\nISO checksum, size and manifest match.", flush=True)
    print("Attach this image to SanuOS-Test:", image, flush=True)
    return image


if __name__ == "__main__":
    if sys.version_info < (3, 12):
        sys.exit("Use Python 3.12 or newer.")
    for program in ("ssh", "scp"):
        if not shutil.which(program):
            sys.exit("Missing Windows OpenSSH command: " + program)
    try:
        parser = argparse.ArgumentParser()
        parser.add_argument("--retry", action="store_true")
        output = Path.home() / "Downloads"
        if parser.parse_args().retry:
            tags = sorted((p.name[-14:] for p in output.glob(f"SanuOS-{build.VERSION}-*")
                           if re.fullmatch(r"[0-9]{14}", p.name.split("-")[-1]) and (p/"source.zip").is_file()),
                          reverse=True)
            print("Available local build IDs:", ", ".join(tags[:10]) or "no local records")
            tag = input("Enter the 14-digit build ID from the Debian folder name: ").strip()
            retrieve(output, tag)
        else:
            transfer(output, datetime.now().strftime("%Y%m%d%H%M%S"))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Build or copy stopped: {exc}\nSee NEXT_STEPS.md before retrying.")
