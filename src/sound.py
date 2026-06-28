"""提示音播放。优先用 assets/ding.wav，缺失则退回系统提示音。"""

import os

from . import paths


def play(enabled: bool = True) -> None:
    if not enabled:
        return
    try:
        import winsound
    except ImportError:
        return
    wav = paths.resource_path(os.path.join("assets", "ding.wav"))
    try:
        if os.path.exists(wav):
            winsound.PlaySound(wav, winsound.SND_FILENAME | winsound.SND_ASYNC)
        else:
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
    except RuntimeError:
        pass
