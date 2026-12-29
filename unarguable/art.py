"""Everything drawn by hand: the rating badges, the style icons, the waveform and the island's outline."""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen

from .ratings import Rating

WHITE = QColor(255, 255, 255)
MODE_COLORS = {"facts": QColor("#6FB1FF"), "calm": QColor("#7FDBB6"), "roast": QColor("#FF7F4D"),
               "larp": QColor("#B79CFF"), "troll": QColor("#C8F04B")}


def outline(r: QRectF, radius: float) -> QPainterPath:
    """A rounded rectangle whose corners ease into the sides instead of starting abruptly.
    With no room to ease, as in the closed pill, the ends are plain half circles."""
    room = min(r.width(), r.height()) / 2
    radius = min(radius, room)
    ex = ey = min(radius * 1.28, room)
    cx = cy = 0.4477 * radius * radius / ex   # how far the curve's handles stay from the corner itself
    left, top, right, bottom = r.left(), r.top(), r.right(), r.bottom()
    p = QPainterPath(QPointF(left + ex, top))
    p.lineTo(right - ex, top)
    p.cubicTo(right - cx, top, right, top + cy, right, top + ey)
    p.lineTo(right, bottom - ey)
    p.cubicTo(right, bottom - cy, right - cx, bottom, right - ex, bottom)
    p.lineTo(left + ex, bottom)
    p.cubicTo(left + cx, bottom, left, bottom - cy, left, bottom - ey)
    p.lineTo(left, top + ey)
    p.cubicTo(left, top + cy, left + cx, top, left + ex, top)
    p.closeSubpath()
    return p


def badge(p: QPainter, box: QRectF, rating: Rating) -> None:
    """A colored disc with the rating's mark."""
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(rating.color))
    p.drawEllipse(box)
    p.translate(box.center())
    p.scale(box.width() / 24, box.width() / 24)   # marks are drawn for a 24 px disc
    p.setBrush(WHITE)
    if rating.mark == "star":
        star = QPainterPath()
        for i in range(10):
            a, d = math.pi * i / 5 - math.pi / 2, 7.4 if i % 2 == 0 else 3.3
            point = QPointF(math.cos(a) * d, math.sin(a) * d + 0.5)
            star.lineTo(point) if i else star.moveTo(point)
        star.closeSubpath()
        p.drawPath(star)
    elif rating.mark == "check":
        p.setPen(QPen(WHITE, 2.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPolyline([QPointF(-4.8, 0.4), QPointF(-1.4, 3.8), QPointF(5, -3.6)])
    elif rating.mark == "book":
        for side in (-1, 1):
            page = QPainterPath(QPointF(side * 0.7, -3.6))
            page.quadTo(side * 3.6, -5.6, side * 6.6, -4.4)
            page.lineTo(side * 6.6, 3.8)
            page.quadTo(side * 3.6, 2.8, side * 0.7, 4.8)
            page.closeSubpath()
            p.drawPath(page)
    else:
        f = QFont("Segoe UI")
        f.setPixelSize(17)
        f.setWeight(QFont.Weight.Black)
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, -0.8)
        text = QPainterPath()
        text.addText(0, 0, f, rating.mark)
        b = text.boundingRect()   # centered by its ink, not by the font's line box
        p.translate(-b.center())
        p.drawPath(text)
    p.restore()


def mode_icon(p: QPainter, center: QPointF, mode: str, size: float = 15, alpha: float = 1) -> None:
    """A magnifying glass for facts, a moon for calm, a flame for roast, a theater mask for larp,
    a fishing hook for troll."""
    p.save()
    p.setOpacity(p.opacity() * alpha)
    p.translate(center)
    p.scale(size / 16, size / 16)
    color = MODE_COLORS[mode]
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    if mode == "facts":
        p.setPen(QPen(color, 2.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(-1.4, -1.4), 5, 5)
        p.drawLine(QPointF(2.6, 2.6), QPointF(6.4, 6.4))
    elif mode == "calm":
        moon, bite = QPainterPath(), QPainterPath()
        moon.addEllipse(QPointF(-0.4, 0.4), 6.8, 6.8)
        bite.addEllipse(QPointF(3, -2.8), 5.8, 5.8)
        p.drawPath(moon.subtracted(bite))
    elif mode == "larp":
        mask = QPainterPath(QPointF(-7, -6))
        mask.quadTo(0, -3.4, 7, -6)
        mask.cubicTo(7.6, 1.5, 4.6, 7.4, 0, 7.8)
        mask.cubicTo(-4.6, 7.4, -7.6, 1.5, -7, -6)
        holes = QPainterPath()
        for side in (-1, 1):
            holes.addEllipse(QPointF(side * 3.1, -0.9), 1.6, 1.25)
        holes.moveTo(-3.4, 2.9)
        holes.quadTo(0, 4.4, 3.4, 2.9)
        holes.quadTo(0, 7.4, -3.4, 2.9)
        p.drawPath(mask.subtracted(holes))
    elif mode == "troll":
        p.setPen(QPen(color, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(2.8, -5.6), 1.7, 1.7)
        hook = QPainterPath(QPointF(2.8, -3.7))
        hook.lineTo(2.8, 2.6)
        hook.cubicTo(2.8, 8.4, -5.4, 8.4, -5.4, 2.6)
        hook.lineTo(-5.4, -0.6)
        hook.lineTo(-2.6, 2)       # the barb
        p.drawPath(hook)
    else:
        flame = QPainterPath(QPointF(0.8, -8))
        flame.cubicTo(1.4, -4.4, 6, -2.4, 6, 2.2)
        flame.cubicTo(6, 5.8, 3.4, 8, 0, 8)
        flame.cubicTo(-3.4, 8, -6, 5.8, -6, 2.4)
        flame.cubicTo(-6, 0, -4.8, -1.8, -3.4, -3)
        flame.cubicTo(-3.2, -1.4, -2.6, -0.6, -1.6, -0.4)
        flame.cubicTo(-2, -3.4, -1, -6.4, 0.8, -8)
        core = QPainterPath(QPointF(0.4, 1))
        core.cubicTo(1, 2.6, 2.6, 3, 2.6, 5)
        core.cubicTo(2.6, 6.4, 1.4, 7.2, 0, 7.2)
        core.cubicTo(-1.4, 7.2, -2.6, 6.4, -2.6, 5)
        core.cubicTo(-2.6, 3.2, -0.6, 2.8, 0.4, 1)
        p.drawPath(flame.subtracted(core))
    p.restore()


LAUGH = QColor("#FFD34D")


def laugh(p: QPainter, center: QPointF, size: float = 17) -> None:
    """A face that's laughing, for when they did."""
    p.save()
    p.translate(center)
    p.scale(size / 16, size / 16)
    dark = QColor("#4A3200")
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(LAUGH)
    p.drawEllipse(QPointF(0, 0), 7.8, 7.8)
    p.setPen(QPen(dark, 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    for side in (-1, 1):   # squeezed shut
        p.drawPolyline([QPointF(side * 4.9, -3.4), QPointF(side * 2.0, -1.9), QPointF(side * 4.9, -0.6)])
    mouth = QPainterPath(QPointF(-4.6, 1.1))
    mouth.lineTo(4.6, 1.1)
    mouth.cubicTo(4.4, 7.4, -4.4, 7.4, -4.6, 1.1)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(dark)
    p.drawPath(mouth)
    p.restore()


BARS = ((0.5, 9.1, 0.0), (0.9, 12.3, 1.9), (1.0, 10.2, 4.1), (0.75, 13.4, 2.7), (0.45, 9.7, 5.3))  # height, speed, phase


def waveform(p: QPainter, center: QPointF, loud: float, color: QColor, now: float, tall: float = 21) -> None:
    """Five bars that follow the real loudness (0 to 1), each with a bit of its own life."""
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    for i, (share, speed, phase) in enumerate(BARS):
        wobble = 0.6 + 0.4 * math.sin(now * speed + phase)
        h = 3 + (tall - 3) * min(1.0, loud) * share * wobble
        p.drawRoundedRect(QRectF(center.x() - 12 + i * 5.3, center.y() - h / 2, 2.8, h), 1.4, 1.4)


def spinner(p: QPainter, center: QPointF, color: QColor, now: float, radius: float = 6) -> None:
    faint = QColor(color)
    faint.setAlpha(60)
    box = QRectF(center.x() - radius, center.y() - radius, 2 * radius, 2 * radius)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(faint, 2.2))
    p.drawEllipse(box)
    p.setPen(QPen(color, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawArc(box, int(-now * 420 % 360 * 16), 100 * 16)
