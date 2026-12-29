"""What was said in the last few minutes. Lives in memory only and is never written to disk."""

from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass, field

YOU, THEM = "you", "them"


@dataclass(frozen=True)
class Line:
    who: str
    text: str
    at: float = field(default_factory=time.monotonic)
    voice: str = ""      # a letter that tells the others apart, if it could tell


def words(text: str) -> list[str]:
    return re.findall(r"[^\W_]+(?:'[^\W_]+)?", text.lower())


def same_words(a: str, b: str) -> bool:
    """Nearly the same sentence: what a mic picks up when friends come out of the speakers."""
    x, y = set(words(a)), set(words(b))
    return min(len(x), len(y)) >= 3 and len(x & y) / min(len(x), len(y)) >= 0.75


class Transcript:
    def __init__(self, keep_seconds: float = 180, keep_lines: int = 40, echo_seconds: float = 4):
        self.keep_seconds, self.keep_lines, self.echo_seconds = keep_seconds, keep_lines, echo_seconds
        self._lines: list[Line] = []
        self._lock = threading.Lock()

    def add(self, who: str, text: str, at: float | None = None, voice: str = "") -> Line | None:
        """Keep a line. None if it was only the speakers leaking into the mic."""
        line = Line(who, " ".join(text.split()), time.monotonic() if at is None else at, voice)
        with self._lock:
            near = [o for o in self._lines
                    if o.who != who and line.at - o.at <= self.echo_seconds and same_words(o.text, line.text)]
            if near and who == YOU:
                return None
            for o in near:   # the leak was transcribed first: the words were theirs
                self._lines.remove(o)
            self._lines.append(line)
            self._lines = [o for o in self._lines if line.at - o.at <= self.keep_seconds][-self.keep_lines:]
        return line

    def recent(self, seconds: float | None = None, now: float | None = None) -> list[Line]:
        now = time.monotonic() if now is None else now
        with self._lock:
            return [o for o in self._lines if seconds is None or now - o.at <= seconds]

    def clear(self) -> None:
        with self._lock:
            self._lines.clear()
