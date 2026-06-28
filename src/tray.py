"""系统托盘：图标 + 右键菜单 + 气泡通知。图标缺失时用代码画一个水滴。"""

import os

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from . import paths, theme


def _fallback_icon() -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    path = QPainterPath()
    path.moveTo(32, 8)
    path.cubicTo(50, 30, 52, 44, 32, 56)
    path.cubicTo(12, 44, 14, 30, 32, 8)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(theme.COLOR_ACCENT))
    p.drawPath(path)
    p.setBrush(QColor(theme.COLOR_WATER_TOP))
    p.drawEllipse(24, 34, 12, 12)
    p.end()
    return QIcon(pm)


def app_icon() -> QIcon:
    ico = paths.resource_path(os.path.join("assets", "icon.ico"))
    if os.path.exists(ico):
        icon = QIcon(ico)
        if not icon.isNull():
            return icon
    return _fallback_icon()


class Tray(QObject):
    toggle_widget = Signal()
    open_history = Signal()
    open_settings = Signal()
    quit_app = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.icon = app_icon()
        self.tray = QSystemTrayIcon(self.icon, parent)
        self.tray.setToolTip("喝水小助手")

        menu = QMenu()
        menu.setStyleSheet(theme.base_qss() + f"""
            QMenu {{ background:{theme.COLOR_BG_ELEVATED}; border:1px solid {theme.COLOR_BORDER_DEFAULT};
                     border-radius:{theme.RADIUS_MD}px; padding:4px; }}
            QMenu::item {{ padding:6px 18px; border-radius:{theme.RADIUS_SM}px; }}
            QMenu::item:selected {{ background:{theme.COLOR_ACCENT}; color:#06222f; }}
        """)
        a_toggle = QAction("显示/隐藏挂件", self)
        a_toggle.triggered.connect(self.toggle_widget.emit)
        a_hist = QAction("今日记录", self)
        a_hist.triggered.connect(self.open_history.emit)
        a_set = QAction("设置", self)
        a_set.triggered.connect(self.open_settings.emit)
        a_quit = QAction("退出", self)
        a_quit.triggered.connect(self.quit_app.emit)
        for a in (a_toggle, a_hist, a_set):
            menu.addAction(a)
        menu.addSeparator()
        menu.addAction(a_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_activated)
        self.tray.show()

    def _on_activated(self, reason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.toggle_widget.emit()

    def notify(self, title: str, body: str):
        self.tray.showMessage(title, body, self.icon, 5000)
