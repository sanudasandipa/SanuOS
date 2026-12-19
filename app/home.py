"""SanuOS Home. A native Qt launcher with a searchable desktop controls page."""
import subprocess
import sys
from pathlib import Path

import home_model as model
from qt import C, G, W
from ui import VERSION
Qt, QEvent, QSize, QTimer, QRectF = C.Qt, C.QEvent, C.QSize, C.QTimer, C.QRectF
QColor, QIcon, QKeySequence = G.QColor, G.QIcon, G.QKeySequence
QLinearGradient, QPainter, QPainterPath = G.QLinearGradient, G.QPainter, G.QPainterPath
QPixmap, QShortcut = G.QPixmap, G.QShortcut
QApplication, QFrame, QHBoxLayout, QLabel = W.QApplication, W.QFrame, W.QHBoxLayout, W.QLabel
QLineEdit, QListWidget, QListWidgetItem = W.QLineEdit, W.QListWidget, W.QListWidgetItem
QPushButton, QVBoxLayout, QWidget = W.QPushButton, W.QVBoxLayout, W.QWidget

HERE = Path(__file__).resolve().parent
PHOTO = model.WALL if model.WALL.exists() else HERE.parent/"image/Afterglow.png"


class Banner(QFrame):
    def __init__(self):
        super().__init__()
        self.photo = QPixmap(str(PHOTO))
        self.setFixedHeight(116)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 12, 24, 12)
        layout.setSpacing(1)
        title = QLabel("SanuOS")
        title.setStyleSheet("color:#ffffff; font-size:32px; font-weight:700;")
        layout.addWidget(title)
        edition = QLabel("DEVELOPER EDITION    /    " + VERSION)
        edition.setStyleSheet("color:#b8f5d6; font-size:11px; letter-spacing:1px; font-weight:600;")
        layout.addWidget(edition)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.rect()), 14, 14)
        painter.setClipPath(clip)
        painter.fillRect(self.rect(), QColor("#173537"))
        if not self.photo.isNull():
            scaled = self.photo.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                       Qt.TransformationMode.SmoothTransformation)
            painter.drawPixmap((self.width()-scaled.width())//2,
                               int((self.height()-scaled.height())*.39), scaled)
        shadow = QLinearGradient(0, 0, self.width()*.7, 0)
        shadow.setColorAt(0, QColor(3, 23, 27, 230))
        shadow.setColorAt(1, QColor(3, 23, 27, 0))
        painter.fillRect(self.rect(), shadow)
        painter.end()


class Home(QWidget):
    def __init__(self):
        super().__init__()
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setWindowTitle("SanuOS Home")
        self.setWindowIcon(QIcon.fromTheme("sanuos-home", QIcon(str(HERE.parent / "image/sanuos-home.svg"))))
        self.setMinimumSize(480, 340)
        space = QApplication.primaryScreen().availableGeometry()
        self.resize(min(670, space.width()-40), min(594, space.height()-70))
        self.banner = Banner()
        self.apps = model.applications()
        if sys.platform == "win32":
            self.apps = [model.Entry(title, str(HERE.parent / "image" / f"sanuos-{name}.svg"), hint,
                         (sys.executable, str(HERE / (name + ".py"))))
                         for title, name, hint in (("SanuOS Workspaces", "workspace", "Create projects and plan tasks"),
                                                   ("Project Pulse", "pulse", "Compare local CPU profiles"),
                                                   ("System Information", "info", "View system resources"))]
        self.settings = model.controls()
        self.tabs = []
        self.row_items = []
        self.page = 0
        self.dark = self.palette().window().color().lightness() < 128
        layout = QVBoxLayout(self)
        layout.setContentsMargins(17, 16, 17, 14)
        layout.setSpacing(11)
        layout.addWidget(self.banner)
        bar = QHBoxLayout()
        for i, name in enumerate(("Applications", "Quick settings")):
            tab = QPushButton(name)
            tab.setCheckable(True)
            tab.setCursor(Qt.CursorShape.PointingHandCursor)
            tab.clicked.connect(lambda _, n=i: self.choose(n))
            bar.addWidget(tab)
            self.tabs.append(tab)
        bar.addStretch()
        self.count = QLabel()
        bar.addWidget(self.count)
        layout.addLayout(bar)
        self.query = QLineEdit()
        self.query.setClearButtonEnabled(True)
        self.query.setMaxLength(256)
        self.query.setAccessibleName("Search applications or controls")
        self.query.textChanged.connect(self.refresh)
        self.query.returnPressed.connect(self.activate)
        layout.addWidget(self.query)
        self.results = QListWidget()
        self.results.setUniformItemSizes(True)
        self.results.setIconSize(QSize(30, 30))
        self.results.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.results.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.results.setSpacing(2)
        self.results.itemClicked.connect(lambda _: self.activate())
        self.results.installEventFilter(self)
        self.query.installEventFilter(self)
        layout.addWidget(self.results, 1)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        for key, action in (("Ctrl+1", lambda: self.choose(0)), ("Ctrl+2", lambda: self.choose(1)),
                            ("Ctrl+K", self.query.setFocus), ("Escape", self.close)):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(action)
        self.style_ui()
        self.choose(0)

    def style_ui(self):
        bg, field, ink, muted, line, hover = (
            ("#0c2024","#142e32","#f0faf6","#b3c8c5","#305155","#1e4143") if self.dark else
            ("#f4f7f3","#ffffff","#102c2b","#44635b","#c9dad4","#dcece5"))
        self.setStyleSheet(f"""
            QWidget {{ color:{ink}; font-family:'Noto Sans'; font-size:14px; }}
            Home {{ background:{bg}; }}
            QLabel {{ color:{muted}; font-size:12px; background:transparent; }}
            QPushButton {{ border-radius:9px; border:1px solid {line}; padding:7px 13px; }}
            QPushButton:hover {{ background:{hover}; }}
            QPushButton:checked {{ color:#0b302d; background:#a3ecc9; border:1px solid #a3ecc9; }}
            QPushButton:focus {{ border:2px solid #579f87; }}
            QLineEdit {{ background:{field}; border:1px solid {line}; border-radius:10px; padding:10px; }}
            QLineEdit:focus {{ border:2px solid #56b994; padding:9px; }}
            QListWidget {{ background:{bg}; border:none; outline:none; }}
            QListWidget::item {{ border-radius:8px; padding-left:9px; }}
            QListWidget::item:hover {{ background:{hover}; }}
            QListWidget::item:selected {{ background:#235851; color:#fff; }}
        """)

    def choose(self, page):
        self.page = page
        for i, button in enumerate(self.tabs):
            button.setChecked(i == page)
        self.query.setPlaceholderText("Search settings and wallpapers" if page else "Search applications")
        self.query.clear()
        self.query.setFocus()
        self.refresh()

    def refresh(self):
        self.row_items = model.search(self.settings if self.page else self.apps, self.query.text())
        self.results.clear()
        for entry in self.row_items:
            icon = (QIcon(entry.icon) if Path(entry.icon).is_absolute() else
                    QIcon.fromTheme(entry.icon, QIcon.fromTheme("application-x-executable")))
            item = QListWidgetItem(icon, "  " + entry.name + "     ·     " + entry.hint)
            item.setSizeHint(QSize(1, 46))
            item.setToolTip(entry.hint)
            self.results.addItem(item)
        self.count.setText(f"{len(self.row_items)} results")
        if self.row_items:
            self.results.setCurrentRow(0)
        self.status.setText("↑ ↓  Select     Enter  Open     Ctrl+1 / 2  Switch tabs     Esc  Close"
                            if self.row_items else "No matches. Try a shorter search or switch tabs.")

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress:
            key = event.key()
            if obj is self.query and key in (Qt.Key.Key_Down, Qt.Key.Key_Up):
                step = 1 if key == Qt.Key.Key_Down else -1
                if self.row_items:
                    self.results.setCurrentRow((self.results.currentRow()+step) % len(self.row_items))
                return True
            if obj is self.results and key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self.activate()
                return True
        return super().eventFilter(obj, event)

    def activate(self):
        row = self.results.currentRow()
        if row < 0 or row >= len(self.row_items):
            return
        item = self.row_items[row]
        try:
            if sys.platform == "win32" and self.page:
                self.status.setText("Desktop controls are available in the SanuOS Plasma session.")
                return
            if item.command[0].startswith("/usr/bin/plasma-apply-"):
                result = subprocess.run(item.command, capture_output=True, text=True, timeout=6)
                if result.returncode:
                    self.status.setText((result.stderr or result.stdout or "KDE could not apply this choice.")[:145])
                    return
                if item.command[0].endswith("colorscheme"):
                    self.dark = item.command[1] == "BreezeDark"
                    self.style_ui()
                self.status.setText("Applied " + item.name)
                return
            subprocess.Popen(item.command, start_new_session=True)
            self.close()
        except (OSError, subprocess.TimeoutExpired) as exc:
            self.status.setText(str(exc))


def main():
    app = QApplication(sys.argv[:1])
    app.setApplicationName("sanuos-home")
    app.setDesktopFileName("sanuos-home")
    home = Home()
    home.show()
    if "--smoke" in sys.argv:
        app.processEvents()
        if home.banner.photo.isNull():
            return 2
        home.choose(1)
        home.query.setText("dark")
        if len(home.row_items) != 1:
            return 3
        if "--capture" in sys.argv:
            home.choose(0)
            app.processEvents()
            if not home.grab().save("sanuos-home.png"):
                return 4
        QTimer.singleShot(20, app.quit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
