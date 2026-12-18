"""Build from Windows via the user's existing SSH forward, then verify the ISO."""
from datetime import datetime
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

import build
import phase3

ROOT = Path(__file__).resolve().parent
HOST = "vboxuser@127.0.0.1"
PORT = "2222"


def source_files(root):
    for pattern in ("app/*.py", "image/*", "tests/*.py", "tests/layout.cjs"):
        for path in sorted(root.glob(pattern)):
            if path.is_file() and not path.is_symlink():
                yield path
    for name in ("build.py", "start.sh", "phase3.py", "transfer.py"):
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
    run(["scp", "-P", PORT, f"{HOST}:{name}/dist/*", str(dest)], check=True)
    image = phase3.verify_files(dest)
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
        transfer(Path.home() / "Downloads", datetime.now().strftime("%Y%m%d%H%M%S"))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Build or copy stopped: {exc}\nSee NEXT_STEPS.md before retrying.")
