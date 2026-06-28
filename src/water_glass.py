"""自绘玻璃杯：水位从空到满的波浪动画。

画成一只微微收口的玻璃平底杯（上宽下窄 + 圆底 + 杯口椭圆 + 竖向高光），
水面带椭圆meniscus和持续荡漾的波浪。对外 set_level(target) 平滑过渡水位，
level 取值 0.0–1.0 = 当日总量 / 每日目标。
"""

import math

from PySide6.QtCore import (
    Property, QEasingCurve, QPoint, QPointF, QPropertyAnimation, QRectF, Qt,
    QTimer, Signal,
)
from PySide6.QtGui import (
    QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen,
)
from PySide6.QtWidgets import QWidget

from . import theme


class WaterGlass(QWidget):
    full_reached = Signal()
    # 玻璃杯作为挂件的拖动手柄：把鼠标事件转发给挂件本体
    pressed = Signal(QPoint)
    moved = Signal(QPoint)
    released = Signal()
    double_clicked = Signal()

    def __init__(self, parent=None, diameter=120):
        super().__init__(parent)
        self._size = diameter
        self.setFixedSize(diameter, int(diameter * 1.12))
        self.setAttribute(Qt.WA_TranslucentBackground)

        self._level = 0.0
        self._target = 0.0
        self._phase = 0.0
        self._was_full = False
        self._cur = 0          # 当前喝水量（杯内显示）
        self._goal = 2000

        self._anim = QPropertyAnimation(self, b"level", self)
        self._anim.setDuration(theme.DURATION_SLOW)
        self._anim.setEasingCurve(QEasingCurve.OutBack)

        self._wave_timer = QTimer(self)
        self._wave_timer.setInterval(16)
        self._wave_timer.timeout.connect(self._tick)
        self._wave_timer.start()

    # ---- level 可动画属性 ----
    def _get_level(self):
        return self._level

    def _set_level(self, v):
        self._level = max(0.0, min(1.0, v))
        self.update()

    level = Property(float, _get_level, _set_level)

    def set_text(self, current: int, goal: int):
        self._cur = int(current)
        self._goal = max(1, int(goal))
        self.update()

    # ---- 拖动手柄：事件转发给挂件 ----
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.pressed.emit(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            self.moved.emit(event.globalPosition().toPoint())

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.released.emit()

    def mouseDoubleClickEvent(self, event):
        self.double_clicked.emit()

    def set_level(self, target: float, animate: bool = True):
        self._target = max(0.0, min(1.0, target))
        if animate:
            self._anim.stop()
            self._anim.setStartValue(self._level)
            self._anim.setEndValue(self._target)
            self._anim.start()
        else:
            self._set_level(self._target)
        if self._target >= 1.0 and not self._was_full:
            self._was_full = True
            self.full_reached.emit()
        elif self._target < 1.0:
            self._was_full = False

    def _tick(self):
        self._phase += 0.08
        if self._phase > math.tau:
            self._phase -= math.tau
        if self._level > 0.001:
            self.update()

    # ---- 玻璃杯几何 ----
    def _geo(self):
        w = self.width()
        h = self.height()
        top_y = h * 0.12          # 杯口
        bot_y = h * 0.96          # 杯底
        cx = w / 2
        top_half = w * 0.40       # 杯口半宽（上宽）
        bot_half = w * 0.32       # 杯底半宽（下窄）
        rim_h = w * 0.12          # 杯口椭圆高度
        return cx, top_y, bot_y, top_half, bot_half, rim_h

    def _half_at(self, y, top_y, bot_y, top_half, bot_half):
        if bot_y == top_y:
            return top_half
        frac = (y - top_y) / (bot_y - top_y)
        frac = max(0.0, min(1.0, frac))
        return top_half + (bot_half - top_half) * frac

    def _body_path(self, cx, top_y, bot_y, top_half, bot_half):
        rb = (bot_half) * 0.45     # 杯底圆角
        path = QPainterPath()
        path.moveTo(cx - top_half, top_y)
        path.lineTo(cx - bot_half, bot_y - rb)
        path.quadTo(cx - bot_half, bot_y, cx - bot_half + rb, bot_y)
        path.lineTo(cx + bot_half - rb, bot_y)
        path.quadTo(cx + bot_half, bot_y, cx + bot_half, bot_y - rb)
        path.lineTo(cx + top_half, top_y)
        # 顶部用杯口椭圆下半弧收口
        return path

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, top_y, bot_y, top_half, bot_half, rim_h = self._geo()

        body = self._body_path(cx, top_y, bot_y, top_half, bot_half)
        body.closeSubpath()

        # 玻璃杯身：极淡的玻璃质感填充
        glass_fill = QColor(255, 255, 255, 16)
        p.setPen(Qt.NoPen)
        p.fillPath(body, glass_fill)

        # 水体（裁剪在杯身内）
        p.save()
        p.setClipPath(body)
        water_top_y = top_y + (bot_y - top_y) * (1.0 - self._level)
        if self._level > 0.001:
            half_w = self._half_at(water_top_y, top_y, bot_y, top_half, bot_half)
            amp = 3.5 * min(1.0, self._level * 3)

            wave = QPainterPath()
            wave.moveTo(cx - half_w - 4, water_top_y)
            steps = 44
            span = (half_w + 4) * 2
            for i in range(steps + 1):
                px = cx - half_w - 4 + span * i / steps
                py = water_top_y + amp * math.sin(self._phase + i / steps * math.tau * 1.6)
                wave.lineTo(px, py)
            wave.lineTo(cx + half_w + 4, bot_y + 4)
            wave.lineTo(cx - half_w - 4, bot_y + 4)
            wave.closeSubpath()

            grad = QLinearGradient(QPointF(0, water_top_y), QPointF(0, bot_y))
            grad.setColorAt(0.0, QColor(theme.COLOR_WATER_TOP))
            grad.setColorAt(
                1.0,
                QColor(theme.COLOR_WATER_DEEP if self._level > 0.66 else theme.COLOR_WATER_BOTTOM),
            )
            p.fillPath(wave, grad)

            # 第二层错相位波浪
            wave2 = QPainterPath()
            wave2.moveTo(cx - half_w - 4, water_top_y)
            for i in range(steps + 1):
                px = cx - half_w - 4 + span * i / steps
                py = water_top_y + amp * 0.55 * math.sin(-self._phase * 1.3 + i / steps * math.tau * 2.2)
                wave2.lineTo(px, py)
            wave2.lineTo(cx + half_w + 4, bot_y + 4)
            wave2.lineTo(cx - half_w - 4, bot_y + 4)
            wave2.closeSubpath()
            light = QColor(theme.COLOR_WATER_TOP)
            light.setAlpha(64)
            p.fillPath(wave2, light)

            # 水面椭圆（meniscus），让水面有立体感
            surf = QColor(theme.COLOR_WATER_TOP)
            surf.setAlpha(150)
            p.setBrush(surf)
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(cx, water_top_y), half_w, rim_h * 0.45)
        p.restore()

        # 竖向高光（玻璃反光），裁剪在杯身内
        p.save()
        p.setClipPath(body)
        hl = QColor(255, 255, 255, 40)
        p.setPen(Qt.NoPen)
        p.setBrush(hl)
        p.drawRoundedRect(QRectF(cx - top_half * 0.72, top_y + rim_h * 0.6,
                                 top_half * 0.22, (bot_y - top_y) * 0.7), 6, 6)
        p.restore()

        # 杯身描边
        pen = QPen(QColor(theme.COLOR_ACCENT))
        pen.setWidthF(2.0)
        edge = QColor(theme.COLOR_ACCENT)
        edge.setAlpha(150 if self._level >= 1.0 else 110)
        pen.setColor(edge)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(body)

        # 杯口椭圆（开口）
        rim = QColor(theme.COLOR_WATER_TOP)
        rim.setAlpha(170)
        pen.setColor(rim)
        pen.setWidthF(2.2)
        p.setPen(pen)
        p.drawEllipse(QPointF(cx, top_y), top_half, rim_h * 0.5)

        # 杯内计量数：当前量大字 + 目标小字，带描边保证任意背景下可读
        fam = theme.FONT_FAMILY.split(",")[0].strip()
        mid = (top_y + bot_y) / 2
        big = QFont(fam)
        big.setPixelSize(int(self.width() * 0.20))
        big.setWeight(QFont.DemiBold)
        small = QFont(fam)
        small.setPixelSize(int(self.width() * 0.10))
        self._text_outlined(p, QRectF(0, mid - self.width() * 0.18, self.width(),
                                      self.width() * 0.20), big, str(self._cur))
        self._text_outlined(p, QRectF(0, mid + self.width() * 0.04, self.width(),
                                      self.width() * 0.13), small, f"/ {self._goal} ml",
                            muted=True)

        p.end()

    def _text_outlined(self, p, rect, font, text, muted=False):
        p.setFont(font)
        p.setPen(QColor(0, 0, 0, 130))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            p.drawText(rect.translated(dx, dy), Qt.AlignCenter, text)
        p.setPen(QColor("#dbeaf6") if muted else QColor("#ffffff"))
        p.drawText(rect, Qt.AlignCenter, text)
