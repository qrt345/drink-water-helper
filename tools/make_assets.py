"""生成 assets/icon.ico 和 assets/ding.wav。

icon：Qt offscreen 渲染水滴 PNG，再封进 ICO（PNG 压缩条目，现代 Windows 支持）。
ding：用 wave 写一段轻柔双音提示音。
运行：python tools/make_assets.py
"""

import math
import os
import struct
import wave

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QBuffer, QByteArray, QPointF, Qt  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QGuiApplication, QColor, QImage, QLinearGradient, QPainter, QPainterPath,
)

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(HERE, "assets")

ACCENT = "#3db8e8"
WATER_TOP = "#5fd0f0"
WATER_BOTTOM = "#2a8fc4"


def _draw_drop(size: int) -> QImage:
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    s = size
    path = QPainterPath()
    path.moveTo(s * 0.5, s * 0.10)
    path.cubicTo(s * 0.84, s * 0.46, s * 0.80, s * 0.70, s * 0.5, s * 0.88)
    path.cubicTo(s * 0.20, s * 0.70, s * 0.16, s * 0.46, s * 0.5, s * 0.10)
    grad = QLinearGradient(QPointF(0, s * 0.1), QPointF(0, s * 0.9))
    grad.setColorAt(0.0, QColor(WATER_TOP))
    grad.setColorAt(1.0, QColor(WATER_BOTTOM))
    p.setPen(Qt.NoPen)
    p.setBrush(grad)
    p.drawPath(path)
    # 高光
    hi = QColor(255, 255, 255, 120)
    p.setBrush(hi)
    p.drawEllipse(QPointF(s * 0.40, s * 0.52), s * 0.07, s * 0.11)
    p.end()
    return img


def _png_bytes(img: QImage) -> bytes:
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QBuffer.WriteOnly)
    img.save(buf, "PNG")
    buf.close()
    return bytes(ba)


def make_icon():
    sizes = [16, 32, 48, 64, 128, 256]
    pngs = [(_png_bytes(_draw_drop(s)), s) for s in sizes]
    # ICO header
    out = struct.pack("<HHH", 0, 1, len(pngs))
    offset = 6 + 16 * len(pngs)
    entries = b""
    datas = b""
    for data, s in pngs:
        w = 0 if s >= 256 else s
        h = 0 if s >= 256 else s
        entries += struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
        datas += data
    with open(os.path.join(ASSETS, "icon.ico"), "wb") as f:
        f.write(out + entries + datas)


def make_sound():
    rate = 44100
    path = os.path.join(ASSETS, "ding.wav")
    samples = []
    # 两个柔和音：高音叠加，指数衰减
    tones = [(880, 0.0, 0.45), (1318, 0.08, 0.42)]
    dur = 0.55
    n = int(rate * dur)
    for i in range(n):
        t = i / rate
        v = 0.0
        for freq, start, length in tones:
            if t >= start:
                tt = t - start
                env = math.exp(-tt * 6.0) if tt < length else 0.0
                v += math.sin(2 * math.pi * freq * tt) * env * 0.4
        samples.append(int(max(-1.0, min(1.0, v)) * 32767))
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"".join(struct.pack("<h", s) for s in samples))


def main():
    os.makedirs(ASSETS, exist_ok=True)
    QGuiApplication([])
    make_icon()
    make_sound()
    print("assets generated:", os.listdir(ASSETS))


if __name__ == "__main__":
    main()
