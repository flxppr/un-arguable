"""Only one copy at a time: two would hear everything twice and fight over the hotkeys."""

from __future__ import annotations

import ctypes
import sys

ALREADY_EXISTS = 183
_held = []   # Windows frees the name when the program ends, however it ends


def first_copy(name: str = "un-arguable") -> bool:
    if sys.platform != "win32":
        return True
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW.restype = ctypes.c_void_p
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = k.CreateMutexW(None, False, f"Local\\{name}")
    if ctypes.get_last_error() == ALREADY_EXISTS:
        k.CloseHandle(handle)
        return False
    _held.append(handle)
    return True


def say_already_running() -> None:
    if sys.platform == "win32":
        ctypes.WinDLL("user32").MessageBoxW(
            None, "Un-arguable is already running.\n\nLook for the black pill at the top of your screen, "
                  "or its icon next to the clock.", "Un-arguable", 0x40)
