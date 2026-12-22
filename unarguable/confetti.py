"""A little confetti when the style changes, in the new style's color. It bursts out from behind the pill and falls."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter

LASTS = 1.5        # seconds
GRAVITY = 420.0    # pixels per second, per second


@dataclass(frozen=True)
class Piece:
    x: float
    y: float
    vx: float        # pixels per second
    vy: float
    w: float
    h: float
    round: bool
    spin: float      # degrees per second
    tumble: float    # how fast it turns edge-on and back
    life: float
    color: QColor


def shades(color: QColor) -> list[QColor]:
    """The color itself most of the time, with a lighter and a deeper one and a bit of white."""
    return [color, color, color.lighter(135), color.darker(135), QColor(255, 255, 255)]


def burst(pill: QRectF, color: QColor, seed: int | None = None, count: int = 34) -> list[Piece]:
    rnd, colors, pieces = random.Random(seed), shades(color), []
    for _ in range(count):
        along = rnd.uniform(-1, 1)   # from the left end of the pill to the right one
        pieces.append(Piece(
            pill.center().x() + along * pill.width() * 0.42, pill.center().y() + rnd.uniform(-4, 6),
            along * rnd.uniform(90, 230) + rnd.uniform(-30, 30), rnd.uniform(-40, 170),
            rnd.uniform(4, 7), rnd.uniform(6, 11), rnd.random() < 0.25,
            rnd.uniform(-420, 420), rnd.uniform(5, 12), rnd.uniform(0.85, LASTS), rnd.choice(colors)))
    return pieces


def draw(p: QPainter, pieces: list[Piece], age: float) -> None:
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    for c in pieces:
        if not 0 <= age < c.life:
            continue
        slow = (1 - math.exp(-1.6 * age)) / 1.6   # the air slows it down sideways
        p.save()
        p.setOpacity(min(1.0, (c.life - age) / 0.35))
        p.translate(c.x + c.vx * slow, c.y + c.vy * slow + GRAVITY * age * age / 2)
        p.rotate(c.spin * age)
        p.scale(1, 0.25 + 0.75 * abs(math.cos(c.tumble * age)))
        p.setBrush(c.color)
        box = QRectF(-c.w / 2, -c.h / 2, c.w, c.h)
        p.drawEllipse(QRectF(-c.w / 2, -c.w / 2, c.w, c.w)) if c.round else p.drawRoundedRect(box, 1.2, 1.2)
        p.restore()
    p.restore()
