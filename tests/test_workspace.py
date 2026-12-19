from pathlib import Path
import errno
import json
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "app")]
import build
import projects
import transfer
import workspace
import home_model
from qt import W, C


class Temp(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.path = self.root / "db" / "projects.sqlite3"
        self.project = projects.create(self.root, "Space 1", "Python")


class CatalogTests(Temp):
    def catalog(self):
        db = projects.Catalog(self.path)
        self.addCleanup(db.db.close)
        return db

    def test_starters(self):
        web = projects.create(self.root, "Page", "Web")
        self.assertIn("style.css", (web/"index.html").read_text())
        self.assertEqual(projects.identify(web), ["Web"])
        self.assertEqual(projects.identify(self.project), ["Python"])
        self.assertFalse(list(projects.create(self.root, "New", "Empty").iterdir()))

    def test_no_traversal_or_overwrite(self):
        for name in ("../test", "", "..", "/root", r"..\test", "abc:xyz", "abc."):
            with self.assertRaises(ValueError):
                projects.create(self.root, name, "Python")
        with self.assertRaises(FileExistsError):
            projects.create(self.root, "Space 1", "Web")
        self.assertFalse((self.project/"index.html").exists())

    def test_concurrent_updates(self):
        db = self.catalog()
        key = db.add(self.project)
        db2 = self.catalog()
        first = db.entries()[0][2]
        first["notes"] = "Saved changes"
        db.update(key, 1, first)
        with self.assertRaises(ValueError):
            db2.update(key, 1, dict(first, notes="loses data"))
        with self.assertRaises(ValueError):
            db2.forget(key, 1)
        self.assertEqual(db2.entries()[0][2]["notes"], "Saved changes")

    def test_duplicate(self):
        db = self.catalog()
        db.add(self.project)
        with self.assertRaises(sqlite3.IntegrityError):
            db.add(self.project / ".." / self.project.name)
        self.assertEqual(len(db.entries()), 1)

    def test_relocate_and_forget_keep_source(self):
        db = self.catalog()
        key = db.add(self.project)
        moved = self.project.rename(self.root / "moved")
        with self.assertRaises(FileNotFoundError):
            projects.actions(self.project)
        rev = db.update(key, 1, db.entries()[0][2], moved)
        self.assertEqual(db.entries()[0][1], moved)
        db.forget(key, rev)
        self.assertEqual(db.entries(), [])
        self.assertTrue((moved / "main.py").exists())

    def test_actions_use_literal_paths(self):
        path = self.root/"space & punctuation"
        path.mkdir()
        (path/"main.py").write_text("raise RuntimeError()")
        with patch.object(projects.sys, "platform", "linux"):
            args = projects.actions(path)
        self.assertEqual(args["Terminal"], ["/usr/bin/konsole", "--workdir", str(path)])
        self.assertEqual(args["Pulse"][-2:], ["--folder", str(path)])
        self.assertEqual(args["Edit"][-1], str(path/"main.py"))

    def test_reject_invalid_imports(self):
        file = self.root / "bad.json"
        for board in (None, {"notes": "hi", "pinned": False, "tasks": [{"text":"x","done":2}]},
                      {"notes": "x"*20001, "pinned": False, "tasks":[]},
                      {"notes": "", "pinned": True, "tasks":[], "command":"run"}):
            file.write_text(json.dumps({"schema":"sanuos.workspace.v1","board":board}))
            with self.assertRaises(ValueError):
                projects.restore(file)
        file.write_bytes(b"x" * (projects.MAX_BYTES+1))
        with self.assertRaises(ValueError):
            projects.restore(file)

    def test_publish_preserves_existing_output(self):
        src, dst = self.root/"generated.iso", self.root/"output.iso"
        src.write_bytes(b"live")
        dst.write_bytes(b"previous")
        with self.assertRaises(FileExistsError):
            build.publish_iso(src, dst)
        self.assertEqual(src.read_bytes(), b"live")
        self.assertEqual(dst.read_bytes(), b"previous")

    def test_publish_across_filesystems(self):
        src, dst = self.root/"generated.iso", self.root/"output.iso"
        src.write_bytes(b"live")
        with patch.object(build.os, "link", side_effect=OSError(errno.EXDEV, "different volumes")):
            build.publish_iso(src, dst)
        self.assertEqual(dst.read_bytes(), b"live")
        self.assertFalse(src.exists())

    def test_publish_same_filesystem(self):
        src, dst = self.root/"generated.iso", self.root/"output.iso"
        src.write_bytes(b"live")
        build.publish_iso(src, dst)
        self.assertEqual(dst.read_bytes(), b"live")
        self.assertFalse(src.exists())

    def test_live_integration(self):
        build.stage(self.root)
        tree = self.root/"includes.chroot"
        self.assertTrue((tree/"opt/sanuos/workspace.py").is_file())
        self.assertIn("Workspaces", home_model.applications(tree/"usr/share/applications")[0].name)
        self.assertTrue(ET.parse(tree/"usr/share/icons/hicolor/scalable/apps/sanuos-workspace.svg")
                        .getroot().tag.endswith("svg"))
        self.assertIn("sanuos-workspace.desktop", (tree/"opt/sanuos/layout.js").read_text())

    def test_retry_skips_rebuild_and_rejects_corruption(self):
        calls = []
        def fake(args, check):
            calls.append(args)
            dest = Path(args[-1])
            (dest / build.IMAGE_NAME).write_bytes(b"bad")
            (dest / "build-manifest.json").write_text("{}")
            (dest / "SHA256SUMS").write_text("invalid")
        with self.assertRaises(ValueError):
            transfer.retrieve(self.root, "20261218010101", fake)
        self.assertEqual([c[0] for c in calls], ["scp"])
        self.assertFalse(list(self.root.rglob("*.iso")))
        with self.assertRaises(ValueError):
            transfer.retrieve(self.root, "../", fake)


class WorkspaceTests(Temp):
    @classmethod
    def setUpClass(cls):
        cls.qt = W.QApplication.instance() or W.QApplication([])

    def window(self):
        win = workspace.Workspaces(self.path)
        self.addCleanup(win.close)
        win.show()
        self.qt.processEvents()
        return win

    def test_reopen_tasks_and_notes(self):
        w = self.window()
        w.register(self.project)
        w.task.setText("Test task")
        w.add_task()
        w.tasks.item(0).setCheckState(C.Qt.CheckState.Checked)
        w.notes.setPlainText("Notes for next session")
        w.register(self.root)
        w.list.setCurrentRow(1)
        self.assertEqual(w.notes.toPlainText(), "Notes for next session")
        w.toggle_pin()
        self.assertEqual(w.current, 0)
        w.close()
        copy = self.window()
        self.assertEqual(copy.notes.toPlainText(), "Notes for next session")
        self.assertIn("1/1", copy.inner.tabText(0))
        copy.search.setText("Space 1")
        self.assertTrue(copy.list.item(1).isHidden())

    def test_export_and_import(self):
        win = self.window()
        win.register(self.project)
        win.notes.setPlainText("සටහන්")
        dst = self.root / "export.json"
        with patch.object(W.QFileDialog, "getSaveFileName", return_value=(str(dst), "")):
            win.save()
        self.assertNotIn(str(self.project.name), dst.read_text(encoding="utf-8"))
        data = projects.restore(dst)
        self.assertEqual(data["notes"], "සටහන්")
        win.register(self.root, data)
        self.assertEqual(win.notes.toPlainText(), "සටහන්")

    def test_new_project_and_launch(self):
        w = self.window()
        with patch.object(W.QInputDialog, "getItem", return_value=("Web", True)), \
                patch.object(W.QInputDialog, "getText", return_value=("new site", True)), \
                patch.object(W.QFileDialog, "getExistingDirectory", return_value=str(self.root)):
            w.create()
        self.assertEqual(w.tasks.count(), 3)
        with patch.object(workspace.subprocess, "Popen") as spawn:
            w.open_tool("Pulse")
            self.assertEqual(spawn.call_args.args[0][-1], str(self.root/"new site"))
            self.assertNotIn("shell", spawn.call_args.kwargs)
