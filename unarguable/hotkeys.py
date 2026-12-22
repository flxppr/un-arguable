"""Global hotkeys that work while the game has focus (Windows RegisterHotKey).

Adapted from vrchat-agent's hotkey.py (GPL-3.0): one thread and message loop
for all of them. They exist only while the program runs.
"""

from __future__ import annotations

import ctypes
import logging
import sys
import threading
from ctypes import wintypes
from typing import Callable

log = logging.getLogger(__name__)
WM_HOTKEY, WM_QUIT = 0x0312, 0x0012
NOREPEAT = 0x4000
MODS = {"alt": 0x1, "ctrl": 0x2, "shift": 0x4, "win": 0x8}
KEYS = {"end": 0x23, "home": 0x24, "insert": 0x2D, "delete": 0x2E, "pageup": 0x21, "pagedown": 0x22,
        "pause": 0x13, **{f"f{n}": 0x6F + n for n in range(1, 25)},
        **{c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"}}


def parse(combo: str) -> tuple[int, int]:
    """'ctrl+alt+h' -> (modifiers, virtual key)."""
    *mods, key = [part.strip().lower() for part in combo.split("+")]
    if key not in KEYS:
        raise ValueError(f"unknown key {key!r} in {combo!r}")
    flags = NOREPEAT
    for mod in mods:
        if mod not in MODS:
            raise ValueError(f"unknown modifier {mod!r} in {combo!r}: use ctrl, alt, shift or win")
        flags |= MODS[mod]
    return flags, KEYS[key]


class Hotkeys:
    def __init__(self, bindings: dict[str, Callable[[], None]]):
        self.bindings = {combo: (parse(combo), callback) for combo, callback in bindings.items()}
        self.taken: list[str] = []   # combos another program already owns
        self._thread_id = 0
        self._ready = threading.Event()

    def start(self) -> "Hotkeys":
        if sys.platform == "win32":
            threading.Thread(target=self._run, name="hotkeys", daemon=True).start()
            self._ready.wait(2)
        return self

    def _run(self) -> None:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._thread_id = ctypes.WinDLL("kernel32").GetCurrentThreadId()
        callbacks = {}
        for ident, (combo, ((mods, key), callback)) in enumerate(self.bindings.items(), 1):
            if user32.RegisterHotKey(None, ident, mods, key):
                callbacks[ident] = callback
            else:
                self.taken.append(combo)
        self._ready.set()
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY and msg.wParam in callbacks:
                try:
                    callbacks[msg.wParam]()
                except Exception:
                    log.exception("hotkey")
        for ident in callbacks:
            user32.UnregisterHotKey(None, ident)

    def stop(self) -> None:
        if self._thread_id:
            ctypes.WinDLL("user32").PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
