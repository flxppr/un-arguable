"""A Start menu shortcut to the .exe, made on its first start.

It's made once. If someone deletes it, it stays deleted; if the folder has
moved since, a shortcut that's still there is pointed at the new place.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from .models import HOME

NOTE = HOME / "start-menu.txt"   # which .exe the shortcut was made for


def start_menu() -> Path:
    return Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Un-arguable.lnk"


def write(link: Path, exe: Path) -> None:
    from . import procloop  # noqa: F401  (sets up COM for this thread the way the audio needs it)
    from comtypes import CLSCTX_INPROC_SERVER, CoCreateInstance
    from comtypes.persist import IPersistFile
    from comtypes.shelllink import IShellLinkW, ShellLink

    shell = CoCreateInstance(ShellLink._reg_clsid_, IShellLinkW, CLSCTX_INPROC_SERVER)
    shell.SetPath(str(exe))
    shell.SetWorkingDirectory(str(exe.parent))
    shell.SetDescription("Hands you the comeback while you argue online")
    shell.QueryInterface(IPersistFile).Save(str(link), True)


def ensure(exe: Path | None = None, link: Path | None = None, note: Path | None = None, write=write) -> bool:
    """Make or repair the shortcut if it's needed. True if it made a new one."""
    if exe is None:
        if sys.platform != "win32" or not getattr(sys, "frozen", False):
            return False   # running from the source
        exe = Path(sys.executable)
    link, note = link or start_menu(), note or NOTE
    made_for = note.read_text("utf-8").strip() if note.exists() else None
    if made_for == str(exe) or (made_for and not link.exists()):
        return False
    new = not link.exists()
    link.parent.mkdir(parents=True, exist_ok=True)
    write(link, exe)
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(str(exe), "utf-8")
    return new
