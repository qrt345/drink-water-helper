"""开机自启：写/删 HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run。

打包态用 sys.executable（exe 自身）；开发态指向 pythonw + 入口模块，仅供调试。
"""

import sys
from pathlib import Path

from . import paths

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = paths.APP_NAME


def _launch_command() -> str:
    if getattr(sys, "frozen", False):
        # 打包后的 exe
        return f'"{sys.executable}"'
    # 开发态：用 pythonw 静默启动入口模块
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    runner = pythonw if pythonw.exists() else Path(sys.executable)
    project_root = Path(__file__).resolve().parent.parent
    return f'"{runner}" -m src.main'


def is_enabled() -> bool:
    try:
        import winreg
    except ImportError:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, VALUE_NAME)
            return True
    except FileNotFoundError:
        return False
    except OSError:
        return False


def set_enabled(enabled: bool) -> bool:
    """返回操作是否成功。非 Windows 或无权限时返回 False。"""
    try:
        import winreg
    except ImportError:
        return False
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            if enabled:
                winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, _launch_command())
            else:
                try:
                    winreg.DeleteValue(key, VALUE_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False
