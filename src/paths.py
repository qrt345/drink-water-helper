"""路径解析：打包(onefile)与开发态都能正确读到 assets，数据写到 %APPDATA%。"""

import os
import sys
from pathlib import Path

APP_NAME = "喝水小助手"


def resource_path(rel: str) -> str:
    """读取随程序分发的只读资源（图标、音效）。

    onefile 打包后 PyInstaller 把 --add-data 的文件解压到 sys._MEIPASS；
    开发态则相对项目根目录（本文件上一级的上一级）。
    """
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return os.path.join(base, rel)
    project_root = Path(__file__).resolve().parent.parent
    return str(project_root / rel)


def data_dir() -> Path:
    """可写数据目录 %APPDATA%\\喝水小助手，不存在则创建。"""
    base = os.environ.get("APPDATA") or str(Path.home())
    d = Path(base) / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def config_file() -> Path:
    return data_dir() / "config.json"


def records_file() -> Path:
    return data_dir() / "records.json"
