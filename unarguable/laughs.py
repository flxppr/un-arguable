"""The laugh meter: did they laugh after you said one of its lines?

It only listens for that in the few seconds after such a line. The sound stays in memory, a few seconds of it at a
time. What's kept on disk is the lines that got a laugh, so the next ones can be more like them.
"""

from __future__ import annotations

import json
import logging
import queue
import threading
import time
from collections import deque
from pathlib import Path
from typing import Callable

import numpy as np

from .heat import COMMON
from .models import HOME, ensure
from .transcript import words

log = logging.getLogger(__name__)
RATE = 16000
LAUGHTER = {"Laughter", "Giggle", "Snicker", "Belly laugh", "Chuckle, chortle"}   # out of the model's 527 sounds


def same_line(spoken: str, suggested: str) -> bool:
    """Did you say its line? Nobody reads one out word for word, and a pause cuts it in two."""
    a, b = words(spoken), words(suggested)
    if a == b:
        return True
    x, y = set(a) - COMMON, set(b) - COMMON   # everyone says "yeah I know"; the other words count
    return len(x & y) >= 2 and len(x & y) / min(len(x), len(y)) >= 0.6 and len(x & y) / len(y) >= 0.34


class LaughEar:
    """How much some sound is like laughter, 0 to 1."""

    def __init__(self, threads: int = 1):
        import sherpa_onnx as so

        d = ensure("laughs")
        self._model = so.AudioTagging(so.AudioTaggingConfig(
            model=so.AudioTaggingModelConfig(ced=str(d / "model.int8.onnx"), num_threads=threads),
            labels=str(d / "class_labels_indices.csv"), top_k=527))

    def __call__(self, wave16k: np.ndarray) -> float:
        s = self._model.create_stream()
        s.accept_waveform(RATE, np.asarray(wave16k, np.float32))
        return max((e.prob for e in self._model.compute(s) if e.name in LAUGHTER), default=0.0)


class Laughs:
    # Tried on 1000 made-up scenes with real laughs and real talk, compressed like a call: at this score 19 in 20
    # laughs count, also with people talking over them, and so does 1 in 80 answers without a laugh
    ENOUGH = 0.05
    WAIT = 6.0          # seconds after your line in which a laugh is about it
    WINDOW = 2.0        # seconds it looks at in one go
    STEP = 0.75
    KEEP = 24.0         # seconds of sound it holds on to: the longest line you can say, and what's around it

    def __init__(self, ear: Callable[[np.ndarray], float], on_laugh: Callable[[str], None],
                 clock: Callable[[], float] = time.monotonic):
        self._ear, self._on_laugh, self._clock = ear, on_laugh, clock
        self._sound: dict[str, deque[tuple[float, np.ndarray]]] = {}
        self._lock = threading.Lock()
        self._said: queue.Queue = queue.Queue()
        self._thread = threading.Thread(target=self._run, name="laughs", daemon=True)

    def start(self) -> "Laughs":
        self._thread.start()
        return self

    def stop(self) -> None:
        self._said.put(None)
        self.forget()

    def feed(self, source: str, wave16k: np.ndarray) -> None:
        now = self._clock()
        with self._lock:
            kept = self._sound.setdefault(source, deque())
            kept.append((now, wave16k))
            while kept and now - kept[0][0] > self.KEEP:
                kept.popleft()

    def forget(self) -> None:
        with self._lock:
            self._sound.clear()

    def after(self, line: str, seconds: float) -> None:
        """You've just said this line of its, and it took you that long."""
        self._said.put((line, self._clock(), seconds))

    def _run(self) -> None:
        while (job := self._said.get()) is not None:
            try:
                self._listen(*job)
            except Exception:
                log.exception("laughs")

    def _listen(self, line: str, said: float, seconds: float) -> None:
        began = said - seconds - 0.6   # it takes about that long to notice you're done and write it down
        if self._laughing(began):      # they already were, so it isn't about your line
            return
        look = said
        while look <= said + self.WAIT:
            while (early := look - self._clock()) > 0:
                time.sleep(min(early, 0.1))
            if self._laughing(look):
                self._on_laugh(line)
                return
            look += self.STEP

    def _laughing(self, until: float) -> bool:
        """Anyone, anywhere, in the two seconds up to then."""
        with self._lock:
            parts = [[b for at, b in kept if until - self.WINDOW < at <= until] for kept in self._sound.values()]
        return any(sum(map(len, p)) >= RATE / 2 and self._ear(np.concatenate(p)) >= self.ENOUGH for p in parts if p)


class Landed:
    """The lines that got a laugh, newest last. Only its own lines, never what anyone in the call said."""

    MOST = 60

    def __init__(self, path: Path = HOME / "landed.json"):
        self._path = path
        try:
            kept = json.loads(path.read_text("utf-8"))
            self._lines = [(str(x["line"]), str(x["style"])) for x in kept][-self.MOST:]
        except (OSError, ValueError, KeyError, TypeError):
            self._lines = []

    def add(self, line: str, style: str) -> None:
        self._lines = [x for x in self._lines if x[0] != line][1 - self.MOST:] + [(line, style)]
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps([{"line": a, "style": b} for a, b in self._lines], indent=1,
                                             ensure_ascii=False), "utf-8")
        except OSError as e:
            log.warning("couldn't keep the line that landed: %s", e)

    def best(self, style: str, most: int = 4) -> list[str]:
        return [line for line, s in self._lines if s == style][-most:]
