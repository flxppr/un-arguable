"""The island: a black pill at the top of the screen that stretches open when there's something to say.

The window never takes focus or clicks. It keeps one size and only the black
shape inside it moves, on springs, which is smoother than resizing a window.
It redraws only while something is moving. Clicks on the closed pill are taken
by a second, invisible window exactly its size, so nothing around it is blocked.
"""

from __future__ import annotations

import ctypes
import re
import sys
import time
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QGuiApplication, QPainter
from PySide6.QtWidgets import QWidget

from . import art, confetti, sparkles
from .prompt import Help, Verdict
from .ratings import Rating
from .spring import Spring

WIDTH, HEIGHT, TOP = 640, 460, 8
TALLEST = HEIGHT - TOP - 24               # room for the spring to overshoot
OPEN_WIDTH, PAD, INDENT = 540, 20, 36     # INDENT is where text starts, right of the badges
IDLE, TALKING = (96.0, 30.0), (128.0, 34.0)
WHITE, SOFT, FAINT = QColor(255, 255, 255), QColor(255, 255, 255, 170), QColor(255, 255, 255, 70)
AMBER, BLACK = QColor(255, 184, 77), QColor(0, 0, 0)
WRAP = Qt.TextFlag.TextWordWrap
NOTE_SIDES = 52                           # a note's icon on the left and some air on the right


def font(size: int, weight=QFont.Weight.Normal) -> QFont:
    f = QFont("Segoe UI Variable Text")
    f.setFamilies(["Segoe UI Variable Text", "Segoe UI"])
    f.setPixelSize(size)
    f.setWeight(weight)
    return f


FIRST, OTHER = font(19, QFont.Weight.DemiBold), font(15)
LABEL, NOTE, SMALL = font(14, QFont.Weight.DemiBold), font(14), font(13, QFont.Weight.Medium)


@dataclass
class Row:
    key: str                  # stays the same while the answer grows, so a row fades in once
    text: str
    font: QFont
    color: QColor
    gap: float                # space above
    badge: Rating | None = None
    size: float = 0           # of the badge
    label: str = ""           # colored lead-in; the text follows on the same line and is cut to fit
    icon: str = ""            # a style's icon where the badge would be
    y: float = 0
    height: float = 0


class Pad(QWidget):
    """What gets clicked. It's a window with nothing to see in it that never takes focus from the game."""

    clicked = Signal()

    def __init__(self):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.Tool | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)   # Windows sends clicks through anything fully transparent, so not quite
        p.fillPath(art.outline(QRectF(self.rect()), self.height() / 2), QColor(0, 0, 0, 1))

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()


class Island(QWidget):
    def __init__(self, seconds: float = 14, mode: str = "facts"):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput
                         | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedSize(WIDTH, HEIGHT)
        self.mode = mode
        self.help: Help | None = None
        self.rows: list[Row] = []
        self.note = ""
        self.paused = self.thinking = self.laughed = False
        self.connected = False
        self._loud = {"you": 0.0, "them": 0.0}     # heard now
        self._shown = {"you": 0.0, "them": 0.0}    # drawn, following it smoothly
        self._w, self._h = Spring(IDLE[0]), Spring(IDLE[1], damping=0.74)
        self._born: dict[str, float] = {}          # when each row, or the pill's content, appeared
        self._sparks: list[sparkles.Spark] = []
        self._lit, self._lit_for = 0.0, ""          # when the sparkles started, and for which line
        self._thrown: list[tuple[float, list[confetti.Piece]]] = []   # when, and the confetti
        self.pad = Pad()
        self._last = time.monotonic()
        self._frame = QTimer(self, interval=16, timerType=Qt.TimerType.PreciseTimer)
        self._frame.timeout.connect(self._tick)
        self._close = QTimer(self, singleShot=True, interval=int(seconds * 1000))
        self._close.timeout.connect(self.collapse)
        self._top = QTimer(self, interval=2000)    # borderless games like to come back on top
        self._top.timeout.connect(self._stay_on_top)
        self._top.start()

    def place(self) -> None:
        area = QGuiApplication.primaryScreen().geometry()
        self.move(area.x() + (area.width() - WIDTH) // 2, area.y())

    # what it shows ------------------------------------------------------------------
    def show_help(self, help_: Help) -> None:
        self.help, self.note, self.thinking = help_, "", False
        self.rows = self._layout(help_)
        now = time.monotonic()
        self._born = {row.key: self._born.get(row.key, now) for row in self.rows}
        first = next((row for row in self.rows if row.key == "say0"), None)
        if first and first.badge.name == "Brilliant" and first.text != self._lit_for:
            self._celebrate(first, now)
        self._close.start()
        self._wake()

    def _celebrate(self, row: Row, now: float) -> None:
        w, h = self.target()
        badge = QPointF((WIDTH - OPEN_WIDTH) / 2 + PAD + 12, TOP + row.y + 12)
        self._sparks = sparkles.burst(badge, QRectF((WIDTH - w) / 2, TOP, w, h))
        self._lit, self._lit_for = now + 0.15, row.text   # once the island has opened up a bit
        self._w.speed += 260                              # and a little jump

    def show_note(self, text: str, ms: int = 2500) -> None:
        """A mode change or a problem, usually one short line."""
        self._clear()
        self.note = text = re.sub(r"\S{30}", "\\g<0>\u200b", text)   # long paths may break too, at something invisible
        self._wake()
        QTimer.singleShot(ms, lambda: self.note == text and self.collapse())

    def show_laugh(self, count: int) -> None:
        """They laughed at your line."""
        self.show_note("They laughed" if count == 1 else f"They laughed, that's {count} so far", 3000)
        self.laughed = True
        self._throw(art.LAUGH)

    def set_thinking(self, on: bool) -> None:
        self.thinking = on
        self._wake()

    def set_mode(self, mode: str) -> None:
        self.mode = mode
        self._throw(art.MODE_COLORS[mode])

    def _throw(self, color: QColor) -> None:
        """Confetti, and a little squeeze of the pill."""
        w, h = self._w.value, self._h.value
        self._thrown = self._thrown[-3:]   # someone clicking like mad
        self._thrown.append((time.monotonic(), confetti.burst(QRectF((WIDTH - w) / 2, TOP, w, h), color)))
        self._w.speed += 420
        self._h.speed += 90
        self._wake()

    def set_sound(self, connected: bool, you: float, them: float) -> None:
        """How loud each side is talking, 0 to 1."""
        changed = connected != self.connected or {"you": you, "them": them} != self._loud
        self.connected, self._loud = connected, {"you": you, "them": them}
        if changed:
            self._wake()

    def set_paused(self, on: bool) -> None:
        self.paused = on
        self.collapse()

    def collapse(self) -> None:
        self._clear()
        self._wake()

    def _clear(self) -> None:
        self.help, self.note, self.rows, self.thinking, self.laughed = None, "", [], False, False
        self._born = {"pill": time.monotonic()}
        self._sparks, self._lit_for = [], ""
        self._close.stop()

    # layout -------------------------------------------------------------------------
    def _layout(self, h: Help) -> list[Row]:
        rows = []
        if h.you_are_wrong and h.replies and self.mode != "troll":   # there it's on purpose
            rows.append(Row("wrong", "They have a point here", SMALL, AMBER, 0))

        def claim(key: str, whose: str, verdict: Verdict | None) -> None:
            if verdict:
                rows.append(Row(key, verdict.why, NOTE, SOFT, 6, verdict.rating, 20,
                                f"{whose}: {verdict.rating.name}"))

        claim("them", "Them", h.them)
        claim("you", "You", h.you)
        if h.know:
            rows.append(Row("know", h.know, NOTE, art.MODE_COLORS["larp"], 8, icon="larp"))
        for i, reply in enumerate(h.replies):
            rows.append(Row(f"say{i}", reply.text, FIRST if i == 0 else OTHER, WHITE if i == 0 else SOFT,
                            (14 if rows else 0) if i == 0 else 9, reply.rating, 24 if i == 0 else 20))
        if h.fact:
            rows.append(Row("fact", h.fact, SMALL, SOFT, 12))
        y = 16.0
        for i, row in enumerate(rows):
            y += row.gap if i else 0
            tall = 20.0 if row.label else self._text_height(row)
            row.y, row.height = y, max(tall, row.size)
            y += row.height
        while len(rows) > 1 and rows[-1].y + rows[-1].height + 16 > TALLEST:
            rows.pop()   # an answer that rambles loses its fact first, then the weakest comeback
        return rows

    @staticmethod
    def _text_height(row: Row) -> float:
        box = QRectF(0, 0, OPEN_WIDTH - 2 * PAD - INDENT, 1000)
        return QFontMetricsF(row.font).boundingRect(box, WRAP, row.text).height()

    def target(self) -> tuple[float, float]:
        if self.rows:
            return float(OPEN_WIDTH), self.rows[-1].y + self.rows[-1].height + 16
        if self.note:   # on one line if it fits, else on as many as it needs
            wide = min(float(OPEN_WIDTH), QFontMetricsF(SMALL).horizontalAdvance(self.note) + 62)
            text = QFontMetricsF(SMALL).boundingRect(QRectF(0, 0, wide - NOTE_SIDES, 1000), WRAP, self.note)
            return wide, max(36.0, text.height() + 18)
        return TALKING if self._talking() or self.thinking else IDLE

    def _talking(self) -> bool:
        return not self.paused and max(self._loud.values()) > 0

    # motion -------------------------------------------------------------------------
    def _wake(self) -> None:
        self._w.target, self._h.target = self.target()
        self._place_pad()
        if not self._frame.isActive():
            self._last = time.monotonic()
            self._frame.start()

    def _place_pad(self) -> None:
        """Over the closed pill. An open island isn't clickable: it's in front of the game."""
        w, h = (round(v) for v in self.target())
        self.pad.setGeometry(self.x() + (WIDTH - w) // 2, self.y() + TOP, w, h)
        self.pad.setVisible(self.isVisible() and not self.rows)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._place_pad()

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self.pad.hide()

    def _tick(self) -> None:
        now = time.monotonic()
        dt, self._last = now - self._last, now
        moving = self._w.step(dt) | self._h.step(dt)
        for who, loud in self._loud.items():
            gap = (0 if self.paused else loud) - self._shown[who]
            self._shown[who] += gap * min(1.0, dt * (24 if gap > 0 else 9))   # jumps up, falls slowly
            if self._shown[who] < 0.01 and gap <= 0:
                self._shown[who] = 0.0
        if self._sparks and now - self._lit > sparkles.LASTS:
            self._sparks = []
        self._thrown = [(at, pieces) for at, pieces in self._thrown if now - at < confetti.LASTS]
        fading = any(now - born < 0.6 for born in self._born.values())
        if not (moving or fading or self.thinking or self._sparks or self._thrown or any(self._shown.values())):
            self._frame.stop()
        self.update()

    def _fade(self, key: str, now: float, wait: float = 0) -> float:
        t = (now - self._born.get(key, 0) - wait) / 0.22
        return max(0.0, min(1.0, t)) ** 0.6

    # drawing ------------------------------------------------------------------------
    def paintEvent(self, _event) -> None:
        now = time.monotonic()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self._w.value, self._h.value
        shape = QRectF((WIDTH - w) / 2, TOP, w, h)
        path = art.outline(shape, min(30.0, h / 2))
        for at, pieces in self._thrown:   # from behind the pill
            confetti.draw(p, pieces, now - at)
        p.fillPath(path, BLACK)
        if self._sparks:   # over the island and past its edges, but behind the words
            sparkles.draw(p, self._sparks, now - self._lit)
        p.setClipPath(path)
        if self.rows:
            for i, row in enumerate(self.rows):
                seen = self._fade(row.key, now, 0.05)
                p.setOpacity(seen)
                self._draw_row(p, row, (1 - seen) * 7)
        else:
            p.setOpacity(self._fade("pill", now, 0.12))
            self._draw_pill(p, shape, now)

    def _draw_row(self, p: QPainter, row: Row, drop: float) -> None:
        left, y = (WIDTH - OPEN_WIDTH) / 2 + PAD, TOP + row.y + drop
        x, room = left + INDENT, OPEN_WIDTH - 2 * PAD - INDENT
        if row.badge:
            line = QFontMetricsF(row.font).height()   # level with the first line of text
            art.badge(p, QRectF(left + (24 - row.size) / 2, y + max(0.0, (line - row.size) / 2),
                                row.size, row.size), row.badge)
        elif row.icon:
            art.mode_icon(p, QPointF(left + 12, y + QFontMetricsF(row.font).height() / 2), row.icon)
        p.setFont(row.font)
        if not row.label:
            p.setPen(row.color)
            p.drawText(QRectF(x, y, room, row.height + 2), WRAP, row.text)
            return
        p.setFont(LABEL)
        p.setPen(QColor(row.badge.color).lighter(118))
        p.drawText(QRectF(x, y, room, row.height), Qt.AlignmentFlag.AlignVCenter, row.label)
        lead = QFontMetricsF(LABEL).horizontalAdvance(row.label) + 10
        p.setFont(row.font)
        p.setPen(row.color)
        text = QFontMetricsF(row.font).elidedText(row.text, Qt.TextElideMode.ElideRight, room - lead)
        p.drawText(QRectF(x + lead, y, room - lead, row.height), Qt.AlignmentFlag.AlignVCenter, text)

    def _draw_pill(self, p: QPainter, shape: QRectF, now: float) -> None:
        mid = shape.center().y()
        if self.laughed:
            art.laugh(p, QPointF(shape.left() + 20, mid))
        else:
            art.mode_icon(p, QPointF(shape.left() + 20, mid), self.mode, alpha=0.35 if self.paused else 1)
        if self.note:
            p.setFont(SMALL)
            p.setPen(WHITE)
            # laid out for the open size, so the words don't jump around while it opens
            box = QRectF(shape.left() + 36, shape.top(), self.target()[0] - NOTE_SIDES, shape.height())
            p.drawText(box, Qt.AlignmentFlag.AlignVCenter | WRAP, self.note)
            return
        right = QPointF(shape.right() - 25, mid)
        if self.paused:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(SOFT)
            for x in (-1, 5):
                p.drawRoundedRect(QRectF(right.x() + x, mid - 5.5, 3.2, 11), 1.2, 1.2)
        elif self.thinking:
            art.spinner(p, QPointF(right.x() + 4, mid), art.MODE_COLORS[self.mode], now)
        else:   # white is them, the style's color is you
            you, them = self._shown["you"], self._shown["them"]
            color = art.MODE_COLORS[self.mode] if you > them else WHITE
            art.waveform(p, right, max(you, them), color if max(you, them) else (SOFT if self.connected else FAINT), now)

    def _stay_on_top(self) -> None:
        if sys.platform == "win32" and self.isVisible() and QGuiApplication.platformName() == "windows":
            for window in (self, self.pad):
                # HWND_TOPMOST; keep size and place, don't activate
                ctypes.windll.user32.SetWindowPos(ctypes.c_void_p(int(window.winId())), ctypes.c_void_p(-1),
                                                  0, 0, 0, 0, 0x1 | 0x2 | 0x10)
