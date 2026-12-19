import json
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "app"))
import build
import home_model as model


class DesktopTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def entry(self, name, extra=""):
        p = self.tmp / (name + ".desktop")
        p.write_text("[Desktop Entry]\nName=" + name + "\nType=Application\n"
                     "Exec=example %U\n" + extra)
        return p

    def test_search_is_case_insensitive(self):
        self.entry("One", "Keywords=Editor;Files;\n")
        self.entry("two")
        items = model.applications(self.tmp)
        self.assertEqual([r.name for r in model.search(items, "FILEs oNE")], ["One"])
        self.assertEqual(model.search(items, "???"), [])
        self.assertEqual(len(model.search(items, "")), 2)

    def test_hides_ineligible_and_invalid_entries(self):
        for index, extra in enumerate(["Hidden=true", "NoDisplay=true", "OnlyShowIn=GNOME;",
                                       "NotShowIn=KDE;", "TryExec=unavailable-not-installed-777"]):
            self.entry(str(index), extra)
        self.entry("sanuos-home")
        (self.tmp / "invalid.desktop").write_text("invalid entry")
        self.entry("valid", "OnlyShowIn=KDE;")
        self.assertEqual([v.name for v in model.applications(self.tmp)], ["valid"])

    def test_no_shell_or_query_interpolation(self):
        path = self.entry("app with spaces & punctuation")
        item, = model.applications(self.tmp)
        self.assertEqual(item.command, ("/usr/bin/gio", "launch", str(path)))
        self.assertEqual(model.search([item], "&& echo"), [])

    def test_controls(self):
        actions = model.controls()
        self.assertEqual(len(actions), 8)
        self.assertEqual(model.search(actions, "dark")[0].command[-1], "BreezeDark")
        self.assertEqual(model.search(actions, "Afterglow")[0].command[-1], str(model.WALL))
        for a in actions:
            self.assertIn(a.command[0], ("/usr/bin/systemsettings", "/usr/bin/plasma-apply-colorscheme",
                                         "/usr/bin/plasma-apply-wallpaperimage"))

    def test_desktop_staging(self):
        build.stage(self.tmp)
        tree = self.tmp / "includes.chroot"
        for name in ("home.py", "home_model.py", "layout.js"):
            self.assertTrue((tree / "opt/sanuos" / name).is_file())
        wall = tree / model.WALL.as_posix().lstrip("/")
        self.assertEqual(wall.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(wall.read_bytes(), (BASE / "image/Afterglow.png").read_bytes())
        for name in ("pulse", "home", "info"):
            item = tree / f"usr/share/applications/sanuos-{name}.desktop"
            self.assertIn(f"Icon=sanuos-{name}", item.read_text())
            icon = tree / f"usr/share/icons/hicolor/scalable/apps/sanuos-{name}.svg"
            self.assertTrue(ET.parse(icon).getroot().tag.endswith("svg"))
        theme = tree / "usr/share/plasma/look-and-feel/org.sanuos.afterglow"
        self.assertEqual(json.loads((theme/"metadata.json").read_text())["KPlugin"]["Version"], build.VERSION)
        self.assertIn("property int stage", (theme / "contents/splash/Splash.qml").read_text())
        self.assertIn("Afterglow.png", (tree/"etc/xdg/kscreenlockerrc").read_text())
        self.assertIn("Afterglow.png", (tree/"usr/share/sddm/themes/breeze/theme.conf.user").read_text())

    def test_splash_and_iso_version(self):
        self.assertEqual(build.IMAGE_NAME, "SanuOS-Developer-0.4.0-amd64.iso")
        self.assertIn("SANUOS_04", build.CONFIG)
        pkgs = (BASE/"image/packages.txt").read_text().splitlines()
        for pkg in ("libglib2.0-bin","python3-pyqt6","kde-plasma-desktop"):
            self.assertIn(pkg, pkgs)
        self.assertEqual(len(pkgs), len(set(pkgs)))

    def test_first_login_guard(self):
        script = (BASE/"image/first-login.sh").read_text()
        self.assertLess(script.index('|| exit 0'),script.index("plasma-apply-wallpaperimage"))
        self.assertLess(script.index("plasma-apply-wallpaperimage"),script.index(': > "$state/.defaults-applied"'))
        self.assertNotIn("sudo ", script)
