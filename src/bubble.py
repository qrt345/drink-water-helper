"""提醒会话气泡：从挂件旁冒出，带指向挂件的小尾巴。

文案「该喝水咯」，整块可点——单击气泡就唤起主挂件去选喝水量。几秒后自动淡出。
show_for(anchor, edge) 根据挂件位置和停靠边决定落点与尾巴方向。
"""

from PySide6.QtCore import (
    QEasingCurve, QPointF, QPropertyAnimation, QRect, Qt, QTimer, Signal,
)
from PySide6.QtGui import QColor, QPainter, QPolygonF
from PySide6.QtWidgets import (
    QGraphicsDropShadowEffect, QLabel, QVBoxLayout, QWidget,
)

from . import theme

TAIL = 12
AUTO_HIDE_MS = 9000


class ReminderBubble(QWidget):
    open_main_requested = Signal()   # 单击气泡 → 唤起主挂件选水量
    dismissed = Signal()             # 气泡关闭（点掉/自动淡出）

    def __init__(self):
        super().__init__(None)
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setCursor(Qt.PointingHandCursor)

        self._tail_dir = "up"
        self._build_ui()

        self._fade = QPropertyAnimation(self, b"windowOpacity", self)
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.dismiss)

    def _build_ui(self):
        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(0, 0, 0, 0)

        card = QWidget(self)
        card.setObjectName("card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(theme.SPACE_4, theme.SPACE_4, theme.SPACE_4, theme.SPACE_3)
        lay.setSpacing(theme.SPACE_1)

        title = QLabel("该喝水咯 💧")
        title.setStyleSheet(
            f"font-size:{theme.TEXT_LG}px;font-weight:600;color:{theme.COLOR_TEXT_PRIMARY};"
        )
        hint = QLabel("点我去喝水")
        hint.setStyleSheet(
            f"font-size:{theme.TEXT_SM}px;color:{theme.COLOR_ACCENT};"
        )
        lay.addWidget(title)
        lay.addWidget(hint)

        card.setStyleSheet(f"""
            #card {{
                background: {theme.COLOR_BG_ELEVATED};
                border: 1px solid {theme.COLOR_BORDER_DEFAULT};
                border-radius: {theme.RADIUS_LG}px;
            }}
            QLabel {{ background: transparent; }}
        """)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 150))
        card.setGraphicsEffect(shadow)

        self._card = card
        self._root.addWidget(card)

    def _margins_for_tail(self):
        m = [theme.SPACE_2, theme.SPACE_2, theme.SPACE_2, theme.SPACE_2]  # l,t,r,b
        if self._tail_dir == "up":
            m[1] += TAIL
        elif self._tail_dir == "down":
            m[3] += TAIL
        elif self._tail_dir == "left":
            m[0] += TAIL
        elif self._tail_dir == "right":
            m[2] += TAIL
        return m

    def show_for(self, anchor: QRect, edge: str):
        if edge == "left":
            self._tail_dir = "left"
        elif edge == "right":
            self._tail_dir = "right"
        else:
            self._tail_dir = "up"

        self._root.setContentsMargins(*self._margins_for_tail())
        self.adjustSize()
        w, h = self.width(), self.height()

        gap = 4
        if self._tail_dir == "left":
            x = anchor.right() + gap
            y = anchor.center().y() - h // 2
        elif self._tail_dir == "right":
            x = anchor.left() - w - gap
            y = anchor.center().y() - h // 2
        else:
            x = anchor.center().x() - w // 2
            y = anchor.bottom() + gap

        screen = self.screen().availableGeometry() if self.screen() else QRect(0, 0, 1920, 1080)
        x = max(screen.left() + 4, min(x, screen.right() - w - 4))
        y = max(screen.top() + 4, min(y, screen.bottom() - h - 4))
        self.move(int(x), int(y))

        self.setWindowOpacity(0.0)
        self.show()
        self.raise_()
        self._fade.stop()
        try:
            self._fade.finished.disconnect()
        except RuntimeError:
            pass
        self._fade.setDuration(theme.DURATION_NORMAL)
        self._fade.setEasingCurve(QEasingCurve.OutCubic)
        self._fade.setStartValue(0.0)
        self._fade.setEndValue(1.0)
        self._fade.start()
        self._hide_timer.start(AUTO_HIDE_MS)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.open_main_requested.emit()
            self.dismiss()
        super().mousePressEvent(event)

    def dismiss(self):
        self._hide_timer.stop()
        if not self.isVisible():
            return
        self._fade.stop()
        try:
            self._fade.finished.disconnect()
        except RuntimeError:
            pass
        self._fade.setDuration(theme.DURATION_NORMAL)
        self._fade.setStartValue(self.windowOpacity())
        self._fade.setEndValue(0.0)
        self._fade.finished.connect(self._after_fade_out)
        self._fade.start()

    def _after_fade_out(self):
        self.hide()
        self.dismissed.emit()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor(theme.COLOR_BG_ELEVATED))
        pen = p.pen()
        pen.setColor(QColor(theme.COLOR_BORDER_DEFAULT))
        p.setPen(pen)

        r = self._card.geometry()
        tri = QPolygonF()
        cx = r.center().x()
        cy = r.center().y()
        if self._tail_dir == "up":
            tri.append(QPointF(cx - TAIL, r.top()))
            tri.append(QPointF(cx + TAIL, r.top()))
            tri.append(QPointF(cx, r.top() - TAIL))
        elif self._tail_dir == "down":
            tri.append(QPointF(cx - TAIL, r.bottom()))
            tri.append(QPointF(cx + TAIL, r.bottom()))
            tri.append(QPointF(cx, r.bottom() + TAIL))
        elif self._tail_dir == "left":
            tri.append(QPointF(r.left(), cy - TAIL))
            tri.append(QPointF(r.left(), cy + TAIL))
            tri.append(QPointF(r.left() - TAIL, cy))
        elif self._tail_dir == "right":
            tri.append(QPointF(r.right(), cy - TAIL))
            tri.append(QPointF(r.right(), cy + TAIL))
            tri.append(QPointF(r.right() + TAIL, cy))
        p.drawPolygon(tri)
        p.end()
