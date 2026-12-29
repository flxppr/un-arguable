"""Does a packaged copy have everything in it? un-arguable.exe selftest report.json

A windowed .exe has nowhere to print, so the result goes to a file. It loads
each heavy part for real, but doesn't listen to anything.
"""

from __future__ import annotations

import json
import sys
import threading
import time
import traceback
from pathlib import Path


def run(report: Path, ask: bool = False) -> int:
    results = {}

    def check(name, fn) -> None:
        start = time.monotonic()
        try:
            results[name] = {"ok": True, "detail": fn(), "seconds": round(time.monotonic() - start, 2)}
        except Exception as e:
            results[name] = {"ok": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-900:]}

    def speech():
        import numpy as np

        from .transcribe import Listener, Recognizer
        recognize = Recognizer()
        Listener(recognize, print).stop()
        return f"silence is {recognize(np.zeros(16000, np.float32))!r}"

    def voices():
        import numpy as np

        from .voices import VoicePrint, Voices
        hum = np.sin(np.arange(48000) * 0.05).astype(np.float32) * 0.1
        return f"a hum is {Voices(VoicePrint()).who('test', hum)!r}"

    def laughs():
        import numpy as np

        from .laughs import LaughEar
        return f"silence is {LaughEar()(np.zeros(32000, np.float32)):.3f}"

    def audio():
        from . import procloop  # noqa: F401
        import soundcard as sc
        return f"{len(sc.all_microphones())} microphones"

    def window():
        from PySide6.QtWidgets import QApplication

        from .cli import CANNED
        from .island import Island
        from .prompt import read
        app = QApplication.instance() or QApplication([])  # noqa: F841
        island = Island()
        island.show_help(read(CANNED[2]))
        return f"{len(island.rows)} rows, picture {island.grab().width()} px wide"

    def start_menu():
        from tempfile import TemporaryDirectory

        from . import shortcut
        with TemporaryDirectory() as folder:   # a throwaway one, not your real Start menu
            link = Path(folder) / "test.lnk"
            shortcut.write(link, Path(sys.executable))
            return f"{link.stat().st_size} bytes"

    def claude():
        from .claude import Claude, find
        if not ask:
            return str(find())
        c = Claude("Answer with one word.", "haiku")
        try:
            return c.ask("Say ready.", timeout=30)
        finally:
            c.close()

    check("window", window)
    for name, fn in (("audio", audio), ("speech", speech), ("voices", voices), ("laughs", laughs), ("shortcut", start_menu), ("claude", claude)):
        # off the window's thread, as in the app: Qt and the audio library each want COM their own way
        thread = threading.Thread(target=check, args=(name, fn))
        thread.start()
        thread.join()
    report.write_text(json.dumps(results, indent=2), "utf-8")
    return 0 if all(r["ok"] for r in results.values()) else 1
