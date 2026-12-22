"""The app's icon: the black island with a voice in it, and a Brilliant on the corner."""

from __future__ import annotations

import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPixmap

from . import art
from .ratings import RATINGS

SIZES = (16, 20, 24, 32, 48, 64, 128, 256)


def image(size: int) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 64, size / 64)
    small = size <= 24
    p.fillPath(art.outline(QRectF(1, 7, 62, 56) if not small else QRectF(0, 6, 64, 58), 19), QColor(0, 0, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(art.WHITE)
    # fewer, thicker bars when there are only a few pixels to draw them with
    bars = ((13, 18), (26, 32), (39, 14)) if small else ((13, 12), (21.5, 26), (30, 36), (38.5, 20), (47, 10))
    wide = 8.0 if small else 5.0
    for x, tall in bars:
        p.drawRoundedRect(QRectF(x - wide / 2, 38 - tall / 2, wide, tall), wide / 2, wide / 2)
    d = 32 if small else 26
    p.setBrush(QColor(0, 0, 0))
    p.drawEllipse(QRectF(61 - d, 0, d + 3, d + 3))   # a rim, so it stands out from the bars
    art.badge(p, QRectF(62.5 - d, 1.5, d, d), RATINGS["Brilliant"])
    p.end()
    return img


def qicon() -> QIcon:
    icon = QIcon()
    for size in SIZES:
        icon.addPixmap(QPixmap.fromImage(image(size)))
    return icon


def write_ico(path: Path) -> None:
    """An .ico is a small table followed by one PNG per size."""
    pngs = []
    for size in SIZES:
        data = QByteArray()
        buffer = QBuffer(data)
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        image(size).save(buffer, "PNG")
        pngs.append(bytes(data))
    out, offset = struct.pack("<HHH", 0, 1, len(SIZES)), 6 + 16 * len(SIZES)
    for size, png in zip(SIZES, pngs):
        out += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(png), offset)
        offset += len(png)
    path.write_bytes(out + b"".join(pngs))
