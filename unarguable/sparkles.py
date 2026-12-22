"""The little celebration when a comeback is Brilliant: a burst from its badge and a twinkle around the island."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath

COLORS = (QColor("#FFFFFF"), QColor("#8FF3EA"), QColor("#1FB8AC"), QColor("#FFE9A8"))
LASTS = 1.9   # seconds


@dataclass(frozen=True)
class Spark:
    x: float
    y: float
    dx: float        # how far it drifts over its life
    dy: float
    size: float
    start: float
    life: float
    color: QColor


def burst(badge: QPointF, island: QRectF, seed: int | None = None) -> list[Spark]:
    rnd = random.Random(seed)
    sparks = []
    for i in range(16):   # out of the badge, evenly around it
        angle, far = 2 * math.pi * (i + rnd.random() * 0.7) / 16, rnd.uniform(26, 78)
        sparks.append(Spark(badge.x(), badge.y(), math.cos(angle) * far, math.sin(angle) * far,
                            rnd.uniform(7, 13), rnd.uniform(0, 0.12), rnd.uniform(0.6, 0.95), rnd.choice(COLORS[1:])))   # white would blur into the text
    for _ in range(34):   # along the sides and the bottom, twinkling where they are
        side = rnd.choice(("left", "right", "bottom", "bottom"))
        if side == "bottom":
            x, y = rnd.uniform(island.left() + 20, island.right() - 20), island.bottom() + rnd.uniform(-2, 14)
        else:
            x = island.left() - rnd.uniform(-2, 28) if side == "left" else island.right() + rnd.uniform(-2, 28)
            y = rnd.uniform(island.top() + 16, island.bottom() - 10)
        sparks.append(Spark(x, y, rnd.uniform(-6, 6), rnd.uniform(2, 12), rnd.uniform(8, 17),
                            rnd.uniform(0.1, LASTS - 0.8), rnd.uniform(0.5, 0.8), rnd.choice(COLORS)))
    return sparks


def draw(p: QPainter, sparks: list[Spark], age: float) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    for s in sparks:
        t = (age - s.start) / s.life
        if not 0 < t < 1:
            continue
        eased, r = 1 - (1 - t) ** 3, s.size * math.sin(math.pi * t)
        p.save()
        p.translate(s.x + s.dx * eased, s.y + s.dy * eased)
        p.rotate(30 * t)
        star = QPainterPath(QPointF(0, -r))   # four points with pinched sides
        for x, y in ((r, 0), (0, r), (-r, 0), (0, -r)):
            star.quadTo(QPointF(0, 0), QPointF(x, y))
        p.setBrush(s.color)
        p.drawPath(star)
        p.restore()
