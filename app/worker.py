"""Project Pulse worker. Only reads selected source files. No project code is run."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time
import zlib

SKIP = {".git", ".idea", ".venv", "venv", "__pycache__", "node_modules", "dist",
        "build", "target", "vendor", ".next", ".cache", ".gradle"}
SOURCE = set(".c .h .cpp .hpp .rs .go .py .js .jsx .ts .tsx .vue .svelte .css .html "
             ".java .kt .php .rb .cs .sh .ps1 .sql .dart .swift .md".split())
MAX_FILE = 4 * 1024 * 1024


def quota_ok(value):
    quota, period = value.split()
    return quota != "max" and int(quota) > 0 and int(quota) * 4 == int(period)


def check_linux_limit():
    entry = next(line[3:] for line in Path("/proc/self/cgroup").read_text().splitlines()
                 if line.startswith("0::"))
    value = (Path("/sys/fs/cgroup") / entry.lstrip("/") / "cpu.max").read_text()
    if not quota_ok(value):
        raise RuntimeError("Could not verify a 25% CPU quota. Check the user CPU controller.")


def demo():
    # An identical 32 MiB workload on every run, without writing temporary data.
    block = hashlib.shake_256(b"SanuOS demo v1").digest(1024 * 1024)
    for i in range(32):
        yield f"sample-{i:02d}", block


def sources(root, warnings):
    if not root.is_dir():
        raise ValueError("Choose an accessible project folder.")
    def warn(error):
        warnings.append(str(error))
    for folder, dirs, files in os.walk(root, onerror=warn, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith(".")
                         and not (Path(folder) / d).is_symlink()
                         and not os.path.isjunction(Path(folder) / d))
        for name in sorted(files):
            path = Path(folder) / name
            if name.startswith(".") or path.suffix.lower() not in SOURCE:
                continue
            try:
                info = path.lstat()
                if not stat.S_ISREG(info.st_mode) or path.is_symlink():
                    continue
                if info.st_size > MAX_FILE:
                    warnings.append(f"Over 4 MiB: {name}")
                    continue
                with path.open("rb") as stream:
                    data = stream.read(MAX_FILE + 1)
                if len(data) > MAX_FILE:
                    warnings.append(f"Grew beyond 4 MiB: {name}")
                    continue
                yield path.relative_to(root).as_posix(), data
            except OSError as error:
                warn(error)


def changes(previous, current):
    added = sorted(current.keys() - previous.keys())
    removed = sorted(previous.keys() - current.keys())
    edited = sorted(k for k in previous.keys() & current.keys() if previous[k] != current[k])
    return {"Added": added, "Edited": edited, "Removed": removed}


def scan(folder=None, mode="normal"):
    if mode == "quota":
        check_linux_limit()
    warnings, files = [], {}
    total = packed = 0
    start, cpu = time.perf_counter(), time.process_time()
    items = sources(Path(folder), warnings) if folder else demo()
    for name, data in items:
        files[name] = hashlib.sha256(data).hexdigest()
        total += len(data)
        packed += len(zlib.compress(data, 6))
        if mode == "paced":
            # A cooperative approximation for Windows, not a kernel-enforced quota.
            delay = 4 * (time.process_time() - cpu) - (time.perf_counter() - start)
            if delay > 0:
                time.sleep(delay)
    elapsed = time.perf_counter() - start
    used = time.process_time() - cpu
    fingerprint = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
    return dict(files=files, fingerprint=fingerprint, warnings=warnings, size=total,
                packed=packed, elapsed=elapsed, cpu=used, mode=mode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder")
    parser.add_argument("--mode", choices=["normal", "paced", "quota"], default="normal")
    args = parser.parse_args()
    try:
        print(json.dumps(scan(args.folder, args.mode)))
    except (OSError, RuntimeError, ValueError, StopIteration) as error:
        sys.exit(f"Scan stopped. {error or 'Check cgroup v2 support.'}")
