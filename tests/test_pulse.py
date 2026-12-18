import os
import sys
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "app"))
import build
import runner
import worker


class TestPulse(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_diff(self):
        old = {"a": "1", "b": "2", "same": "x"}
        new = {"a": "2", "c": "3", "same": "x"}
        self.assertEqual(worker.changes(old, new), {"Added": ["c"], "Edited": ["a"], "Removed": ["b"]})

    def test_scan_real_process(self):
        path = self.root / "source file.py"
        path.write_text("raise RuntimeError('must never execute project files')")
        (self.root / ".hidden.py").write_text("hidden")
        (self.root / "node_modules").mkdir()
        (self.root / "node_modules/package.js").write_text("ignored")
        (self.root / "notes.txt").write_text("ignored")
        result = runner.run(self.root, False)
        self.assertEqual(list(result["files"]), [path.name])
        self.assertEqual(result["fingerprint"], worker.scan(self.root)["fingerprint"])
        path.write_text("other")
        self.assertNotEqual(result["fingerprint"], worker.scan(self.root)["fingerprint"])

    def test_large_file(self):
        (self.root / "huge.py").write_bytes(b" " * (worker.MAX_FILE + 1))
        data = worker.scan(self.root)
        self.assertEqual(data["files"], {})
        self.assertTrue(data["warnings"])

    def test_quota(self):
        self.assertTrue(worker.quota_ok("25000 100000"))
        self.assertFalse(worker.quota_ok("max 100000"))
        self.assertFalse(worker.quota_ok("50000 100000"))
        with patch.object(worker, "check_linux_limit", side_effect=RuntimeError("missing")):
            with self.assertRaises(RuntimeError):
                worker.scan(self.root, "quota")

    def test_linux_command(self):
        args = runner.command(self.root, True, True)
        self.assertEqual(args[:3], ["systemd-run", "--user", "--scope"])
        self.assertIn("--property=CPUQuota=25%", args)
        self.assertIn("quota", args)
        self.assertIn("paced", runner.command(self.root, True, False))
        self.assertNotIn("systemd-run", runner.command(self.root, False, True))

    def test_stage(self):
        build.stage(self.root)
        tree = self.root / "includes.chroot"
        self.assertTrue((tree / "opt/sanuos/pulse.py").is_file())
        self.assertTrue((tree / "opt/sanuos/info.py").is_file())
        self.assertTrue((tree / "usr/share/wallpapers/SanuOS/wallpaper.svg").is_file())
        self.assertTrue((tree / "etc/xdg/autostart/sanuos-defaults.desktop").is_file())
        script = tree / "usr/libexec/sanuos-first-login"
        self.assertTrue(script.read_bytes().startswith(b"#!/bin/sh\n"))
        self.assertNotIn(b"\r", script.read_bytes())
        if os.name == "posix":
            self.assertEqual(script.stat().st_mode & 0o777, 0o755)
        self.assertTrue((tree / "usr/share/applications/sanuos-pulse.desktop").is_file())
        self.assertTrue((tree / "usr/share/applications/sanuos-info.desktop").is_file())
        self.assertNotIn("python3-tk", (self.root / "package-lists/sanuos.list.chroot").read_text())
        self.assertIn("kde-plasma-desktop", (self.root / "package-lists/sanuos.list.chroot").read_text())
        self.assertNotIn("xfce4", (self.root / "package-lists/sanuos.list.chroot").read_text())

    def test_system_info_is_live_data(self):
        import info
        details = info.read_system_info(str(self.root))
        self.assertTrue(details["Kernel"])
        self.assertEqual(details["Architecture"], __import__("platform").machine())
        self.assertIn("Root filesystem", details)

    def test_window_and_worker(self):
        import pulse
        from qt import W
        qt = W.QApplication.instance() or W.QApplication([])
        self.addCleanup(qt.processEvents)
        app = pulse.Pulse()
        self.addCleanup(app.close)
        (self.root / "hello.py").write_text("one")
        app.select(self.root)
        for version in ["one", "two"]:
            (self.root / "hello.py").write_text(version)
            app.normal.click()
            end = time.monotonic() + 10
            while app.busy and time.monotonic() < end:
                qt.processEvents()
                time.sleep(.02)
            self.assertFalse(app.busy)
            self.assertEqual(app.status.text(), "Finished")
        self.assertIn("Edited  hello.py", app.log.toPlainText())

    def test_identical_work(self):
        a = worker.scan()
        b = worker.scan(mode="paced")
        self.assertEqual(a["size"], 32 * 1024 * 1024)
        self.assertEqual(a["fingerprint"], b["fingerprint"])
        self.assertEqual(a["packed"], b["packed"])
        for item in (a, b):
            print(item["mode"], "seconds", round(item["elapsed"], 3),
                  "core %", round(100 * item["cpu"] / item["elapsed"], 1))


if __name__ == "__main__":
    unittest.main()
