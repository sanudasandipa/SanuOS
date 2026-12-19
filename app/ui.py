"""Shared Afterglow window, theme, JSON export and headless test entry point."""
import json
from datetime import datetime, timezone
import sys

from qt import C, G, W

VERSION = "0.4.0"
Qt = C.Qt


def label(text="", role="", wrap=False):
    item = W.QLabel()
    item.setTextFormat(Qt.TextFormat.PlainText)
    item.setText(text)
    item.setWordWrap(wrap)
    item.setObjectName(role)
    return item


def button(title, handler, primary=False):
    item = W.QPushButton(title)
    item.setCursor(Qt.CursorShape.PointingHandCursor)
    item.clicked.connect(lambda checked=False: handler())
    if primary:
        item.setObjectName("primary")
    return item


def row(parent, *widgets):
    line = W.QHBoxLayout()
    for w in widgets:
        if w is None:
            line.addStretch()
        else:
            line.addWidget(w)
    parent.addLayout(line)
    return line


def panel(parent):
    frame = W.QFrame()
    frame.setObjectName("panel")
    parent.addWidget(frame)
    return W.QVBoxLayout(frame)


def table(columns):
    widget = W.QTableWidget(0, len(columns))
    widget.setHorizontalHeaderLabels(columns)
    widget.horizontalHeader().setSectionResizeMode(W.QHeaderView.ResizeMode.Stretch)
    widget.verticalHeader().hide()
    widget.setShowGrid(False)
    widget.setAlternatingRowColors(True)
    widget.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
    widget.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows)
    return widget


def fill(widget, values):
    sorting = widget.isSortingEnabled()
    widget.setSortingEnabled(False)
    widget.setRowCount(len(values))
    for r, items in enumerate(values):
        for col, value in enumerate(items):
            cell = W.QTableWidgetItem()
            cell.setData(Qt.ItemDataRole.DisplayRole, value if value is not None else "—")
            cell.setToolTip(str(value) if value is not None else "Unavailable")
            widget.setItem(r, col, cell)
    widget.setSortingEnabled(sorting)


class Window(W.QWidget):
    def __init__(self, name, title, sub):
        super().__init__()
        self.name = name
        self.setWindowTitle(title + " · SanuOS")
        self.setWindowIcon(G.QIcon.fromTheme("sanuos-" + name))
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setObjectName("root")
        self.setMinimumSize(540, 390)
        space = W.QApplication.primaryScreen().availableGeometry()
        self.resize(min(848, space.width()-36), min(656, space.height()-72))
        base = W.QVBoxLayout(self)
        base.setContentsMargins(18, 15, 18, 14)
        base.setSpacing(10)
        self.theme = button("Light mode", self.toggle)
        self.export = button("Export JSON", self.save)
        row(base, label(title, "title"), None, self.theme, self.export)
        base.addWidget(label(sub, "muted", True))
        self.tabs = W.QTabWidget()
        base.addWidget(self.tabs, 1)
        self.status = label("Ready", "muted", True)
        row(base, self.status, None, label("SanuOS   /   " + VERSION, "brand")).setStretch(0, 1)
        self.dark = self.palette().window().color().lightness() < 128
        self.style_ui()

    def page(self, title):
        scroll = W.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(W.QFrame.Shape.NoFrame)
        body = W.QWidget()
        content = W.QVBoxLayout(body)
        content.setContentsMargins(2, 10, 2, 2)
        content.setSpacing(10)
        scroll.setWidget(body)
        self.tabs.addTab(scroll, title)
        return content

    def toggle(self):
        self.dark = not self.dark
        self.style_ui()

    def style_ui(self):
        self.theme.setText("Light mode" if self.dark else "Dark mode")
        bg, field, ink, muted, edge, hover, accent = (
            ("#0a2024","#122f33","#f2faf6","#b6cfcb","#315459","#204449","#9cf1ce")
            if self.dark else
            ("#eff6f3","#ffffff","#102f32","#425f5b","#b9d1cb","#ddede7","#046349"))
        self.accent = accent
        self.setStyleSheet(f"""
          QWidget {{color:{ink}; background:{bg}; font-size:14px;}}
          QFrame#panel,QPlainTextEdit,QLineEdit,QTableWidget {{
              background:{field}; border:1px solid {edge}; border-radius:10px;}}
          QLabel {{background:transparent;}}
          QLabel#title {{font-size:25px; font-weight:700;}}
          QLabel#metric {{font-size:24px; font-weight:700;}}
          QLabel#brand {{font-weight:600; color:{accent};}}
          QLabel#muted {{color:{muted}; font-size:13px;}}
          QPushButton,QTabBar::tab {{border:1px solid {edge}; border-radius:8px;
              padding:8px 12px; background:{field};}}
          QTabBar::tab {{margin-right:5px;}}
          QPushButton:hover,QTabBar::tab:hover {{background:{hover};}}
          QPushButton#primary,QTabBar::tab:selected {{background:#9ceac6;color:#092d28;
              border-color:#9ceac6;font-weight:600;}}
          QPushButton:disabled,QPushButton#primary:disabled {{color:{'#7b9795' if self.dark else '#667976'};background:{bg};border-color:{edge};}}
          QPushButton:focus,QLineEdit:focus,QTableWidget:focus,QTabBar::tab:selected:focus {{
              border:2px solid #35aa88; padding:7px 11px;}}
          QLineEdit,QPlainTextEdit {{padding:8px; selection-background-color:#216852;selection-color:white;}}
          QTabWidget::pane {{border:0;}} QTableWidget {{alternate-background-color:{bg};}}
          QHeaderView::section {{color:{muted};background:{field};border:0;padding:6px;text-align:left;}}
          QTableWidget::item:selected {{background:#216852;color:white;}}
        """)

    def save(self):
        path, _ = W.QFileDialog.getSaveFileName(self, "Save local report",
                        f"sanuos-{self.name}.json", "JSON files (*.json)")
        if not path:
            return
        payload = {"version": VERSION, "tool": self.name,
                   "exported_utc": datetime.now(timezone.utc).isoformat(), **self.report()}
        data = (json.dumps(payload, indent=2, allow_nan=False, ensure_ascii=False) + "\n").encode()
        target = C.QSaveFile(path)
        if (not target.open(C.QIODevice.OpenModeFlag.WriteOnly)
                or target.write(data) != len(data) or not target.commit()):
            W.QMessageBox.warning(self, "Export failed", target.errorString())
        else:
            self.status.setText("Saved report locally")


def main(cls, name):
    app = W.QApplication(sys.argv[:1])
    app.setApplicationName("sanuos-" + name)
    app.setDesktopFileName("sanuos-" + name)
    window = cls()
    window.show()
    if "--smoke" in sys.argv:
        for i in range(window.tabs.count()):
            window.tabs.setCurrentIndex(i)
            app.processEvents()
        window.tabs.setCurrentIndex(0)
        if not window.dark:
            window.toggle()
        app.processEvents()
        if "--capture" in sys.argv and not window.grab().save(f"sanuos-{name}.png"):
            return 4
        C.QTimer.singleShot(40, app.quit)
    return app.exec()
