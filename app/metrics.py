"""Read-only Linux telemetry. No shell, privileges or third-party services."""
import os
from pathlib import Path
import platform
import shutil
import time

PROC = Path("/proc")


def lines(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def value_map(path):
    return {key.strip(): value.strip() for row in lines(path)
            for key, sep, value in [row.partition(":")] if sep}


def kib(fields, key):
    try:
        value, unit = fields[key].split()
        return int(value) * 1024 if unit == "kB" and int(value) >= 0 else None
    except (KeyError, ValueError):
        return None


def cpu_ticks(proc):
    for line in lines(proc / "stat"):
        row = line.split()
        if row[:1] != ["cpu"] or len(row) < 5:
            continue
        try:
            # guest and guest_nice already count toward user and nice.
            ticks = list(map(int, row[1:9]))
            return sum(ticks), sum(ticks[3:5])
        except ValueError:
            break
    return None


def cpu_percent(before, after):
    if not before or not after:
        return None
    total, idle = after[0] - before[0], after[1] - before[1]
    if total <= 0 or not 0 <= idle <= total:
        return None
    return round(100 * (total - idle) / total, 1)


def network(proc):
    counters = {}
    for row in lines(proc / "net/dev"):
        name, colon, raw = row.rpartition(":")
        if not colon or name.strip() == "lo":
            continue
        try:
            parts = raw.split()
            counters[name.strip()] = int(parts[0]), int(parts[8])
        except (ValueError, IndexError):
            continue
    return counters


def rates(old, new, seconds):
    if not old or old.keys() != new.keys() or seconds <= 0:
        return None, None
    diffs = [[new[k][i] - old[k][i] for k in old] for i in (0, 1)]
    return tuple(round(sum(d) / seconds) if min(d) >= 0 else None for d in diffs)


def processes(proc=PROC):
    """Return only PID, short name, state and resident bytes, never full arguments."""
    rows = []
    try:
        paths = list(proc.iterdir())
    except OSError:
        return rows
    for path in paths:
        if not path.name.isdecimal():
            continue
        entry = value_map(path / "status")
        if entry.get("Name"):
            rows.append((int(path.name), entry["Name"], entry.get("State", "?"),
                         kib(entry, "VmRSS")))
    return rows


def ratio(used, total):
    if not total or used is None or not 0 <= used <= total:
        return None
    return round(100 * used / total, 1)


def human(n):
    if n is None:
        return "Unavailable"
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if n < 1024 or unit == "TiB":
            return f"{n:,.1f} {unit}" if unit != "B" else f"{n:,} B"
        n /= 1024


def read_system_info(root="/", proc=PROC):
    try:
        system = platform.freedesktop_os_release().get("PRETTY_NAME", platform.system())
    except (OSError, AttributeError):
        system = platform.system()
    cpu = value_map(proc / "cpuinfo")
    release = lines(Path("/etc/sanuos-release"))
    info = {
        "Edition": release[0] if release else "Local preview",
        "Operating system": system,
        "Kernel": f"{platform.release()} ({platform.machine()})",
        "Architecture": platform.machine(),
        "Processor": cpu.get("model name") or platform.processor() or "Unavailable",
        "Logical CPUs": str(os.cpu_count() or "Unavailable"),
        "Desktop session": os.getenv("XDG_SESSION_TYPE") or "Unavailable",
    }
    mem = value_map(proc / "meminfo")
    info["Total memory"] = human(kib(mem, "MemTotal"))
    info["Available memory"] = human(kib(mem, "MemAvailable"))
    try:
        usage = shutil.disk_usage(root)
        info["Root filesystem"] = f"{human(usage.free)} free of {human(usage.total)}"
    except OSError:
        info["Root filesystem"] = "Unavailable"
    return info


class Sampler:
    def __init__(self, root="/", proc=PROC):
        self.root, self.proc = root, proc
        self.last = None

    def sample(self):
        now = time.monotonic()
        ticks, net = cpu_ticks(self.proc), network(self.proc)
        previous, old_net, then = self.last or (None, {}, now)
        self.last = ticks, net, now
        rx, tx = rates(old_net, net, now - then)
        mem = value_map(self.proc / "meminfo")
        total, avail, swap, free = [kib(mem, name) for name in
                                   ("MemTotal", "MemAvailable", "SwapTotal", "SwapFree")]
        ram_used = total - avail if total and avail is not None else None
        swap_used = swap - free if swap is not None and free is not None else None
        try:
            disk = shutil.disk_usage(self.root)
            capacity, used = disk.total, disk.used
        except OSError:
            capacity = used = None
        try:
            uptime = int(float(lines(self.proc / "uptime")[0].split()[0]))
        except (ValueError, IndexError, OverflowError):
            uptime = None
        return dict(cpu=cpu_percent(previous, ticks), memory=ratio(ram_used, total),
                    disk=ratio(used, capacity), ram_used_bytes=ram_used, ram_bytes=total,
                    disk_used_bytes=used, disk_bytes=capacity, swap_used_bytes=swap_used,
                    swap_bytes=swap, rx_bytes_s=rx, tx_bytes_s=tx, uptime_s=uptime)
