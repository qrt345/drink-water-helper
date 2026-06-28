"""设置面板：卡片式分组 + 动画开关，每项带说明。"""

from PySide6.QtCore import (
    Property, QEasingCurve, QPropertyAnimation, QRectF, Qt, QTime, Signal,
)
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QMessageBox, QPushButton, QScrollArea,
    QSpinBox, QTimeEdit, QVBoxLayout, QWidget,
)

from . import autostart, storage, theme


def _lerp_color(a: QColor, b: QColor, t: float) -> QColor:
    return QColor(
        int(a.red() + (b.red() - a.red()) * t),
        int(a.green() + (b.green() - a.green()) * t),
        int(a.blue() + (b.blue() - a.blue()) * t),
    )


class ToggleSwitch(QWidget):
    """药丸形动画开关，替代古板的方框复选框。"""

    toggled = Signal(bool)

    def __init__(self, checked=False):
        super().__init__()
        self._checked = bool(checked)
        self._pos = 1.0 if self._checked else 0.0
        self.setFixedSize(48, 28)
        self.setCursor(Qt.PointingHandCursor)
        self._anim = QPropertyAnimation(self, b"knob", self)
        self._anim.setDuration(theme.DURATION_FAST)
        self._anim.setEasingCurve(QEasingCurve.InOutCubic)

    def _get_knob(self):
        return self._pos

    def _set_knob(self, v):
        self._pos = v
        self.update()

    knob = Property(float, _get_knob, _set_knob)

    def isChecked(self):
        return self._checked

    def setChecked(self, on):
        on = bool(on)
        if on == self._checked:
            self._pos = 1.0 if on else 0.0
            self.update()
            return
        self._checked = on
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.setChecked(not self._checked)
            self.toggled.emit(self._checked)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(1, 1, self.width() - 2, self.height() - 2)
        track = _lerp_color(QColor(theme.COLOR_BG_TERTIARY), QColor(theme.COLOR_ACCENT), self._pos)
        p.setPen(Qt.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = r.height() - 6
        x = r.left() + 3 + (r.width() - d - 6) * self._pos
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(x, r.top() + 3, d, d))
        p.end()


class SettingsPanel(QWidget):
    saved = Signal(dict)

    def __init__(self, config: dict):
        super().__init__(None)
        self.config = dict(config)
        self.setWindowTitle("设置")
        self.setWindowFlags(Qt.Window | Qt.WindowStaysOnTopHint)
        self.setMinimumSize(420, 560)
        self.setStyleSheet(self._qss())
        self._build_ui()

    def _qss(self):
        return theme.base_qss() + f"""
            QWidget#root {{ background:{theme.COLOR_BG_PRIMARY}; }}
            QFrame#fieldCard {{
                background:{theme.COLOR_BG_SECONDARY};
                border:1px solid {theme.COLOR_BORDER_SUBTLE};
                border-radius:{theme.RADIUS_LG}px;
            }}
            QScrollArea {{ border:none; background:transparent; }}
            QScrollBar:vertical {{ background:transparent; width:8px; margin:2px; }}
            QScrollBar::handle:vertical {{ background:{theme.COLOR_BORDER_DEFAULT};
                border-radius:4px; min-height:30px; }}
            QScrollBar::add-line, QScrollBar::sub-line {{ height:0; }}
            QSpinBox {{ min-width:84px; }}
            QSpinBox::up-button, QSpinBox::down-button,
            QTimeEdit::up-button, QTimeEdit::down-button {{
                width:18px; border:none; background:{theme.COLOR_BG_SECONDARY};
            }}
            QSpinBox::up-button, QTimeEdit::up-button {{ border-top-right-radius:{theme.RADIUS_MD}px; }}
            QSpinBox::down-button, QTimeEdit::down-button {{ border-bottom-right-radius:{theme.RADIUS_MD}px; }}
            QSpinBox::up-button:hover, QSpinBox::down-button:hover,
            QTimeEdit::up-button:hover, QTimeEdit::down-button:hover {{
                background:{theme.COLOR_ACCENT_SUBTLE};
            }}
            QTimeEdit {{
                background:{theme.COLOR_BG_TERTIARY};
                border:1px solid {theme.COLOR_BORDER_DEFAULT};
                border-radius:{theme.RADIUS_MD}px; padding:5px 8px;
                font-size:{theme.TEXT_BASE}px; min-width:84px;
            }}
            QTimeEdit:focus {{ border-color:{theme.COLOR_ACCENT}; }}
        """

    def _card(self, title, desc, control, control_below=False):
        card = QFrame()
        card.setObjectName("fieldCard")
        if control_below:
            lay = QVBoxLayout(card)
            lay.setContentsMargins(theme.SPACE_4, theme.SPACE_4, theme.SPACE_4, theme.SPACE_4)
            lay.setSpacing(theme.SPACE_3)
            lay.addLayout(self._title_block(title, desc))
            lay.addWidget(control)
        else:
            lay = QHBoxLayout(card)
            lay.setContentsMargins(theme.SPACE_4, theme.SPACE_3, theme.SPACE_4, theme.SPACE_3)
            lay.setSpacing(theme.SPACE_4)
            lay.addLayout(self._title_block(title, desc), 1)
            lay.addWidget(control, 0, Qt.AlignRight | Qt.AlignVCenter)
        return card

    def _title_block(self, title, desc):
        box = QVBoxLayout()
        box.setSpacing(2)
        t = QLabel(title)
        t.setStyleSheet(f"font-size:{theme.TEXT_BASE}px;font-weight:600;color:{theme.COLOR_TEXT_PRIMARY};")
        d = QLabel(desc)
        d.setWordWrap(True)
        d.setStyleSheet(f"font-size:{theme.TEXT_SM}px;color:{theme.COLOR_TEXT_MUTED};")
        box.addWidget(t)
        box.addWidget(d)
        return box

    def _spin(self, lo, hi, step, val, suffix=""):
        sp = QSpinBox()
        sp.setRange(lo, hi)
        sp.setSingleStep(step)
        sp.setValue(int(val))
        if suffix:
            sp.setSuffix(suffix)
        sp.setButtonSymbols(QSpinBox.UpDownArrows)
        return sp

    def _time_edit(self, hhmm):
        te = QTimeEdit()
        te.setDisplayFormat("HH:mm")
        te.setTime(QTime.fromString(str(hhmm), "HH:mm"))
        return te

    def _build_ui(self):
        self.setObjectName("root")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(theme.SPACE_6, theme.SPACE_6, theme.SPACE_6, theme.SPACE_5)
        outer.setSpacing(theme.SPACE_4)

        # 头部
        head = QVBoxLayout()
        head.setSpacing(2)
        title = QLabel("设置")
        title.setStyleSheet(f"font-size:{theme.TEXT_2XL}px;font-weight:700;color:{theme.COLOR_TEXT_PRIMARY};")
        sub = QLabel("调成你习惯的喝水节奏")
        sub.setStyleSheet(f"font-size:{theme.TEXT_SM}px;color:{theme.COLOR_TEXT_SECONDARY};")
        head.addWidget(title)
        head.addWidget(sub)
        outer.addLayout(head)

        # 滚动区承载卡片
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        host = QWidget()
        host.setStyleSheet("background:transparent;")
        col = QVBoxLayout(host)
        col.setContentsMargins(0, 0, theme.SPACE_2, 0)
        col.setSpacing(theme.SPACE_3)

        self.interval = self._spin(1, 480, 5, self.config.get("reminder_interval_min", 60), " 分钟")
        col.addWidget(self._card(
            "提醒间隔",
            "每隔多久提醒你喝一次水。久坐建议 45–90 分钟，改完即时生效。",
            self.interval))

        # 提醒时段（活跃窗口）
        self.start_time = self._time_edit(self.config.get("active_start", "09:00"))
        self.end_time = self._time_edit(self.config.get("active_end", "22:00"))
        range_wrap = QWidget()
        range_row = QHBoxLayout(range_wrap)
        range_row.setContentsMargins(0, 0, 0, 0)
        range_row.setSpacing(theme.SPACE_3)
        range_row.addWidget(self.start_time)
        to = QLabel("到")
        to.setStyleSheet(f"color:{theme.COLOR_TEXT_SECONDARY};")
        range_row.addWidget(to)
        range_row.addWidget(self.end_time)
        range_row.addStretch()
        col.addWidget(self._card(
            "提醒时段",
            "只在这个时间段内按间隔提醒，段外不打扰。结束早于开始视为跨夜（如 22:00 到 07:00）。",
            range_wrap, control_below=True))

        # 仅工作日
        self.workdays_sw = ToggleSwitch(bool(self.config.get("workdays_only", False)))
        col.addWidget(self._card(
            "仅工作日提醒",
            "打开后只在周一到周五提醒，周末不打扰。",
            self.workdays_sw))

        self.goal = self._spin(200, 10000, 100, self.config.get("daily_goal_ml", 2000), " ml")
        col.addWidget(self._card(
            "每日目标",
            "一天计划喝多少水，水杯从空到满对应这个量。成人常见 1500–2500 ml。",
            self.goal))

        quick = (self.config.get("quick_amounts", [100, 200, 300]) + [100, 200, 300])[:3]
        self.q_inputs = []
        q_row = QHBoxLayout()
        q_row.setSpacing(theme.SPACE_2)
        for v in quick:
            sp = self._spin(10, 2000, 50, v, " ml")
            self.q_inputs.append(sp)
            q_row.addWidget(sp)
        q_wrap = QWidget()
        q_wrap.setLayout(q_row)
        col.addWidget(self._card(
            "快捷加水量",
            "挂件上三个快捷按钮各自加多少水，一口杯约 200–300 ml。",
            q_wrap, control_below=True))

        self.custom = self._spin(10, 2000, 50, self.config.get("custom_amount", 250), " ml")
        col.addWidget(self._card(
            "默认自定义量",
            "挂件自定义输入框默认填入的数值，方便一键加常喝的量。",
            self.custom))

        self.sound_sw = ToggleSwitch(bool(self.config.get("sound_on", True)))
        col.addWidget(self._card(
            "提醒提示音",
            "到点时播放一声轻提示音。关掉则只弹气泡，不出声。",
            self.sound_sw))

        self.autostart_sw = ToggleSwitch(autostart.is_enabled())
        col.addWidget(self._card(
            "开机自启动",
            "开机后自动启动喝水小助手（以打包后的 exe 版为准）。",
            self.autostart_sw))

        col.addStretch()
        scroll.setWidget(host)
        outer.addWidget(scroll, 1)

        # 底部按钮
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel = QPushButton("取消")
        cancel.clicked.connect(self.close)
        save = QPushButton("保存")
        save.setProperty("accent", "true")
        save.setMinimumWidth(88)
        save.clicked.connect(self._save)
        btn_row.addWidget(cancel)
        btn_row.addWidget(save)
        outer.addLayout(btn_row)

    def _save(self):
        self.config["reminder_interval_min"] = self.interval.value()
        self.config["active_start"] = self.start_time.time().toString("HH:mm")
        self.config["active_end"] = self.end_time.time().toString("HH:mm")
        self.config["workdays_only"] = self.workdays_sw.isChecked()
        self.config["daily_goal_ml"] = self.goal.value()
        self.config["quick_amounts"] = [sp.value() for sp in self.q_inputs]
        self.config["custom_amount"] = self.custom.value()
        self.config["sound_on"] = self.sound_sw.isChecked()

        want_autostart = self.autostart_sw.isChecked()
        ok = autostart.set_enabled(want_autostart)
        if not ok and want_autostart:
            QMessageBox.warning(self, "开机自启", "设置开机自启失败（可能权限不足）。其他设置已保存。")
        self.config["autostart"] = want_autostart and ok

        storage.save_config(self.config)
        self.saved.emit(self.config)
        self.close()
