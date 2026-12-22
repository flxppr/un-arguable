"""The island: a black pill at the top of the screen that opens when there's something to say.

The window never takes focus or clicks. It keeps one size and only the black
shape inside it is animated, which is smoother than resizing a window.
"""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtCore import QEasingCurve, QRectF, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QGuiApplication, QPainter, QPainterPath
from PySide6.QtWidgets import QWidget

from .prompt import Help

WIDTH, HEIGHT, TOP = 600, 300, 8
OPEN_WIDTH, PAD = 520, 22
PILL = (104.0, 28.0)
WHITE, SOFT, FAINT = QColor(255, 255, 255), QColor(255, 255, 255, 165), QColor(255, 255, 255, 60)
AMBER, BLACK = QColor(255, 184, 77), QColor(0, 0, 0)


def font(size: int, weight=QFont.Weight.Normal) -> QFont:
    f = QFont("Segoe UI Variable Text")
    f.setFamilies(["Segoe UI Variable Text", "Segoe UI"])
    f.setPixelSize(size)
    f.setWeight(weight)
    return f


SAY, NOTE, SMALL = font(19, QFont.Weight.DemiBold), font(14), font(13, QFont.Weight.Medium)


class Island(QWidget):
    def __init__(self, seconds: float = 14):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput
                         | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedSize(WIDTH, HEIGHT)
        self.help: Help | None = None
        self.note = ""
        self.paused = self.thinking = False
        self.you = self.them = 0          # 0 not connected, 1 listening, 2 talking
        self._w, self._h = PILL
        self._from = self._to = PILL
        self._phase = 0
        self._anim = QVariantAnimation(self, startValue=0.0, endValue=1.0, duration=320)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._step)
        self._close = QTimer(self, singleShot=True, interval=int(seconds * 1000))
        self._close.timeout.connect(self.collapse)
        self._pulse = QTimer(self, interval=60)
        self._pulse.timeout.connect(self._beat)
        self._top = QTimer(self, interval=2000)   # borderless games like to come back on top
        self._top.timeout.connect(self._stay_on_top)
        self._top.start()

    def place(self) -> None:
        area = QGuiApplication.primaryScreen().geometry()
        self.move(area.x() + (area.width() - WIDTH) // 2, area.y())

    # what it shows ------------------------------------------------------------------
    def show_help(self, help_: Help) -> None:
        self.help, self.note = help_, ""
        self.set_thinking(False)
        self._close.start()
        self._resize()

    def show_note(self, text: str, ms: int = 2500) -> None:
        """One short line in the pill: a mode change or a problem."""
        self.help, self.note = None, text
        self.set_thinking(False)
        self._resize()
        QTimer.singleShot(ms, lambda: self.note == text and self.collapse())

    def set_thinking(self, on: bool) -> None:
        self.thinking = on
        self._pulse.start() if on else self._pulse.stop()
        self.update()

    def set_levels(self, you: int, them: int) -> None:
        if (you, them) != (self.you, self.them):
            self.you, self.them = you, them
            self.update()

    def set_paused(self, on: bool) -> None:
        self.paused = on
        self.collapse()

    def collapse(self) -> None:
        self.help, self.note = None, ""
        self._close.stop()
        self.set_thinking(False)
        self._resize()

    # layout and drawing -------------------------------------------------------------
    def rows(self) -> list[tuple[str, QFont, QColor, float]]:
        """(text, font, color, gap above) of the open island."""
        h = self.help
        if h is None:
            return []
        rows = [("They have a point here", SMALL, AMBER, 0.0)] if h.you_are_wrong else []
        rows.append((h.say, SAY, WHITE, 6.0 if rows else 0.0))
        rows += [(text, NOTE, SOFT, 8.0 if i == 0 else 4.0)
                 for i, text in enumerate(t for t in (h.hole, h.fact) if t)]
        return rows

    @staticmethod
    def _height(text: str, f: QFont) -> float:
        box = QRectF(0, 0, OPEN_WIDTH - 2 * PAD, 1000)
        return QFontMetricsF(f).boundingRect(box, Qt.TextFlag.TextWordWrap, text).height()

    def target(self) -> tuple[float, float]:
        if self.help:
            tall = sum(self._height(text, f) + gap for text, f, _, gap in self.rows())
            return float(OPEN_WIDTH), min(HEIGHT - TOP - 4.0, tall + 2 * 16)
        if self.note:
            return min(OPEN_WIDTH, QFontMetricsF(SMALL).horizontalAdvance(self.note) + 40), 34.0
        return PILL

    def _resize(self) -> None:
        target = self.target()
        if target != self._to:
            self._from, self._to = (self._w, self._h), target
            self._anim.stop()
            self._anim.start()
        self.update()

    def _step(self, t: float) -> None:
        self._w = self._from[0] + (self._to[0] - self._from[0]) * t
        self._h = self._from[1] + (self._to[1] - self._from[1]) * t
        self.update()

    def _beat(self) -> None:
        self._phase = (self._phase + 1) % 18
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        shape = QRectF((WIDTH - self._w) / 2, TOP, self._w, self._h)
        path = QPainterPath()
        radius = min(24.0, self._h / 2)
        path.addRoundedRect(shape, radius, radius)
        p.fillPath(path, BLACK)
        p.setClipPath(path)
        if self.help:
            y = TOP + 16.0
            for text, f, color, gap in self.rows():
                y += gap
                tall = self._height(text, f)
                p.setFont(f)
                p.setPen(color)
                p.drawText(QRectF((WIDTH - OPEN_WIDTH) / 2 + PAD, y, OPEN_WIDTH - 2 * PAD, tall + 2),
                           Qt.TextFlag.TextWordWrap, text)
                y += tall
        elif self.note:
            p.setFont(SMALL)
            p.setPen(WHITE)
            p.drawText(shape, Qt.AlignmentFlag.AlignCenter, self.note)
        else:
            self._draw_pill(p, shape)

    def _draw_pill(self, p: QPainter, shape: QRectF) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        mid = shape.center()
        if self.paused:
            p.setBrush(SOFT)
            p.drawRoundedRect(QRectF(mid.x() - 5, mid.y() - 5, 3, 10), 1, 1)
            p.drawRoundedRect(QRectF(mid.x() + 2, mid.y() - 5, 3, 10), 1, 1)
        elif self.thinking:
            for i in range(3):
                c = QColor(WHITE)
                c.setAlpha(255 if self._phase // 6 == i else 90)
                p.setBrush(c)
                p.drawEllipse(QRectF(mid.x() - 14 + i * 11, mid.y() - 3, 6, 6))
        else:   # left is you, right is them: hollow, dim, or bright while talking
            for x, level in ((shape.left() + 18, self.you), (shape.right() - 18, self.them)):
                p.setBrush((Qt.BrushStyle.NoBrush, FAINT, WHITE)[level])
                p.setPen(FAINT if level == 0 else Qt.PenStyle.NoPen)
                p.drawEllipse(QRectF(x - 3.5, mid.y() - 3.5, 7, 7))

    def _stay_on_top(self) -> None:
        if sys.platform == "win32" and self.isVisible() and QGuiApplication.platformName() == "windows":
            # HWND_TOPMOST; keep size and place, don't activate
            ctypes.windll.user32.SetWindowPos(ctypes.c_void_p(int(self.winId())), ctypes.c_void_p(-1),
                                              0, 0, 0, 0, 0x1 | 0x2 | 0x10)
