"""悬浮水杯挂件：紧凑/展开两态 + 可拖动 + 置顶 + 贴边隐藏。

- 紧凑态：只显示玻璃杯 + 当前喝水量。桌面上平时的样子。
- 展开态：杯子下方露出快捷量按钮 + 自定义输入。单击挂件在两态间切换，点别处或加完水自动收回。
- 贴边隐藏：拖到屏幕上/左/右边缘吸附收成窄边，鼠标靠近滑出、离开滑回。双击/右键取消贴边。
"""

from PySide6.QtCore import (
    QEasingCurve, QEvent, QPoint, QPropertyAnimation, QRect, Qt, QTimer, Signal,
)
from PySide6.QtGui import QAction, QColor, QCursor
from PySide6.QtWidgets import (
    QApplication, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QLineEdit,
    QMenu, QPushButton, QVBoxLayout, QWidget,
)

from . import storage, theme
from .water_glass import WaterGlass

EDGE_THRESHOLD = 24
SLIVER = 8
REVEAL_BAND = 6
DRAG_THRESHOLD = 5     # 移动超过这个像素才算拖动，否则算点击


class FloatingWidget(QWidget):
    add_water = Signal(int)
    open_history = Signal()
    open_settings = Signal()
    quit_app = Signal()

    def __init__(self, config: dict):
        super().__init__(None)
        self.config = config
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)

        self._press_global = None
        self._drag_offset = None
        self._dragging = False
        self._unfolded = False         # 紧凑/展开
        self._reminder_mode = False    # 提醒期间挂起自动收回
        self.docked_edge = config.get("docked_edge", "none")
        self._expanded = self.docked_edge == "none"   # 贴边滑出状态

        self._pos_anim = QPropertyAnimation(self, b"pos", self)
        self._pos_anim.setDuration(theme.DURATION_NORMAL)
        self._pos_anim.setEasingCurve(QEasingCurve.InOutCubic)

        self._hover_timer = QTimer(self)
        self._hover_timer.setInterval(180)
        self._hover_timer.timeout.connect(self._poll_cursor)

        self._build_ui()
        self._restore_position()
        QApplication.instance().installEventFilter(self)
        if self.docked_edge != "none":
            QTimer.singleShot(0, lambda: self._apply_dock(self.docked_edge, animate=False))

    # ---------------- UI ----------------
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(theme.SPACE_3, theme.SPACE_3, theme.SPACE_3, theme.SPACE_3)
        root.setSpacing(0)
        # 窗口始终精确贴合可见内容：隐藏/显示控件时自动缩放，无需手动 resize
        root.setSizeConstraint(QVBoxLayout.SetFixedSize)

        self._card = QWidget(self)
        self._card.setObjectName("card")
        card_lay = QVBoxLayout(self._card)
        card_lay.setContentsMargins(theme.SPACE_4, theme.SPACE_4, theme.SPACE_4, theme.SPACE_4)
        card_lay.setSpacing(theme.SPACE_3)

        self.glass = WaterGlass(self._card, diameter=120)
        glass_row = QHBoxLayout()
        glass_row.addStretch()
        glass_row.addWidget(self.glass)
        glass_row.addStretch()
        card_lay.addLayout(glass_row)

        # ---- 展开态控件容器（紧凑态隐藏）----
        self._controls = QWidget(self._card)
        ctl = QVBoxLayout(self._controls)
        ctl.setContentsMargins(0, 0, 0, 0)
        ctl.setSpacing(theme.SPACE_3)

        self.hint_label = QLabel("今天加油喝水 💧")
        self.hint_label.setAlignment(Qt.AlignCenter)
        self.hint_label.setStyleSheet(
            f"font-size:{theme.TEXT_SM}px;color:{theme.COLOR_TEXT_MUTED};"
        )
        ctl.addWidget(self.hint_label)

        self._quick_row = QHBoxLayout()
        self._quick_row.setSpacing(theme.SPACE_2)
        ctl.addLayout(self._quick_row)
        self._rebuild_quick_buttons()

        custom_row = QHBoxLayout()
        custom_row.setSpacing(theme.SPACE_2)
        self.custom_input = QLineEdit()
        self.custom_input.setPlaceholderText("自定义 ml")
        self.custom_input.setText(str(self.config.get("custom_amount", 250)))
        self.custom_input.returnPressed.connect(self._add_custom)
        add_btn = QPushButton("加水")
        add_btn.setProperty("accent", "true")
        add_btn.clicked.connect(self._add_custom)
        custom_row.addWidget(self.custom_input, 1)
        custom_row.addWidget(add_btn)
        ctl.addLayout(custom_row)

        card_lay.addWidget(self._controls)
        self._controls.setVisible(False)

        self._shadow = QGraphicsDropShadowEffect(self)
        self._shadow.setBlurRadius(32)
        self._shadow.setOffset(0, 8)
        self._shadow.setColor(QColor(0, 0, 0, 160))
        self._card.setGraphicsEffect(self._shadow)
        self._apply_card_style(False)   # 紧凑态：无背景无边框

        root.addWidget(self._card)

        # 玻璃杯当拖动手柄：转发按下/拖动/释放/双击给挂件本体（按钮/输入框照常接收点击）
        self.glass.pressed.connect(self._begin_drag)
        self.glass.moved.connect(self._update_drag)
        self.glass.released.connect(self._end_drag)
        self.glass.double_clicked.connect(self._glass_double)

        self.adjustSize()

    def _apply_card_style(self, panel: bool):
        """panel=True 展开态显示深色面板底；False 紧凑态全透明只剩玻璃杯。"""
        if panel:
            bg = (f"background:{theme.COLOR_BG_PRIMARY};"
                  f"border:1px solid {theme.COLOR_BORDER_DEFAULT};")
        else:
            bg = "background:transparent;border:none;"
        self._card.setStyleSheet(theme.base_qss() + f"""
            #card {{ {bg} border-radius:{theme.RADIUS_XL}px; }}
        """)
        self._shadow.setEnabled(panel)

    def _rebuild_quick_buttons(self):
        while self._quick_row.count():
            item = self._quick_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for amt in self.config.get("quick_amounts", [100, 200, 300]):
            b = QPushButton(f"+{amt}")
            b.clicked.connect(lambda _=False, a=amt: self._on_quick(int(a)))
            self._quick_row.addWidget(b)

    def _on_quick(self, amount):
        self.add_water.emit(amount)
        self.set_unfolded(False)

    def _add_custom(self):
        try:
            amt = int(self.custom_input.text())
        except ValueError:
            return
        if amt > 0:
            self.add_water.emit(amt)
            self.set_unfolded(False)

    # ---------------- 紧凑/展开 ----------------
    def set_unfolded(self, on: bool):
        if on == self._unfolded:
            return
        self._unfolded = on
        self._controls.setVisible(on)
        self._apply_card_style(on)
        # 布局 SetFixedSize 会自动把窗口缩放到贴合可见控件，这里只需展开后校正位置
        if on:
            QTimer.singleShot(0, self._keep_on_screen)

    def toggle_unfold(self):
        self.set_unfolded(not self._unfolded)

    def _keep_on_screen(self):
        geo = self._screen_geo()
        x = min(max(self.x(), geo.left() + 4), geo.right() - self.width() - 4)
        y = self.y()
        if y + self.height() > geo.bottom() - 4:
            y = geo.bottom() - self.height() - 4
        y = max(geo.top() + 4, y)
        if (x, y) != (self.x(), self.y()):
            self.move(x, y)

    # ---------------- 数据刷新 ----------------
    def refresh(self):
        goal = max(1, int(self.config.get("daily_goal_ml", 2000)))
        total = storage.today_total()
        self.glass.set_text(total, goal)
        self.glass.set_level(min(1.0, total / goal))
        if total >= goal:
            self.hint_label.setText("今日达标，干得漂亮 🎉")
        else:
            self.hint_label.setText(f"还差 {goal - total} ml")

    def apply_config(self, config: dict):
        self.config = config
        self._rebuild_quick_buttons()
        self.custom_input.setText(str(config.get("custom_amount", 250)))
        self.refresh()

    # ---------------- 位置与停靠 ----------------
    def _screen_geo(self) -> QRect:
        scr = self.screen()
        if not scr and self.windowHandle():
            scr = self.windowHandle().screen()
        if scr:
            return scr.availableGeometry()
        return QRect(0, 0, 1920, 1040)

    def _restore_position(self):
        pos = self.config.get("widget_pos")
        geo = self._screen_geo()
        if pos and isinstance(pos, list) and len(pos) == 2:
            self.move(int(pos[0]), int(pos[1]))
        else:
            self.move(geo.right() - self.width() - 40, geo.top() + 80)

    def _save_position(self):
        self.config["widget_pos"] = [self.x(), self.y()]
        self.config["docked_edge"] = self.docked_edge
        storage.save_config(self.config)

    def _shown_pos(self, edge) -> QPoint:
        geo = self._screen_geo()
        if edge == "left":
            return QPoint(geo.left(), self.y())
        if edge == "right":
            return QPoint(geo.right() - self.width() + 1, self.y())
        if edge == "top":
            return QPoint(self.x(), geo.top())
        return self.pos()

    def _hidden_pos(self, edge) -> QPoint:
        geo = self._screen_geo()
        if edge == "left":
            return QPoint(geo.left() - self.width() + SLIVER, self.y())
        if edge == "right":
            return QPoint(geo.right() - SLIVER, self.y())
        if edge == "top":
            return QPoint(self.x(), geo.top() - self.height() + SLIVER)
        return self.pos()

    def _animate_to(self, target: QPoint, then=None):
        self._pos_anim.stop()
        try:
            self._pos_anim.finished.disconnect()
        except RuntimeError:
            pass
        self._pos_anim.setStartValue(self.pos())
        self._pos_anim.setEndValue(target)
        if then:
            self._pos_anim.finished.connect(then)
        self._pos_anim.start()

    def _detect_edge(self) -> str:
        geo = self._screen_geo()
        if self.x() <= geo.left() + EDGE_THRESHOLD:
            return "left"
        if self.x() + self.width() >= geo.right() - EDGE_THRESHOLD:
            return "right"
        if self.y() <= geo.top() + EDGE_THRESHOLD:
            return "top"
        return "none"

    def _apply_dock(self, edge, animate=True):
        self.set_unfolded(False)       # 贴边一律收成紧凑
        self.docked_edge = edge
        self._expanded = False
        target = self._hidden_pos(edge)
        if animate:
            self._animate_to(target)
        else:
            self.move(target)
        self._hover_timer.start()
        self._save_position()

    def undock(self):
        if self.docked_edge == "none":
            return
        self._hover_timer.stop()
        self.docked_edge = "none"
        self._expanded = True
        geo = self._screen_geo()
        x = min(max(self.x(), geo.left() + 8), geo.right() - self.width() - 8)
        y = min(max(self.y(), geo.top() + 8), geo.bottom() - self.height() - 8)
        self._animate_to(QPoint(x, y), then=self._save_position)

    def _expand(self, then=None):
        if self.docked_edge == "none":
            if then:
                then()
            return
        self._expanded = True
        self._animate_to(self._shown_pos(self.docked_edge), then=then)

    def _collapse(self):
        if self.docked_edge == "none":
            return
        self._expanded = False
        self._animate_to(self._hidden_pos(self.docked_edge))

    def _poll_cursor(self):
        if self.docked_edge == "none":
            self._hover_timer.stop()
            return
        if self._reminder_mode:
            return
        c = QCursor.pos()
        if self._expanded:
            grace = self.frameGeometry().adjusted(-6, -6, 6, 6)
            if not grace.contains(c):
                self._collapse()
        else:
            shown = QRect(self._shown_pos(self.docked_edge), self.size())
            edge = self.docked_edge
            geo = self._screen_geo()
            near = False
            if edge == "left":
                near = c.x() <= geo.left() + REVEAL_BAND and shown.top() <= c.y() <= shown.bottom()
            elif edge == "right":
                near = c.x() >= geo.right() - REVEAL_BAND and shown.top() <= c.y() <= shown.bottom()
            elif edge == "top":
                near = c.y() <= geo.top() + REVEAL_BAND and shown.left() <= c.x() <= shown.right()
            if near:
                self._expand()

    # ---------------- 提醒联动 ----------------
    def sliver_anchor(self) -> QRect:
        """贴边态：返回边缘窄边的矩形，供会话气泡贴着它冒出（挂件不滑出）。"""
        geo = self._screen_geo()
        if self.docked_edge == "left":
            return QRect(geo.left(), self.y(), SLIVER, self.height())
        if self.docked_edge == "right":
            return QRect(geo.right() - SLIVER, self.y(), SLIVER, self.height())
        if self.docked_edge == "top":
            return QRect(self.x(), geo.top(), self.width(), SLIVER)
        return self.frameGeometry()

    def prompt_add_water(self):
        """自由态提醒：直接原地展开加水控件并置顶，不弹会话气泡。"""
        self.show()
        self.set_unfolded(True)
        self.raise_()
        self.activateWindow()

    def open_main_unfolded(self):
        """点击贴边气泡后：取消贴边 + 展开加水控件 + 置顶。"""
        self._reminder_mode = False
        self.show()
        self.undock()
        self.set_unfolded(True)
        self.raise_()
        self.activateWindow()

    def settle_after_reminder(self):
        self._reminder_mode = False

    # ---------------- 鼠标交互（玻璃杯手柄 + 窗口边距都走这套） ----------------
    def _begin_drag(self, gp):
        self._press_global = gp
        self._drag_offset = gp - self.pos()
        self._dragging = False

    def _update_drag(self, gp):
        if self._drag_offset is None:
            return
        if not self._dragging and (gp - self._press_global).manhattanLength() < DRAG_THRESHOLD:
            return
        self._dragging = True
        if self.docked_edge != "none":
            self.docked_edge = "none"
            self._expanded = True
            self._hover_timer.stop()
        self._pos_anim.stop()
        self.move(gp - self._drag_offset)

    def _end_drag(self):
        if self._drag_offset is None:
            return
        was_dragging = self._dragging
        self._drag_offset = None
        self._press_global = None
        self._dragging = False
        if was_dragging:
            edge = self._detect_edge()
            if edge != "none":
                self._apply_dock(edge)
            else:
                self._save_position()
        else:
            # 单击挂件本体：紧凑→展开。已展开时点本体不收回（收起靠点外面/加完水）。
            if self.docked_edge == "none" and not self._unfolded:
                self.set_unfolded(True)

    def _glass_double(self):
        if self.docked_edge != "none":
            self.undock()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._begin_drag(event.globalPosition().toPoint())
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            self._update_drag(event.globalPosition().toPoint())
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._end_drag()
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if self.docked_edge != "none":
            self.undock()
        super().mouseDoubleClickEvent(event)

    def eventFilter(self, obj, event):
        # 展开态点击挂件以外区域 → 收回紧凑
        if (event.type() == QEvent.MouseButtonPress and self._unfolded
                and self.docked_edge == "none"):
            gp = QCursor.pos()
            if not self.frameGeometry().contains(gp):
                self.set_unfolded(False)
        return super().eventFilter(obj, event)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet(theme.base_qss() + f"""
            QMenu {{ background:{theme.COLOR_BG_ELEVATED}; border:1px solid {theme.COLOR_BORDER_DEFAULT};
                     border-radius:{theme.RADIUS_MD}px; padding:4px; }}
            QMenu::item {{ padding:6px 18px; border-radius:{theme.RADIUS_SM}px; }}
            QMenu::item:selected {{ background:{theme.COLOR_ACCENT}; color:#06222f; }}
        """)
        act_hist = QAction("今日记录", self)
        act_hist.triggered.connect(self.open_history.emit)
        act_set = QAction("设置", self)
        act_set.triggered.connect(self.open_settings.emit)
        menu.addAction(act_hist)
        menu.addAction(act_set)
        if self.docked_edge != "none":
            act_undock = QAction("取消贴边", self)
            act_undock.triggered.connect(self.undock)
            menu.addAction(act_undock)
        menu.addSeparator()
        act_quit = QAction("退出", self)
        act_quit.triggered.connect(self.quit_app.emit)
        menu.addAction(act_quit)
        menu.exec(event.globalPos())
