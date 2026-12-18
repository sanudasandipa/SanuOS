from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import build
import transfer


class BuilderBridge(TestCase):
    def setUp(self):
        silence = patch("transfer.print", create=True)
        silence.start()
        self.addCleanup(silence.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.output = Path(tmp.name)
        self.tag = "20261218162801"

    def test_build_transfer_plan_and_digest(self):
        commands = []

        def simulate(args, check):
            commands.append(args)
            self.assertTrue(check)
            if len(commands) == 3:
                out = Path(args[-1])
                payload = b"example iso"
                sha = hashlib.sha256(payload).hexdigest()
                (out / build.IMAGE_NAME).write_bytes(payload)
                (out / "SHA256SUMS").write_text(f"{sha}  {build.IMAGE_NAME}\n")
                (out / "build-manifest.json").write_text(json.dumps({
                    "image": build.IMAGE_NAME, "sha256": sha, "iso_bytes": len(payload)}))

        iso = transfer.transfer(self.output, self.tag, simulate)
        self.assertEqual([c[0] for c in commands], ["scp", "ssh", "scp"])
        self.assertIn("bash start.sh", commands[1][-1])
        self.assertIn("2222", commands[1])
        self.assertEqual(iso.name, build.IMAGE_NAME)
        with zipfile.ZipFile(iso.parent / "source.zip") as archive:
            files = archive.namelist()
            for required in ("app/qt.py", "image/Afterglow.png", "phase3.py", "transfer.py",
                             "tests/layout.cjs", "tests/test_transfer.py", "start.sh"):
                self.assertIn(required, files)
            self.assertFalse(any(n.startswith((".git", "dist", "/")) for n in files))
            self.assertIsNone(archive.testzip())
        with self.assertRaises(FileExistsError):
            transfer.transfer(self.output, self.tag, simulate)

    def test_failed_first_copy_stops_before_build(self):
        calls = []

        def failed(args, check):
            calls.append(args)
            raise subprocess.CalledProcessError(1, args)

        with self.assertRaises(subprocess.CalledProcessError):
            transfer.transfer(self.output, self.tag, failed)
        self.assertEqual(len(calls), 1)

    def test_invalid_tag_cannot_reach_ssh(self):
        with self.assertRaises(ValueError):
            transfer.transfer(self.output, "202612; exit", self.fail)
