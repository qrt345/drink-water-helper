"""配置与喝水记录的读写。JSON 一律 utf-8 + ensure_ascii=False。"""

import json
from datetime import date, datetime, timedelta

from . import paths

DEFAULT_CONFIG = {
    "daily_goal_ml": 2000,
    "reminder_interval_min": 60,
    "quick_amounts": [100, 200, 300],
    "custom_amount": 250,
    "sound_on": True,
    "autostart": False,
    "widget_pos": None,        # [x, y]，None 表示用默认位置
    "docked_edge": "none",     # none / top / left / right
    "active_start": "09:00",   # 提醒生效时段起
    "active_end": "22:00",     # 提醒生效时段止（< start 视为跨午夜）
    "workdays_only": False,    # 仅周一到周五提醒
}


def _read_json(path, fallback):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return fallback


def _write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ---------- 配置 ----------

def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    cfg.update(_read_json(paths.config_file(), {}))
    # 补齐缺失键（版本升级后新增字段）
    for k, v in DEFAULT_CONFIG.items():
        cfg.setdefault(k, v)
    return cfg


def save_config(cfg: dict) -> None:
    _write_json(paths.config_file(), cfg)


# ---------- 记录 ----------

def _today_key() -> str:
    return date.today().isoformat()


def load_records() -> dict:
    return _read_json(paths.records_file(), {})


def add_record(amount: int) -> dict:
    """新增一次喝水，返回更新后的全部记录。"""
    recs = load_records()
    key = _today_key()
    recs.setdefault(key, []).append(
        {"time": datetime.now().strftime("%H:%M"), "amount": int(amount)}
    )
    _write_json(paths.records_file(), recs)
    return recs


def delete_record(day_key: str, index: int) -> dict:
    recs = load_records()
    if day_key in recs and 0 <= index < len(recs[day_key]):
        recs[day_key].pop(index)
        if not recs[day_key]:
            recs.pop(day_key)
        _write_json(paths.records_file(), recs)
    return recs


def today_total(recs: dict | None = None) -> int:
    if recs is None:
        recs = load_records()
    return sum(r["amount"] for r in recs.get(_today_key(), []))


def today_entries(recs: dict | None = None) -> list:
    if recs is None:
        recs = load_records()
    return list(recs.get(_today_key(), []))


def last_n_days_totals(n: int = 7, recs: dict | None = None) -> list:
    """返回最近 n 天 [(date_iso, total_ml), ...]，从早到晚，缺的天补 0。"""
    if recs is None:
        recs = load_records()
    out = []
    today = date.today()
    for i in range(n - 1, -1, -1):
        d = today - timedelta(days=i)
        key = d.isoformat()
        total = sum(r["amount"] for r in recs.get(key, []))
        out.append((key, total))
    return out
