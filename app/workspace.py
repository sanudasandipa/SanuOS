"""SanuOS Workspaces. Local catalog, project actions and portable task boards."""
from pathlib import Path
import sqlite3
import subprocess
import sys

from qt import C, G, W
import projects
import ui

Qt = C.Qt
ERRORS = (OSError, ValueError, sqlite3.Error, RuntimeError)


class Workspaces(ui.Window):
    def __init__(self, database=None):
        super().__init__("workspace", "Workspaces", "Organize your projects, track tasks and compare CPU profiles.")
        self.store = projects.Catalog(database or projects.database_path())
        self.current = None
        self.dirty = False
        self.loading = False
        self.timer = C.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.flush)
        self.export.setText("Export board")
        self.export.setToolTip("Save notes, tasks and pin state. Source files stay in the project folder.")
        page = self.page("Projects")
        self.search = W.QLineEdit()
        self.search.setPlaceholderText("Find a project")
        self.search.setAccessibleName("Find a project by name or path")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter_list)
        ui.row(page, self.search, ui.button("New project", self.create, True),
               ui.button("Add folder", self.add), ui.button("Import board", self.load_board))
        split = W.QHBoxLayout()
        page.addLayout(split, 1)
        self.list = W.QListWidget()
        self.list.setAccessibleName("Project folders")
        self.list.setMinimumWidth(150)
        self.list.setSizePolicy(W.QSizePolicy.Policy.Preferred, W.QSizePolicy.Policy.Ignored)
        self.list.setMaximumWidth(218)
        self.list.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.list.currentRowChanged.connect(self.switch)
        split.addWidget(self.list, 1)
        self.stack = W.QStackedWidget()
        self.stack.setMinimumWidth(370)
        self.stack.setMinimumHeight(356)
        split.addWidget(self.stack, 3)
        welcome = W.QWidget()
        empty = W.QVBoxLayout(welcome)
        empty.setContentsMargins(20, 12, 12, 12)
        empty.addStretch()
        empty.addWidget(ui.label("GET STARTED", "brand"))
        empty.addWidget(ui.label("Your first workspace", "title", True))
        empty.addWidget(ui.label("Create a Python or web project, or add a folder you already use.",
                                 "", True))
        empty.addSpacing(14)
        empty.addWidget(ui.label("Keep your work", "brand"))
        empty.addWidget(ui.label("Live sessions reset on reboot. Save your source folder and exported board on persistent storage.", "muted", True))
        empty.addStretch()
        welcome.setSizePolicy(W.QSizePolicy.Policy.Ignored, W.QSizePolicy.Policy.Ignored)
        self.stack.addWidget(welcome)
        self.detail = W.QWidget()
        self.stack.addWidget(self.detail)
        self.detail.setSizePolicy(W.QSizePolicy.Policy.Preferred, W.QSizePolicy.Policy.Ignored)
        self.stack.setSizePolicy(W.QSizePolicy.Policy.Expanding, W.QSizePolicy.Policy.Ignored)
        body = W.QVBoxLayout(self.detail)
        body.setContentsMargins(6, 0, 0, 0)
        self.name_field = ui.label("", "metric")
        self.name_field.setSizePolicy(W.QSizePolicy.Policy.Ignored, W.QSizePolicy.Policy.Preferred)
        self.pin = ui.button("Pin", self.toggle_pin)
        ui.row(body, self.name_field, self.pin, ui.button("Locate", self.locate),
               ui.button("Forget", self.forget)).setStretch(0, 1)
        self.tags = ui.label("", "brand", True)
        body.addWidget(self.tags)
        self.path = W.QLineEdit()
        self.path.setReadOnly(True)
        self.path.setAccessibleName("Project path")
        body.addWidget(self.path)
        self.launchers = {}
        links = W.QHBoxLayout()
        body.addLayout(links)
        for title in ("Files", "Terminal", "Edit", "Pulse"):
            btn = ui.button(title, lambda t=title: self.open_tool(t), title == "Pulse")
            self.launchers[title] = btn
            links.addWidget(btn)
        self.inner = W.QTabWidget()
        self.inner.setMinimumHeight(168)
        self.inner.setSizePolicy(W.QSizePolicy.Policy.Expanding, W.QSizePolicy.Policy.Ignored)
        body.addWidget(self.inner, 1)
        tasks_page = W.QWidget()
        tasks_layout = W.QVBoxLayout(tasks_page)
        tasks_layout.setContentsMargins(0, 8, 0, 0)
        self.task = W.QLineEdit()
        self.task.setMaxLength(240)
        self.task.setPlaceholderText("What comes next?")
        self.task.setAccessibleName("New task")
        self.task.returnPressed.connect(self.add_task)
        ui.row(tasks_layout, self.task, ui.button("Add", self.add_task),
               ui.button("Remove", self.remove_task))
        self.tasks = W.QListWidget()
        self.tasks.setMinimumHeight(76)
        self.tasks.setAccessibleName("Project tasks, press Space to mark done")
        self.tasks.itemChanged.connect(self.changed)
        tasks_layout.addWidget(self.tasks)
        self.notes = W.QPlainTextEdit()
        self.notes.setMinimumHeight(95)
        self.notes.setAccessibleName("Project notes")
        self.notes.setPlaceholderText("Write notes here. They save automatically in this session.")
        self.notes.textChanged.connect(self.changed)
        self.inner.addTab(tasks_page, "Tasks")
        self.inner.addTab(self.notes, "Notes")
        guide = self.page("Help")
        for heading, detail in [
            ("Open a project", "Ctrl+N creates a new directory. Ctrl+O adds an existing folder. Ctrl+K searches the catalog. Pin a favorite to keep it at the top."),
            ("Work with the desktop", "Files opens Dolphin. Terminal starts Konsole in the project. Edit opens a recognized entry file in Kate. Pulse opens the selected folder without starting a scan. The Windows preview supports Files and Pulse."),
            ("Take your board with you", "Tasks and notes save automatically to this account. Export board saves a plain JSON file with notes and tasks, which may be sensitive. Save source files separately. Import into a folder that is not listed yet."),
            ("Recover a missing folder", "Use Locate to reconnect a moved folder. Forget removes the catalog entry, tasks and notes while keeping project files intact.")]:
            box = ui.panel(guide)
            box.addWidget(ui.label(heading, "brand"))
            box.addWidget(ui.label(detail, "", True))
        guide.addStretch()
        for key, action in (("Ctrl+K", self.focus_search), ("Ctrl+O", self.add), ("Ctrl+N", self.create)):
            G.QShortcut(G.QKeySequence(key), self).activated.connect(action)
        self.reload()

    def style_ui(self):
        super().style_ui()
        field, edge = ("#122f33", "#315459") if self.dark else ("#ffffff", "#b9d1cb")
        self.setStyleSheet(self.styleSheet() + f"""
            QListWidget {{background:{field}; border:1px solid {edge}; border-radius:9px; padding:4px;}}
            QListWidget::item {{padding:8px; border-radius:6px;}}
            QListWidget::item:selected {{background:#216852; color:white;}}
            QListWidget:focus {{border:2px solid #35aa88; padding:3px;}}
        """)

    def focus_search(self):
        self.tabs.setCurrentIndex(0)
        self.search.setFocus()
        self.search.selectAll()

    def reload(self, key=None):
        self.entries = self.store.entries()
        self.list.blockSignals(True)
        self.list.clear()
        self.search.clear()
        selected = 0
        for pos, (ident, folder, board, _) in enumerate(self.entries):
            title = ("★  " if board["pinned"] else "") + (folder.name or str(folder))
            item = W.QListWidgetItem(title)
            item.setToolTip(str(folder))
            self.list.addItem(item)
            if ident == key:
                selected = pos
        self.current = None
        self.list.setCurrentRow(selected if self.entries else -1)
        self.list.blockSignals(False)
        self.switch(self.list.currentRow())

    def filter_list(self):
        text = self.search.text().casefold()
        for i in range(self.list.count()):
            self.list.item(i).setHidden(text not in str(self.entries[i][1]).casefold())
        count = sum(not self.list.item(i).isHidden() for i in range(self.list.count()))
        if not self.dirty:
            self.status.setText(f"{count} matching projects" if text else "Ready")

    def switch(self, index):
        if not self.flush():
            self.list.blockSignals(True)
            self.list.setCurrentRow(self.current)
            self.list.blockSignals(False)
            return
        self.current = index if index >= 0 else None
        self.stack.setCurrentIndex(int(index >= 0))
        self.export.setEnabled(index >= 0)
        if index < 0:
            self.status.setText("Choose a project or add a folder.")
            return
        self.loading = True
        _, folder, board, _ = self.entries[index]
        title = folder.name or str(folder)
        self.name_field.setText(title if len(title) <= 18 else title[:17] + "…")
        self.name_field.setToolTip(str(folder))
        self.path.setText(str(folder))
        self.path.setCursorPosition(0)
        self.pin.setText("Unpin" if board["pinned"] else "Pin")
        try:
            available = projects.actions(folder)
            self.tags.setText("   /   ".join(projects.identify(folder)) or "Local folder")
        except OSError:
            available = {}
            self.tags.setText("Folder missing   /   Use Locate to reconnect")
        for tool, btn in self.launchers.items():
            btn.setEnabled(tool in available or (tool == "Files" and folder.is_dir()))
        self.notes.setPlainText(board["notes"])
        self.tasks.clear()
        self.task.clear()
        for task in board["tasks"]:
            self.insert_task(task["text"], task["done"])
        self.loading = False
        self.progress()
        self.status.setText("Live session  ·  Export your board before rebooting." if Path("/etc/sanuos-release").exists()
                            else "Saved locally for this account")

    def insert_task(self, text, done=False):
        item = W.QListWidgetItem(text)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(Qt.CheckState.Checked if done else Qt.CheckState.Unchecked)
        self.tasks.addItem(item)

    def add_task(self):
        text = self.task.text().strip()
        if not text:
            return
        if self.tasks.count() >= 200:
            self.status.setText("Limit reached. Remove a task before adding another.")
            return
        self.insert_task(text)
        self.task.clear()
        self.changed()

    def remove_task(self):
        if self.tasks.currentRow() >= 0:
            self.tasks.takeItem(self.tasks.currentRow())
            self.changed()

    def progress(self):
        total = self.tasks.count()
        done = sum(self.tasks.item(i).checkState() == Qt.CheckState.Checked for i in range(total))
        self.inner.setTabText(0, f"Tasks   {done}/{total}")

    def changed(self, *_):
        if self.loading or self.current is None:
            return
        self.dirty = True
        self.progress()
        self.status.setText("Saving…")
        self.timer.start(350)

    def board(self):
        tasks = [{"text": self.tasks.item(i).text(),
                  "done": self.tasks.item(i).checkState() == Qt.CheckState.Checked}
                 for i in range(self.tasks.count())]
        return {"tasks": tasks, "notes": self.notes.toPlainText(),
                "pinned": self.entries[self.current][2]["pinned"]}

    def report(self):
        return {"schema": "sanuos.workspace.v1", "board": self.board()}

    def flush(self):
        self.timer.stop()
        if not self.dirty:
            return True
        i = self.current
        key, folder, _, revision = self.entries[i]
        data = self.board()
        try:
            revision = self.store.update(key, revision, data)
        except ERRORS as e:
            self.status.setText("Unsaved changes. " + str(e))
            return False
        self.entries[i] = key, folder, data, revision
        self.dirty = False
        self.status.setText("Saved locally")
        return True

    def toggle_pin(self):
        if self.flush():
            key, _, board, _ = self.entries[self.current]
            board["pinned"] = not board["pinned"]
            self.changed()
            if self.flush():
                self.reload(key)

    def register(self, folder, board=None):
        if not self.flush():
            return
        try:
            self.reload(self.store.add(folder, board))
        except sqlite3.IntegrityError:
            self.status.setText("Already listed. Import boards into unlisted folders.")
        except ERRORS as exc:
            self.status.setText(str(exc))

    def create(self):
        if not self.flush():
            return
        kind, ok = W.QInputDialog.getItem(self, "New project", "Starter", list(projects.TEMPLATES), 0, False)
        if not ok:
            return
        name, ok = W.QInputDialog.getText(self, "New project", "Name of the new folder")
        if not ok:
            return
        parent = W.QFileDialog.getExistingDirectory(self, "Choose parent directory")
        if parent:
            try:
                folder = projects.create(parent, name, kind)
                steps = {"Python": "Review main.py in the editor", "Web": "Customize index.html and style.css",
                         "Empty": "Add your first source file"}
                self.register(folder, {"notes": "", "pinned": False, "tasks": [
                    {"text": steps[kind], "done": False},
                    {"text": "Open Pulse and run a baseline scan", "done": False},
                    {"text": "Export this board before rebooting", "done": False}]})
            except ERRORS as e:
                self.status.setText(str(e))

    def add(self):
        folder = W.QFileDialog.getExistingDirectory(self, "Add project folder")
        if folder:
            self.register(folder)

    def load_board(self):
        path, _ = W.QFileDialog.getOpenFileName(self, "Import board", "", "Workspace JSON (*.json)")
        if not path:
            return
        try:
            board = projects.restore(path)
            folder = W.QFileDialog.getExistingDirectory(self, "Choose an unlisted project folder")
            if folder:
                self.register(folder, board)
        except ERRORS as exc:
            self.status.setText(str(exc))

    def locate(self):
        path = W.QFileDialog.getExistingDirectory(self, "Reconnect to a folder")
        if path and self.flush():
            key, _, board, rev = self.entries[self.current]
            try:
                self.store.update(key, rev, board, Path(path))
                self.reload(key)
            except ERRORS as exc:
                self.status.setText(str(exc))

    def forget(self):
        key, folder, _, _ = self.entries[self.current]
        if W.QMessageBox.question(self, "Forget workspace?",
                "Remove this workspace, notes and tasks from the catalog? Project files will remain on disk.",
                W.QMessageBox.StandardButton.Yes | W.QMessageBox.StandardButton.No,
                W.QMessageBox.StandardButton.No) == W.QMessageBox.StandardButton.Yes and self.flush():
            try:
                self.store.forget(key, self.entries[self.current][3])
                self.reload()
            except ERRORS as exc:
                self.status.setText(str(exc))

    def open_tool(self, tool):
        folder = self.entries[self.current][1]
        try:
            if tool == "Files" and sys.platform == "win32":
                if not G.QDesktopServices.openUrl(C.QUrl.fromLocalFile(str(folder))):
                    raise OSError("Could not open folder.")
            else:
                args = projects.actions(folder).get(tool)
                if not args:
                    raise OSError("Tool or file unavailable.")
                subprocess.Popen(args, start_new_session=True)
            self.status.setText("Opened " + tool)
        except ERRORS as exc:
            self.status.setText(str(exc))

    def closeEvent(self, event):
        if self.flush() or W.QMessageBox.question(
                self, "Unsaved workspace", "Close and discard unsaved edits? Choose No to export them first.",
                W.QMessageBox.StandardButton.Yes | W.QMessageBox.StandardButton.No,
                W.QMessageBox.StandardButton.No) == W.QMessageBox.StandardButton.Yes:
            self.timer.stop()
            self.store.db.close()
            super().closeEvent(event)
        else:
            event.ignore()


if __name__ == "__main__":
    def make_window():
        window = Workspaces(":memory:" if "--smoke" in sys.argv else None)
        if "--smoke" in sys.argv:
            window.register(Path(__file__).resolve().parent)
            if window.current is None:
                raise RuntimeError("In-memory catalog test failed")
        return window
    sys.exit(ui.main(make_window, "workspace"))
