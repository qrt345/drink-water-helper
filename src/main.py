"""入口：装配挂件、托盘、提醒、气泡、历史/设置面板。"""

import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from . import sound, storage
from .bubble import ReminderBubble
from .floating_widget import FloatingWidget
from .history_panel import HistoryPanel
from .reminder import Reminder, within_active_window
from .settings_panel import SettingsPanel
from .single_instance import SingleInstance
from .tray import Tray, app_icon


class App:
    def __init__(self):
        self.config = storage.load_config()

        self.widget = FloatingWidget(self.config)
        self.tray = Tray()
        self.reminder = Reminder(self.config.get("reminder_interval_min", 60))
        self.bubble = ReminderBubble()

        self.history = None
        self.settings = None

        self._wire()
        self.widget.show()
        self.widget.refresh()

    def _wire(self):
        # 加水：落库 → 刷新挂件（+历史面板若开着）
        self.widget.add_water.connect(self._on_add)
        # 单击提醒气泡 → 唤起主挂件选水量；气泡消失 → 挂件恢复（停靠则收回）
        self.bubble.open_main_requested.connect(self._bubble_open_main)
        self.bubble.dismissed.connect(self.widget.settle_after_reminder)

        self.widget.open_history.connect(self._open_history)
        self.widget.open_settings.connect(self._open_settings)
        self.widget.quit_app.connect(self._quit)

        self.tray.toggle_widget.connect(self._toggle_widget)
        self.tray.open_history.connect(self._open_history)
        self.tray.open_settings.connect(self._open_settings)
        self.tray.quit_app.connect(self._quit)

        self.reminder.triggered.connect(self._on_reminder)

    # ---------------- 加水 ----------------
    def _on_add(self, amount: int):
        storage.add_record(amount)
        self.widget.refresh()
        if self.history is not None and self.history.isVisible():
            self.history.refresh()

    # ---------------- 提醒 ----------------
    def _on_reminder(self):
        # 不在活跃时段（或非工作日）则跳过，不出声不弹
        if not within_active_window(self.config):
            return
        sound.play(self.config.get("sound_on", True))
        self.tray.notify("该喝水咯 💧", "起来动动，补点水分")
        if not self.widget.isVisible():
            self.widget.show()

        if self.widget.docked_edge != "none":
            # 贴边：挂件不滑出，只在边缘窄边旁冒「该喝水咯」气泡（点它再去选水量）
            self.bubble.show_for(self.widget.sliver_anchor(), self.widget.docked_edge)
        else:
            # 自由态：只把加水量控件原地展开，不弹会话气泡
            self.widget.prompt_add_water()

    def _bubble_open_main(self):
        # 点贴边气泡 → 取消贴边 + 展开加水控件
        self.widget.open_main_unfolded()
        self.widget.refresh()

    # ---------------- 面板 ----------------
    def _toggle_widget(self):
        if self.widget.isVisible():
            self.widget.hide()
        else:
            self.widget.show()
            self.widget.undock()
            self.widget.refresh()

    def bring_to_front(self):
        """被重复启动时调用：把挂件唤到前台。"""
        self.widget.show()
        self.widget.undock()
        self.widget.raise_()
        self.widget.activateWindow()
        self.widget.refresh()

    def _open_history(self):
        if self.history is None:
            self.history = HistoryPanel(self.config)
            self.history.changed = self.widget.refresh
        else:
            self.history.config = self.config
            self.history.refresh()
        self.history.show()
        self.history.raise_()
        self.history.activateWindow()

    def _open_settings(self):
        if self.settings is None:
            self.settings = SettingsPanel(self.config)
            self.settings.saved.connect(self._on_settings_saved)
        self.settings.show()
        self.settings.raise_()
        self.settings.activateWindow()

    def _on_settings_saved(self, cfg: dict):
        self.config = cfg
        self.widget.apply_config(cfg)
        self.reminder.set_interval(cfg.get("reminder_interval_min", 60))
        if self.history is not None:
            self.history.config = cfg
            self.history.refresh()

    def _quit(self):
        QApplication.instance().quit()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("喝水小助手")
    app.setWindowIcon(app_icon())
    app.setQuitOnLastWindowClosed(False)

    # 单实例：已有实例在跑就请求它显示并退出本次启动
    single = SingleInstance()
    if single.is_running():
        return 0

    if not _system_tray_available():
        QMessageBox.critical(None, "喝水小助手", "当前系统不支持系统托盘，程序无法运行。")
        return 1

    holder = App()
    single.activated.connect(holder.bring_to_front)
    app._holder = holder  # 防止被回收
    app._single = single  # 保持服务存活
    return app.exec()


def _system_tray_available() -> bool:
    from PySide6.QtWidgets import QSystemTrayIcon
    return QSystemTrayIcon.isSystemTrayAvailable()


if __name__ == "__main__":
    sys.exit(main())
