"""定时提醒调度：按配置间隔触发回调。仅在活跃时段内有效（见 within_active_window）。"""

from datetime import datetime, time

from PySide6.QtCore import QObject, QTimer, Signal


def _parse_hhmm(s: str) -> time:
    try:
        h, m = str(s).split(":")
        return time(int(h), int(m))
    except (ValueError, AttributeError):
        return time(0, 0)


def within_active_window(config: dict, now: datetime | None = None) -> bool:
    """当前是否落在提醒生效时段内（且满足工作日设置）。"""
    now = now or datetime.now()
    if config.get("workdays_only") and now.weekday() >= 5:
        return False
    s = _parse_hhmm(config.get("active_start", "09:00"))
    e = _parse_hhmm(config.get("active_end", "22:00"))
    t = now.time()
    if s <= e:
        return s <= t <= e
    return t >= s or t <= e   # 跨午夜，如 22:00–07:00


class Reminder(QObject):
    triggered = Signal()

    def __init__(self, interval_min: int):
        super().__init__()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.triggered.emit)
        self.set_interval(interval_min)

    def set_interval(self, interval_min: int):
        ms = max(1, int(interval_min)) * 60 * 1000
        self._timer.start(ms)

    def restart(self):
        self._timer.start(self._timer.interval())

    def stop(self):
        self._timer.stop()
