"""Puts it together: audio and Claude on their own threads, the island and tray on Qt's."""

from __future__ import annotations

import logging
import signal
import sys
import threading
import time

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import icon, models, shortcut
from .audio import App, Mic, Source
from .claude import Claude, ClaudeError
from .coach import Coach
from .hotkeys import Hotkeys
from .island import Island
from .laughs import LaughEar, Laughs
from .prompt import MODES, SYSTEM
from .settings import Settings
from .transcript import THEM, YOU
from .voices import VoicePrint, Voices

log = logging.getLogger(__name__)


class Bridge(QObject):
    """Carries events from other threads to Qt's."""
    event = Signal(str, object)


class Ears:
    """Every source with its own listener, sharing one recognizer. Loading takes a few seconds."""

    def __init__(self, settings: Settings, coach: Coach):
        self.settings, self.coach = settings, coach
        self.sources: list[tuple[str, Source, object]] = []
        self.tell = log.info     # hears about the first start's download

    def start(self) -> None:
        from .transcribe import Listener, Recognizer

        for name in models.MODELS:
            if name not in models.EXTRA:
                models.ensure(name, tell=self.tell)
        recognize = Recognizer()
        voices = self._extra("voices", lambda: Voices(VoicePrint()))
        laughs = self._extra("laughs", lambda: Laughs(LaughEar(), self.coach.laugh).start())
        self.coach.laughs = laughs
        self.coach.forget += [extra.forget for extra in (voices, laughs) if extra]

        def add(who, make, exe=""):
            listener = Listener(recognize, lambda text, voice, seconds: self._heard(who, text, voice, seconds),
                                (lambda seg: voices.who(exe, seg)) if voices and exe else None)

            def feed(block):
                if not self.coach.paused:
                    listener.feed(block)
                    if laughs and exe:
                        laughs.feed(exe, block)

            self.sources.append((who, make(feed).start(), listener))

        add(YOU, lambda feed: Mic(feed, self.settings.mic))
        for exe in self.settings.apps:
            add(THEM, lambda feed, exe=exe: App(feed, exe), exe)

    def _extra(self, name: str, make):
        """Something it can do without. If its model can't be had right now, everything else still works."""
        if not getattr(self.settings, name):
            return None
        try:
            models.ensure(name, tell=self.tell)
            return make()
        except Exception as e:
            log.warning("going on without %s: %s", name, e)
            return None

    def _heard(self, who: str, text: str, voice: str, seconds: float) -> None:
        log.debug("%s: %s", f"{who} {voice}".rstrip(), text)
        self.coach.hear(who, text, voice, seconds)

    @property
    def connected(self) -> bool:
        """Someone else can be heard."""
        return any(s.connected for who, s, _ in list(self.sources) if who == THEM)

    def loud(self, who: str) -> float:
        """How loud someone is talking, 0 to 1. Game noise without a voice in it is 0."""
        return max((s.loud for w, s, heard in list(self.sources) if w == who and s.connected and heard.talking),
                   default=0.0)

    def stop(self) -> None:
        for _, source, _ in self.sources:
            source.stop()


class Window(QObject):
    """The island and the tray menu, driven by the coach's events."""

    def __init__(self, settings: Settings, coach: Coach, bridge: Bridge, ears: Ears):
        super().__init__()
        self.settings, self.coach, self.ears = settings, coach, ears
        self.island = Island(settings.seconds, coach.mode)
        self.island.place()
        self.island.pad.clicked.connect(coach.next_mode)
        self.island.show()
        bridge.event.connect(self.on_event)
        self.tray = QSystemTrayIcon(icon.qicon(), self)
        self.tray.setToolTip("Un-arguable")
        self.menu = QMenu()
        self.pause_action = QAction("Pause", self.menu, checkable=True, triggered=coach.toggle_pause)
        self.menu.addAction(self.pause_action)
        self.menu.addSeparator()
        group = QActionGroup(self.menu)
        self.mode_actions = {}
        for mode in MODES:
            action = QAction(mode.capitalize(), group, checkable=True, checked=mode == coach.mode)
            action.triggered.connect(lambda _=False, m=mode: coach.set_mode(m))
            self.menu.addAction(action)
            self.mode_actions[mode] = action
        self.menu.addSeparator()
        self.menu.addAction("Quit", QApplication.quit)
        self.tray.setContextMenu(self.menu)
        self.tray.show()
        self.levels = QTimer(self, interval=50)
        self.levels.timeout.connect(self.show_levels)
        self.levels.start()

    def on_event(self, kind: str, value: object) -> None:
        island = self.island
        if kind == "thinking":
            island.set_thinking(True)
        elif kind == "help":
            island.show_help(value)
        elif kind == "quiet":
            island.set_thinking(False)
        elif kind == "error":
            island.show_note(value, 8000)
        elif kind == "note":
            island.show_note(value)
        elif kind == "progress":
            island.show_note(value, 120_000)   # until the next one
        elif kind == "laugh":
            island.show_laugh(value)
        elif kind == "paused":
            island.set_paused(value)
            self.pause_action.setChecked(value)
        elif kind == "mode":
            island.set_mode(value)
            island.show_note(value.capitalize(), 1500)
            self.mode_actions[value].setChecked(True)
            self.settings.mode = value
            self.settings.save()

    def show_levels(self) -> None:
        self.island.set_sound(self.ears.connected, self.ears.loud(YOU), self.ears.loud(THEM))


def add_to_start_menu(bridge: Bridge) -> None:
    try:
        if shortcut.ensure():
            time.sleep(2)   # let "Listening" be read first
            bridge.event.emit("note", "Added to your Start menu")
    except Exception:       # nice to have, never a reason to stop
        log.exception("couldn't make the Start menu shortcut")


def run(settings: Settings, claude=None, ears=None, script=None) -> int:
    """Run until Quit. The demo brings its own Claude, ears and a `script(coach)`, run on its own thread."""
    qt = QApplication(sys.argv[:1])
    qt.setQuitOnLastWindowClosed(False)
    bridge = Bridge()
    claude = claude or Claude(SYSTEM, settings.model)
    coach = Coach(claude, bridge.event.emit, settings.mode, settings.per_hour).start()
    ears = ears or Ears(settings, coach)
    window = Window(settings, coach, bridge, ears)
    keys = Hotkeys({settings.key_help: coach.help_now, settings.key_pause: coach.toggle_pause,
                    settings.key_mode: coach.next_mode}).start()
    for combo in keys.taken:
        log.warning("%s is taken by another program; change it in settings.json", combo)

    def prepare() -> None:
        try:
            claude.warm()
            bridge.event.emit("progress", "Getting ready")
            ears.tell = lambda text: bridge.event.emit("progress", text)
            ears.start()
            bridge.event.emit("note", "Listening")
            add_to_start_menu(bridge)
        except ClaudeError as e:
            bridge.event.emit("error", str(e))
        except Exception as e:
            log.exception("couldn't start listening")
            bridge.event.emit("error", f"Can't listen: {e}"[:200])

    threading.Thread(target=prepare, name="prepare", daemon=True).start()
    if script:
        threading.Thread(target=script, args=(coach,), name="script", daemon=True).start()
    signal.signal(signal.SIGINT, lambda *_: qt.quit())   # window.levels keeps Python awake to see it
    code = qt.exec()
    window.tray.hide()
    keys.stop()
    ears.stop()
    coach.close()
    if hasattr(claude, "close"):
        claude.close()
    return code
