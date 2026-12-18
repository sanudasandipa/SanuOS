"""Read-only system information for SanuOS. Uses Linux system interfaces."""
from pathlib import Path
import platform
import shutil
import tkinter as tk
from tkinter import ttk


def read_system_info(root="/"):
    """Return available host details; report unknown values rather than inventing them."""
    try:
        system_name = (platform.freedesktop_os_release().get("PRETTY_NAME", "Unknown Linux")
                       if hasattr(platform, "freedesktop_os_release") else platform.system())
    except OSError:
        system_name = platform.system()
    details = {
        "Operating system": system_name,
        "Kernel": f"{platform.release()} ({platform.machine()})",
        "Processor": platform.processor() or "Not reported by the operating system",
    }
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith(("MemTotal:", "MemAvailable:")):
                name, value, _unit = line.split()
                details["Total memory" if name == "MemTotal:" else "Available memory"] = (
                    f"{int(value) // 1024:,} MiB")
    except (OSError, ValueError):
        details["Memory"] = "Unavailable on this system"
    try:
        usage = shutil.disk_usage(root)
        details["Root filesystem"] = (
            f"{usage.free // (1024 ** 3):,} GiB free of {usage.total // (1024 ** 3):,} GiB")
    except OSError:
        details["Root filesystem"] = "Unavailable"
    details["Architecture"] = platform.machine()
    return details


def main():
    window = tk.Tk()
    window.title("SanuOS / System Information")
    window.geometry("620x420")
    window.minsize(480, 320)
    window.configure(bg="#f3f5ef")
    ttk.Label(window, text="SanuOS", font=("sans-serif", 25, "bold")).pack(
        anchor="w", padx=28, pady=(25, 0))
    ttk.Label(window, text="DEVELOPER EDITION  /  0.2.0", font=("sans-serif", 10)).pack(
        anchor="w", padx=30, pady=(0, 20))
    rows = ttk.Frame(window, padding=(28, 0, 28, 20))
    rows.pack(fill="both", expand=True)
    for row, (name, value) in enumerate(read_system_info().items()):
        ttk.Label(rows, text=name, font=("sans-serif", 10, "bold")).grid(
            row=row, column=0, sticky="nw", padx=(0, 24), pady=8)
        ttk.Label(rows, text=value, wraplength=340).grid(
            row=row, column=1, sticky="nw", pady=8)
    rows.columnconfigure(1, weight=1)
    window.mainloop()


if __name__ == "__main__":
    main()
