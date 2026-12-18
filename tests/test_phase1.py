import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "app"))
import build
import phase2
import verify_live


class TestPhaseOne(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_archive_integrity_and_corruption(self):
        iso = self.root / build.IMAGE_NAME
        content = b"integrity-test-fixture"
        iso.write_bytes(content)
        digest = hashlib.sha256(content).hexdigest()
        (self.root / "SHA256SUMS").write_text(f"{digest}  {iso.name}\n")
        (self.root / "build-manifest.json").write_text(json.dumps({
            "image": iso.name, "iso_bytes": len(content), "sha256": digest}))
        self.assertEqual(phase2.verify_files(self.root), iso)
        iso.write_bytes(b"broken")
        with self.assertRaises(ValueError):
            phase2.verify_files(self.root)

    def test_boot_catalog_parser(self):
        listing = "'/live/vmlinuz-6.12-amd64'\n'/live/initrd.img-6.12-amd64'\n'/live/filesystem.squashfs'"
        catalog = "El Torito boot img :   1  BIOS  y  none\nEl Torito boot img :   2  UEFI  y  none"
        self.assertEqual(phase2.inspect_layout(listing, catalog), ["BIOS", "UEFI"])
        with self.assertRaises(ValueError):
            phase2.inspect_layout(listing, "")
        with self.assertRaises(ValueError):
            phase2.inspect_layout(listing.replace("initrd", "missing"), catalog)

    def test_require_actual_quota_mode_and_matching_results(self):
        a = dict(mode="normal", size=32 * 1024**2, packed=2, elapsed=1, cpu=1, fingerprint="abc")
        b = dict(a, mode="quota")
        self.assertEqual(len(verify_live.compare(a, b)), 2)
        with self.assertRaises(ValueError):
            verify_live.compare(a, dict(b, mode="paced"))
        with self.assertRaises(ValueError):
            verify_live.compare(a, dict(b, fingerprint="changed"))

    def test_file_mode_requested_even_on_windows(self):
        original = Path.chmod
        with patch.object(Path, "chmod", autospec=True, side_effect=original) as chmod:
            build.stage(self.root)
        tree = self.root / "includes.chroot"
        chmod.assert_any_call(tree / "usr/libexec/sanuos-first-login", 0o755)
        self.assertTrue((tree / "opt/sanuos/verify_live.py").is_file())
        for name in ("info", "pulse"):
            item = tree / f"usr/share/applications/sanuos-{name}.desktop"
            self.assertIn(f"Exec=/usr/bin/python3 /opt/sanuos/{name}.py", item.read_text())

    def test_windows_line_endings_are_normalized(self):
        import shutil
        src = self.root / "src"
        for folder in ("image", "app"):
            shutil.copytree(BASE / folder, src / folder)
        (src / "image/first-login.sh").write_bytes(b"#!/bin/sh\r\nexit 0\r\n")
        with patch.object(build, "BASE", src):
            build.stage(self.root / "config")
        staged = self.root / "config/includes.chroot/usr/libexec/sanuos-first-login"
        self.assertEqual(staged.read_bytes(), b"#!/bin/sh\nexit 0\n")


if __name__ == "__main__":
    unittest.main()
