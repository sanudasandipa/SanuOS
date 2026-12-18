import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "app"))

import build
import info
import metrics
import pulse
from qt import W
import session
import ui
import worker


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.proc = self.root / "proc"
        self.write("meminfo", "MemTotal: 4096 kB\nMemAvailable: 1024 kB\nSwapTotal: 0 kB\nSwapFree: 0 kB\n")
        self.write("stat", "cpu 100 0 25 75 0 0 0 0 10 10\ncpu0 4 2 1 10")
        self.write("uptime", "100.45 99.98")
        self.write("net/dev", "lo: 999 0 0 0 0 0 0 0 900\neth0: 32 0 0 0 0 0 0 0 256")
        self.write("34/status", "Name:\tworker\nState:\tS (sleeping)\nVmRSS:\t1536 kB\n")
        self.write("57/status", "Name:\tinit\nState:\tR\n")
        self.write("89/cmdline", "PRIVATE DATA")
        self.sample = metrics.Sampler(self.root, self.proc)

    def write(self, name, value):
        path = self.proc / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")


class MonitorTests(Fixture):
    def test_counter_intervals(self):
        with patch.object(metrics.time, "monotonic", side_effect=[1, 3]):
            first = self.sample.sample()
            self.assertIsNone(first["cpu"])
            self.assertIsNone(first["rx_bytes_s"])
            self.assertEqual(first["memory"], 75)
            self.assertEqual(first["swap_used_bytes"], 0)
            self.assertEqual(first["uptime_s"], 100)
            self.write("stat", "cpu 125 0 25 145 5 0 0 0 88 88")
            self.write("net/dev", "eth0: 96 0 0 0 0 0 0 0 512")
            second = self.sample.sample()
            self.assertEqual(second["cpu"], 25)
            self.assertEqual(second["rx_bytes_s"], 32)
            self.assertEqual(second["tx_bytes_s"], 128)

    def test_counter_resets(self):
        self.assertIsNone(metrics.cpu_percent((50, 2), (0, 0)))
        self.assertIsNone(metrics.cpu_percent((20, 1), (21, 3)))
        self.assertEqual(metrics.rates({"e": (5, 8)}, {"e": (3, 18)}, 2), (None, 5))
        self.assertEqual(metrics.rates({"e": (5, 8)}, {"f": (3, 18)}, 2), (None, None))

    def test_missing_sources(self):
        data = metrics.Sampler(self.root / "absent", self.root / "unavailable").sample()
        self.assertTrue(all(v is None for v in data.values()))
        self.assertEqual(metrics.processes(self.root / "unavailable"), [])

    def test_bad_fields(self):
        self.write("stat", "cpu x 19 3 4")
        self.write("meminfo", "MemTotal: 1 MB\nMemAvailable: -4 kB")
        self.write("uptime", "unknown")
        self.write("net/dev", "eth0: x")
        data = self.sample.sample()
        for key in ("memory", "cpu", "uptime_s", "rx_bytes_s"):
            self.assertIsNone(data[key])

    def test_percentages_are_bounded(self):
        self.assertEqual(metrics.ratio(4, 8), 50.0)
        for used, total in ((-1, 8), (0, 0), (999, 3), (None, 1)):
            self.assertIsNone(metrics.ratio(used, total))

    def test_process_privacy(self):
        rows = sorted(metrics.processes(self.proc))
        self.assertEqual(rows, [(34, "worker", "S (sleeping)", 1536*1024), (57, "init", "R", None)])
        self.assertNotIn("PRIVATE DATA", str(rows))


class SessionTests(Fixture):
    def test_change_resets_comparison(self):
        state = session.Session()
        f = self.root / "main.py"
        f.write_text("a")
        result = worker.scan(self.root)
        state.record(result)
        self.assertEqual(state.record(dict(result, mode="quota"))[0], "Same input")
        f.write_text("b")
        status, log = state.record(worker.scan(self.root))
        self.assertIn("Edited  main.py", log)
        self.assertEqual(list(state.runs), ["Normal"])
        self.assertEqual(status, "Finished")

    def test_partial_never_replaces_baseline(self):
        state = session.Session()
        result = worker.scan(self.root)
        state.record(result)
        partial = dict(result, files={"bad": "bad"}, warnings=["Unreadable"])
        self.assertEqual(state.record(partial)[0], "Partial scan")
        self.assertEqual(len(state.history), 1)
        self.assertEqual(state.previous, result["files"])
        self.assertEqual(state.runs, {})

    def test_bounded_history(self):
        state = session.Session()
        (self.root / "sensitive.py").write_text("pass")
        result = worker.scan(self.root)
        for i in range(55):
            state.record(dict(result, elapsed=.001))
        self.assertEqual(len(state.history), 50)
        self.assertIsNone(state.history[0]["core_percent"])
        self.assertNotIn("sensitive", json.dumps(state.history))
        self.assertNotIn("fingerprint", json.dumps(state.history))

    def test_staged_dependencies_and_release(self):
        build.stage(self.root)
        tree = self.root / "includes.chroot"
        self.assertIn(ui.VERSION, (tree / "etc/sanuos-release").read_text())
        self.assertEqual(build.VERSION, ui.VERSION)
        for path in (BASE / "app").glob("*.py"):
            self.assertEqual((tree / "opt/sanuos" / path.name).read_bytes(), path.read_bytes())
        self.assertIn("phase3.py", (BASE / "start.sh").read_text())
        self.assertNotIn("python3-tk", (BASE / "start.sh").read_text())


class QtTests(Fixture):
    @classmethod
    def setUpClass(cls):
        cls.qt = W.QApplication.instance() or W.QApplication([])

    def window(self, widget):
        self.addCleanup(widget.close)
        widget.show()
        self.qt.processEvents()
        return widget

    def wait(self, widget):
        end = time.monotonic()+20
        while widget.busy and time.monotonic() < end:
            self.qt.processEvents()
            time.sleep(.01)
        self.assertFalse(widget.busy)
        self.assertTrue(widget.normal.isEnabled())

    def export(self, widget):
        path = self.root / "saved.json"
        with patch.object(W.QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            widget.save()
        return json.loads(path.read_text())

    def test_monitor_interactions(self):
        win = self.window(info.Info(self.sample))
        win.tabs.setCurrentIndex(1)
        win.query.setText("WORK")
        self.assertEqual(win.tasks.rowCount(), 1)
        self.assertEqual(win.tasks.item(0, 0).text(), "34")
        win.tabs.setCurrentIndex(2)
        self.assertIn("Kernel", win.details.toPlainText())
        win.pause.click()
        self.assertFalse(win.timer.isActive())
        win.pause.click()
        self.assertTrue(win.timer.isActive())
        win.toggle()
        report = self.export(win)
        self.assertEqual(report["resources"]["memory"], 75)
        self.assertNotIn("worker", json.dumps(report))

    def test_comparison_and_export(self):
        win = self.window(pulse.Pulse())
        (self.root / "private.py").write_text("pass")
        win.select(self.root)
        # The standalone builder may lack a systemd user session. Test the
        # actual quota separately from Konsole via verify_live.py.
        with patch.object(pulse, "LINUX", False):
            win.compare.click()
            self.wait(win)
        self.assertEqual(win.status.text(), "Same input", win.log.toPlainText())
        self.assertEqual(win.history.rowCount(), 2)
        report = self.export(win)
        self.assertNotIn("private", str(report))
        self.assertEqual([r["mode"] for r in report["runs"]], ["normal", "paced"])
        win.sample_btn.click()
        self.assertFalse(win.export.isEnabled())
        self.assertEqual(win.history.rowCount(), 0)

    def test_cancel_during_pair(self):
        win = self.window(pulse.Pulse())
        win.compare.click()
        win.stop.click()
        self.wait(win)
        self.assertEqual(win.status.text(), "Stopped")
        self.assertEqual(win.pending, [])
        self.assertEqual(win.session.history, [])

    def test_launch_failure_recovers(self):
        win = self.window(pulse.Pulse())
        with patch.object(pulse.runner, "command", return_value=[str(self.root/"missing-command")]):
            win.compare.click()
            self.wait(win)
        self.assertEqual(win.status.text(), "Scan failed")
        self.assertFalse(win.pending)
