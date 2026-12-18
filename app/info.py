"""System Information, with read-only sampling, process list and snapshot export."""
from collections import deque
from datetime import datetime, timezone
import sys

from metrics import Sampler, human, processes, read_system_info
from qt import C, G, W
import ui


def pct(value):
    return "—" if value is None else f"{value:.1f}%"


class Plot(W.QWidget):
    def __init__(self, owner, key):
        super().__init__()
        self.owner = owner
        self.values = deque(maxlen=60)
        self.setAccessibleName(key + " utilization, last 60 samples")
        self.setMinimumHeight(60)
        self.setMaximumHeight(110)
        self.setSizePolicy(W.QSizePolicy.Policy.Expanding, W.QSizePolicy.Policy.Expanding)

    def paintEvent(self, event):
        p = G.QPainter(self)
        try:
            p.setRenderHint(G.QPainter.RenderHint.Antialiasing)
            color = G.QColor(self.owner.accent)
            color.setAlpha(60)
            p.setPen(color)
            w, h = self.width()-4, self.height()-6
            for y in (3, 3+h//2, 3+h):
                p.drawLine(2, y, w+2, y)
            color.setAlpha(255)
            p.setPen(G.QPen(color, 2.5))
            prev = None
            for i, value in enumerate(self.values, 60-len(self.values)):
                if value is None:
                    prev = None
                    continue
                point = C.QPointF(2+w*i/59, 3+h*(1-value/100))
                if prev is not None:
                    p.drawLine(prev, point)
                else:
                    p.drawPoint(point)
                prev = point
        finally:
            p.end()


class Info(ui.Window):
    def __init__(self, sampler=None):
        super().__init__("info", "System Information",
                         "Read-only monitoring  /  2-second samples  /  Last 60 readings")
        self.sampler = sampler or Sampler()
        self.export.setToolTip("Save the latest resource readings without process names or identifiers.")
        self.paused = False
        self.rows = []
        self.cards = {}
        page = self.page("Overview")
        cards = W.QHBoxLayout()
        page.addLayout(cards, 1)
        for key, text in (("cpu", "CPU"), ("memory", "Memory"), ("disk", "Root filesystem")):
            card = ui.panel(cards)
            card.addWidget(ui.label(text, "muted"))
            number = ui.label("—", "metric")
            plot = Plot(self, text)
            hint = ui.label("", "muted", True)
            card.addWidget(number)
            card.addWidget(plot, 1)
            card.addWidget(hint)
            self.cards[key] = (number, plot, hint)
        stats = ui.panel(page)
        self.extra = []
        for name in ("Network in / out", "Swap used", "Uptime"):
            field = ui.label()
            self.extra.append(field)
            ui.row(stats, ui.label(name, "muted"), None, field)
        self.pause = ui.button("Pause updates", self.toggle_pause)
        ui.row(page, ui.label("Network totals exclude loopback.", "muted"), None, self.pause)
        page = self.page("Processes")
        self.query = W.QLineEdit()
        self.query.setAccessibleName("Filter processes")
        self.query.setPlaceholderText("Filter by name or PID")
        self.query.setClearButtonEnabled(True)
        self.query.textChanged.connect(self.filter_rows)
        self.count = ui.label("", "muted")
        ui.row(page, self.query, self.count)
        self.tasks = ui.table(["PID", "Name", "State", "RSS (MiB)"])
        self.tasks.setMinimumHeight(172)
        self.tasks.setAccessibleName("Running processes")
        self.tasks.setSortingEnabled(True)
        self.tasks.sortItems(3, C.Qt.SortOrder.DescendingOrder)
        page.addWidget(self.tasks, 1)
        page.addWidget(ui.label("RSS is resident memory. Shared pages may appear in several processes.", "muted", True))
        page = self.page("System details")
        self.details = W.QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setAccessibleName("System details")
        page.addWidget(self.details)
        self.timer = C.QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(2000)
        self.tabs.currentChanged.connect(self.refresh_page)
        self.refresh()

    def refresh_page(self, index=None):
        if self.tabs.currentIndex() == 1:
            if not self.paused or not self.rows:
                self.rows = processes(self.sampler.proc)
                self.filter_rows()
        elif self.tabs.currentIndex() == 2:
            info = read_system_info(self.sampler.root, self.sampler.proc)
            self.details.setPlainText("\n\n".join(f"{k}    {v}" for k, v in info.items()))

    def filter_rows(self):
        query = self.query.text().casefold()
        rows = [(pid, name, state, round(rss/1048576, 1) if rss is not None else None)
                for pid, name, state, rss in self.rows
                if query in name.casefold() or query in str(pid)]
        bar = self.tasks.verticalScrollBar()
        pos = bar.value()
        ui.fill(self.tasks, rows)
        bar.setValue(pos)
        self.count.setText(f"{len(rows)} of {len(self.rows)}" if self.rows else "No process data")

    def toggle_pause(self):
        self.paused = not self.paused
        self.pause.setText("Resume updates" if self.paused else "Pause updates")
        if self.paused:
            self.timer.stop()
            self.status.setText("Paused")
        else:
            self.sampler.last = None
            self.refresh()
            self.timer.start()

    def refresh(self):
        data = self.latest = self.sampler.sample()
        self.stamp = datetime.now(timezone.utc).isoformat()
        for key, (number, plot, hint) in self.cards.items():
            number.setText(pct(data[key]))
            plot.values.append(data[key])
            plot.update()
            if key == "cpu":
                hint.setText("All logical CPUs" if data[key] is not None else "Waiting for data")
            else:
                stem = "ram" if key == "memory" else "disk"
                hint.setText(f"{human(data[stem+'_used_bytes'])} of {human(data[stem+'_bytes'])}"
                             if data[key] is not None else "Unavailable")
        rx, tx = data["rx_bytes_s"], data["tx_bytes_s"]
        self.extra[0].setText(" / ".join(human(v)+"/s" if v is not None else "—" for v in (rx, tx)))
        self.extra[1].setText("Disabled" if data["swap_bytes"] == 0 else human(data["swap_used_bytes"]))
        up = data["uptime_s"]
        self.extra[2].setText(f"{up//86400}d  {up//3600%24}h  {up//60%60}m" if up is not None else "—")
        self.status.setText("Live  ·  " + datetime.now().strftime("%H:%M:%S")
                            if data["ram_bytes"] is not None else "Limited data  ·  Linux /proc unavailable")
        if self.tabs.currentIndex() == 1:
            self.refresh_page()

    def report(self):
        return {"sampled_utc": self.stamp, "resources": self.latest}


if __name__ == "__main__":
    sys.exit(ui.main(Info, "info"))
