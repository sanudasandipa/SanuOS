"""Project Pulse. Run the isolated, read-only worker without blocking the Qt event loop."""
import json
from pathlib import Path
import sys
import time

from qt import C, W
import runner
from session import Session
import ui

LINUX = sys.platform == "linux"


def values(row):
    percent = row["core_percent"]
    return [f"{row['seconds']:.3f} s", f"{row['cpu_seconds']:.3f} s",
            f"{percent:.1f}%" if percent is not None else "Too short"]


class Pulse(ui.Window):
    def __init__(self, folder=None):
        super().__init__("pulse", "Project Pulse",
                         "Scan local source files and compare CPU use. Project code is never executed.")
        self.export.setToolTip("Save up to 50 complete runs without filenames, paths or fingerprints.")
        self.process = None
        self.pending = []
        self.clock = C.QTimer(self)
        self.clock.timeout.connect(self.tick)
        page = self.page("Compare")
        self.target = ui.label("", "brand")
        self.target.setMinimumWidth(60)
        self.target.setSizePolicy(W.QSizePolicy.Policy.Ignored, W.QSizePolicy.Policy.Preferred)
        self.choose_btn = ui.button("Choose folder", self.choose)
        self.sample_btn = ui.button("Use sample", lambda: self.select(None))
        ui.row(page, self.target, self.choose_btn, self.sample_btn).setStretch(0, 1)
        self.compare = ui.button("Run both", lambda: self.start(False, True), True)
        self.normal = ui.button("Run normal", lambda: self.start(False))
        self.quiet = ui.button("Run quiet", lambda: self.start(True))
        self.stop = ui.button("Stop", self.cancel)
        self.controls = [self.choose_btn, self.sample_btn, self.normal, self.quiet, self.compare]
        ui.row(page, self.compare, self.normal, self.quiet, None, self.stop)
        self.grid = ui.table(["Mode", "Elapsed", "CPU time", "Avg. core use"])
        self.grid.setAccessibleName("Normal and Quiet results")
        self.grid.setFixedHeight(104)
        page.addWidget(self.grid)
        policy = ("Quiet limits the worker to 25% of one core using Linux cgroups."
                  if LINUX else "Preview mode uses timed pauses. SanuOS uses a Linux CPU quota.")
        page.addWidget(ui.label(policy, "muted", True))
        self.log = W.QPlainTextEdit()
        self.log.setAccessibleName("Scan report and file changes")
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(110)
        page.addWidget(self.log, 1)
        page = self.page("Run history")
        page.addWidget(ui.label("Last 50 complete runs for this selection. Changing the target clears history.",
                                "muted", True))
        self.history = ui.table(["Time (UTC)", "Worker", "Elapsed", "CPU time", "Avg. core use"])
        self.history.setAccessibleName("Run history")
        self.history.setMinimumHeight(170)
        page.addWidget(self.history, 1)
        self.select(folder)

    @property
    def busy(self):
        return self.process is not None

    def select(self, folder):
        if self.busy:
            return
        self.folder, self.session = folder, Session()
        self.target.setText((folder.name or str(folder)) if folder else "Built-in sample   /   32 MiB")
        self.target.setToolTip(str(folder) if folder else "32 generated blocks in memory")
        self.status.setText("Ready")
        self.log.setPlainText(
            "Run a baseline, edit a source file and scan again to see changes.\n"
            "Hidden paths, dependencies and unsupported formats are skipped. Files over 4 MiB flag a partial scan."
            if folder else
            "Run both modes to compare the same sample.\n\n"
            "Average core use = worker CPU time divided by elapsed time.\n"
            "Choose a folder to track added, edited and removed files.")
        self.render_results()
        self.enable_idle()

    def choose(self):
        path = W.QFileDialog.getExistingDirectory(self, "Choose a project folder")
        if path:
            self.select(Path(path))

    def render_results(self):
        ui.fill(self.grid, [[name, *(values(self.session.runs[name])
                       if name in self.session.runs else ["—"]*3)] for name in ("Normal", "Quiet")])
        ui.fill(self.history, [[r["utc"][11:19], r["mode"], *values(r)]
                               for r in reversed(self.session.history)])
        self.export.setEnabled(bool(self.session.history))

    def enable_idle(self):
        for item in self.controls:
            item.setEnabled(True)
        self.stop.setEnabled(False)

    def start(self, quiet, pair=False):
        if self.busy:
            return
        self.pending = [False, True] if pair else [quiet]
        for item in self.controls:
            item.setEnabled(False)
        self.stop.setEnabled(True)
        if pair:
            self.session.runs.clear()
        else:
            self.session.runs.pop("Quiet" if quiet else "Normal", None)
        self.render_results()
        self.launch()

    def launch(self):
        quiet = self.pending.pop(0)
        self.mode = "Quiet" if quiet else "Normal"
        self.aborted = None
        self.started = time.monotonic()
        self.log.setPlainText(f"{self.mode} scan in progress…")
        args = runner.command(self.folder, quiet, LINUX)
        proc = self.process = C.QProcess(self)
        proc.finished.connect(lambda code, status: self.done(proc, code))
        proc.errorOccurred.connect(lambda err: self.failed(proc, err))
        self.clock.start(100)
        self.tick()
        proc.start(args[0], args[1:])

    def tick(self):
        if self.busy:
            elapsed = time.monotonic()-self.started
            self.status.setText(f"{self.mode}   /   {elapsed:.1f} s")
            if elapsed > 120:
                self.cancel("Timed out after 120 seconds")

    def cancel(self, reason="Stopped"):
        if self.busy:
            self.aborted = reason
            self.pending.clear()
            self.clock.stop()
            self.process.kill()

    def failed(self, proc, error):
        if error == C.QProcess.ProcessError.FailedToStart:
            self.done(proc, -1)

    def done(self, proc, code):
        if self.process is not proc:
            return
        self.clock.stop()
        self.process = None
        proc.deleteLater()
        try:
            if self.aborted:
                raise RuntimeError(self.aborted)
            if code:
                raise RuntimeError(bytes(proc.readAllStandardError()).decode("utf-8", "replace").strip()
                                   or proc.errorString())
            result = json.loads(bytes(proc.readAllStandardOutput()))
            status, report = self.session.record(result)
            if result["warnings"]:
                self.pending.clear()
            self.render_results()
            self.status.setText(status)
            self.log.setPlainText("\n".join(report))
        except (RuntimeError, ValueError, KeyError, TypeError) as exc:
            self.pending.clear()
            self.status.setText(self.aborted or "Scan failed")
            self.log.setPlainText(str(exc)[:1200] + "\nCheck the selected folder or try normal mode.")
        if self.pending:
            self.launch()
        else:
            self.enable_idle()

    def report(self):
        return {"input": "folder" if self.folder else "sample", "runs": self.session.history}

    def closeEvent(self, event):
        if self.busy:
            proc = self.process
            self.cancel()
            if not proc.waitForFinished(1500) and self.busy:
                event.ignore()
                return
        super().closeEvent(event)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--capture", action="store_true")
    opts = parser.parse_args()
    if opts.folder is not None and not opts.folder.is_dir():
        parser.error("Project directory is unavailable.")
    sys.exit(ui.main(lambda: Pulse(opts.folder), "pulse"))
