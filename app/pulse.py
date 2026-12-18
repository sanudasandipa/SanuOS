"""SanuOS / Project Pulse. Run with Python 3.12+ and Tk."""
from pathlib import Path
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog

from runner import run
from worker import changes

INK, MUTE, PAPER = "#122e2a", "#526b63", "#f3f5ef"
PINE, MINT, WHITE = "#133932", "#b9f586", "#ffffff"
FONT = "Segoe UI" if sys.platform == "win32" else "DejaVu Sans"
MONO = "Consolas" if sys.platform == "win32" else "DejaVu Sans Mono"
LINUX = sys.platform == "linux"


def label(box, caption, size=14, color=INK, bold=False, mono=False, **kw):
    return tk.Label(box, text=caption, fg=color, bg=box["bg"], anchor="w",
                    font=(MONO if mono else FONT, -size, "bold" if bold else "normal"),
                    bd=0, padx=0, pady=0, **kw)


def button(box, text, action, bg, fg):
    widget = tk.Button(box, text=text, command=action, bg=bg, fg=fg, relief="flat",
                       activebackground="#d5e8ca", activeforeground=INK, cursor="hand2",
                       disabledforeground="#83978e", highlightthickness=0,
                       font=(FONT, -14, "bold"), bd=0, padx=15, pady=9)
    widget.pack(side="left", padx=(0, 9))
    return widget


class Pulse:
    def __init__(self, root):
        self.root, self.folder, self.previous = root, None, None
        self.busy, self.results = False, queue.Queue()
        self.runs = {}
        root.title("SanuOS   /   Project Pulse")
        root.geometry("840x592")
        root.minsize(735, 520)
        root.configure(bg=PAPER)
        top = tk.Frame(root, bg=PINE, padx=26, pady=17)
        top.pack(fill="x")
        logo = tk.Canvas(top, width=38, height=38, bg=PINE, highlightthickness=0)
        logo.pack(side="left", padx=(0, 12))
        logo.create_polygon(1, 18, 12, 3, 36, 3, 26, 16, 12, 16, 8, 22, fill=MINT)
        logo.create_polygon(37, 20, 26, 35, 2, 35, 12, 22, 26, 22, 30, 16, fill=WHITE)
        label(top, "SanuOS", 23, WHITE, True).pack(side="left")
        label(top, " /  Project Pulse", 20, "#b8d4ca").pack(side="left", padx=6)
        label(top, "LINUX  /  0.1" if LINUX else "PORTABLE PREVIEW  /  0.1",
              12, MINT, True, True).pack(side="right")
        main = tk.Frame(root, bg=PAPER)
        main.pack(fill="both", expand=True, padx=26, pady=18)
        row = tk.Frame(main, bg=PAPER)
        row.pack(fill="x")
        self.controls = [button(row, "Choose folder", self.choose, WHITE, INK),
                         button(row, "Use sample", lambda: self.select(None), WHITE, INK)]
        self.target = label(row, "", 15, INK, True)
        self.target.pack(side="left", padx=7, fill="x", expand=True)
        self.hint = label(main, "", 13, MUTE)
        self.hint.pack(fill="x", pady=(10, 15))
        row = tk.Frame(main, bg=PAPER)
        row.pack(fill="x")
        self.controls += [button(row, "Run normal", lambda: self.start(False), PINE, WHITE),
                          button(row, "Run quiet", lambda: self.start(True), MINT, INK)]
        self.status = label(row, "", 13, MUTE, mono=True)
        self.status.pack(side="right")
        table = tk.Frame(main, bg=WHITE, padx=15, pady=10)
        table.pack(fill="x", pady=(17, 9))
        self.cells = {}
        for i, title in enumerate(["MODE", "WALL TIME", "CPU TIME", "AVG. CORE USE"]):
            table.columnconfigure(i, weight=1)
            label(table, title, 12, MUTE, True, True).grid(row=0, column=i, sticky="w", pady=3)
        for j, mode in enumerate(["Normal", "Quiet"], 1):
            label(table, mode, 15, INK, True).grid(row=j, column=0, sticky="w", pady=5)
            self.cells[mode] = []
            for i in range(1, 4):
                cell = label(table, "—", 15, INK, True, True)
                cell.grid(row=j, column=i, sticky="w")
                self.cells[mode].append(cell)
        info = ("Quiet requests a Linux limit of 25% of one core. It stops if verification fails."
                if LINUX else "Quiet uses timed pauses here. Linux uses a kernel limit of 25% of one core.")
        label(main, info, 13, MUTE).pack(fill="x", pady=(0, 13))
        label(main, "SCAN REPORT", 12, MUTE, True, True).pack(fill="x", pady=(0, 6))
        log = tk.Frame(main, bg=PINE)
        log.pack(fill="both", expand=True)
        self.log = tk.Text(log, font=(MONO, -14), bg=PINE, fg="#e2f4df", wrap="word",
                           padx=15, pady=10, spacing1=3, bd=0, highlightthickness=0,
                           height=4, width=10, state="disabled")
        scroll = tk.Scrollbar(log, command=self.log.yview)
        scroll.pack(side="right", fill="y")
        self.log.configure(yscrollcommand=scroll.set)
        self.log.pack(fill="both", expand=True)
        self.select(None)

    def write(self, text):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.insert("1.0", text)
        self.log.configure(state="disabled")

    def clear_rows(self):
        self.runs.clear()
        for row in self.cells.values():
            for item in row:
                item.configure(text="—")

    def select(self, folder):
        self.folder, self.previous = folder, None
        self.clear_rows()
        self.target.configure(text=str(folder.name or folder)[:42] if folder else "Sample  /  32 MiB")
        self.hint.configure(text="Scan source files, then edit a file and run again to see what changed."
                            if folder else "Compare both modes on the same 32 blocks of generated data.")
        self.status.configure(text="Ready")
        self.write("No files are modified or uploaded. Results stay in this window.\n"
                   "Run normal first, then quiet. Look for the same fingerprint in both runs.\n"
                   "Average core use = worker CPU time divided by elapsed time.")

    def choose(self):
        folder = filedialog.askdirectory(mustexist=True)
        if folder:
            self.select(Path(folder))

    def start(self, quiet):
        if self.busy:
            return
        self.busy = True
        for control in self.controls:
            control.configure(state="disabled")
        self.started = time.perf_counter()
        self.mode = "Quiet" if quiet else "Normal"
        self.write("Computing SHA-256 hashes and measuring compression in a separate process…")
        def task():
            try:
                self.results.put(run(self.folder, quiet))
            except Exception as error:
                self.results.put(error)
        threading.Thread(target=task, daemon=True).start()
        self.poll()

    def poll(self):
        try:
            result = self.results.get_nowait()
        except queue.Empty:
            self.status.configure(text=f"{self.mode}  /  {time.perf_counter()-self.started:.1f} s")
            self.root.after(75, self.poll)
            return
        self.busy = False
        for control in self.controls:
            control.configure(state="normal")
        if isinstance(result, Exception):
            self.status.configure(text="Stopped")
            self.write(str(result) + "\nTry normal mode or a smaller local project.")
            return
        self.show(result)

    def show(self, data):
        key = data["fingerprint"]
        if self.runs and key not in self.runs.values():
            self.clear_rows()
        self.runs[self.mode] = key
        elapsed, cpu = data["elapsed"], data["cpu"]
        ratio = f"{100 * cpu / elapsed:.1f}%" if elapsed >= .1 else "Too short"
        for cell, value in zip(self.cells[self.mode], [f"{elapsed:.3f} s", f"{cpu:.3f} s", ratio]):
            cell.configure(text=value)
        self.status.configure(text="Same input" if len(self.runs) == 2 else "Finished")
        files, warnings = data["files"], data["warnings"]
        report = [f"{len(files)} {'files' if self.folder else 'blocks'}   /   {data['size']:,} bytes read"
                  f"   /   {data['packed']:,} bytes compressed",
                  f"Fingerprint  {key[:24]}    Mode  {data['mode']}"]
        if warnings:
            report += ["Partial scan. Baseline unchanged."] + warnings[:10]
            self.clear_rows()
            self.status.configure(text="Partial scan")
        else:
            if self.previous is not None and self.folder:
                diff = changes(self.previous, files)
                report += ["     ".join(f"{k}  {len(v)}" for k, v in diff.items())]
                for kind, names in diff.items():
                    report.extend(f"{kind}  {name}" for name in names[:30])
                    if len(names) > 30:
                        report.append(f"… plus {len(names)-30} more")
            elif self.folder:
                report.append("Baseline saved in memory. Run again to compare.")
            else:
                report.append("Compare wall time and average core use across the two modes.")
            self.previous = files
        self.write("\n".join(report))


if __name__ == "__main__":
    window = tk.Tk()
    Pulse(window)
    window.mainloop()
