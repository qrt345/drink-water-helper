"""历史记录面板：今日进度 + 今日明细（可删）+ 近 7 日柱状。"""

from datetime import date

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from . import storage, theme


class BarChart(QWidget):
    """近 7 日每日总量柱状图，自绘。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(140)
        self._data = []      # [(date_iso, total)]
        self._goal = 2000

    def set_data(self, data, goal):
        self._data = data
        self._goal = max(1, goal)
        self.update()

    def paintEvent(self, event):
        if not self._data:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        h = self.height()
        pad_bottom = 22
        pad_top = 8
        n = len(self._data)
        slot = w / n
        bar_w = slot * 0.5
        max_val = max(self._goal, max((t for _, t in self._data), default=0)) or 1

        for i, (iso, total) in enumerate(self._data):
            cx = slot * i + slot / 2
            bh = (h - pad_bottom - pad_top) * (total / max_val)
            x = cx - bar_w / 2
            y = h - pad_bottom - bh
            reached = total >= self._goal
            color = QColor(theme.COLOR_SUCCESS if reached else theme.COLOR_ACCENT)
            if total == 0:
                color = QColor(theme.COLOR_BORDER_DEFAULT)
            p.setPen(Qt.NoPen)
            p.setBrush(color)
            p.drawRoundedRect(x, y, bar_w, max(bh, 2), 4, 4)

            # 日期标签（取日）
            p.setPen(QColor(theme.COLOR_TEXT_MUTED))
            day = iso[5:]  # MM-DD
            label = "今天" if iso == date.today().isoformat() else day
            p.drawText(int(slot * i), h - pad_bottom + 2, int(slot), pad_bottom,
                       Qt.AlignHCenter | Qt.AlignVCenter, label)
        p.end()


class HistoryPanel(QWidget):
    closed = Signal()

    def __init__(self, config: dict):
        super().__init__(None)
        self.config = config
        self.setWindowTitle("喝水记录")
        self.setWindowFlags(Qt.Window | Qt.WindowStaysOnTopHint)
        self.setMinimumSize(360, 520)
        self.setStyleSheet(theme.base_qss() + f"background:{theme.COLOR_BG_PRIMARY};")
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(theme.SPACE_6, theme.SPACE_6, theme.SPACE_6, theme.SPACE_6)
        root.setSpacing(theme.SPACE_4)

        title = QLabel("今日喝水")
        title.setStyleSheet(f"font-size:{theme.TEXT_XL}px;font-weight:600;")
        root.addWidget(title)

        self.progress_label = QLabel()
        self.progress_label.setStyleSheet(
            f"font-size:{theme.TEXT_2XL}px;font-weight:700;color:{theme.COLOR_ACCENT};"
        )
        root.addWidget(self.progress_label)

        self.sub_label = QLabel()
        self.sub_label.setStyleSheet(f"font-size:{theme.TEXT_SM}px;color:{theme.COLOR_TEXT_SECONDARY};")
        root.addWidget(self.sub_label)

        # 今日明细（滚动）
        detail_title = QLabel("今日明细")
        detail_title.setStyleSheet(f"font-size:{theme.TEXT_BASE}px;font-weight:600;margin-top:8px;")
        root.addWidget(detail_title)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setStyleSheet("background:transparent;")
        self._list_host = QWidget()
        self._list_lay = QVBoxLayout(self._list_host)
        self._list_lay.setContentsMargins(0, 0, 0, 0)
        self._list_lay.setSpacing(theme.SPACE_2)
        self._list_lay.addStretch()
        self._scroll.setWidget(self._list_host)
        root.addWidget(self._scroll, 1)

        chart_title = QLabel("近 7 日")
        chart_title.setStyleSheet(f"font-size:{theme.TEXT_BASE}px;font-weight:600;")
        root.addWidget(chart_title)
        self.chart = BarChart()
        root.addWidget(self.chart)

        self.refresh()

    def refresh(self):
        goal = max(1, int(self.config.get("daily_goal_ml", 2000)))
        recs = storage.load_records()
        total = storage.today_total(recs)
        pct = min(100, round(total / goal * 100))
        self.progress_label.setText(f"{total} ml")
        self.sub_label.setText(f"目标 {goal} ml · 完成 {pct}%")

        # 清空旧明细
        while self._list_lay.count() > 1:
            item = self._list_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        entries = storage.today_entries(recs)
        today_key = date.today().isoformat()
        if not entries:
            empty = QLabel("还没有记录，喝一杯吧 💧")
            empty.setStyleSheet(f"color:{theme.COLOR_TEXT_MUTED};font-size:{theme.TEXT_SM}px;")
            self._list_lay.insertWidget(0, empty)
        else:
            for idx, e in enumerate(entries):
                self._list_lay.insertWidget(idx, self._make_row(today_key, idx, e))

        self.chart.set_data(storage.last_n_days_totals(7, recs), goal)

    def _make_row(self, day_key, idx, entry):
        row = QFrame()
        row.setStyleSheet(
            f"background:{theme.COLOR_BG_SECONDARY};border-radius:{theme.RADIUS_MD}px;"
        )
        lay = QHBoxLayout(row)
        lay.setContentsMargins(theme.SPACE_3, theme.SPACE_2, theme.SPACE_2, theme.SPACE_2)
        t = QLabel(entry["time"])
        t.setStyleSheet(f"color:{theme.COLOR_TEXT_MUTED};font-size:{theme.TEXT_SM}px;")
        amt = QLabel(f"+{entry['amount']} ml")
        amt.setStyleSheet(f"font-size:{theme.TEXT_BASE}px;font-weight:600;")
        dele = QPushButton("删除")
        dele.setFixedWidth(56)
        dele.clicked.connect(lambda _=False, i=idx: self._delete(day_key, i))
        lay.addWidget(t)
        lay.addStretch()
        lay.addWidget(amt)
        lay.addWidget(dele)
        return row

    def _delete(self, day_key, idx):
        storage.delete_record(day_key, idx)
        self.refresh()
        self.changed()

    # 由 main 注入：删改后刷新挂件
    def changed(self):
        pass

    def closeEvent(self, event):
        self.closed.emit()
        super().closeEvent(event)
