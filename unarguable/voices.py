"""Which of them said it: tells the people in a call apart by how they sound.

Nobody is identified. A voice gets a letter once it's been heard for long enough. The letters, and the numbers
they're based on, live in memory only and are gone when you pause or quit. It's a guess: when it can't tell there's
no letter, and in a full lobby about one letter in eight is wrong, so Claude is told not to count on them.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from string import ascii_uppercase
from typing import Callable

import numpy as np

from .models import ensure

RATE = 16000


class VoicePrint:
    """Turns speech into 256 numbers that come out alike for the same person."""

    def __init__(self, threads: int = 1):
        import sherpa_onnx as so

        self._model = so.SpeakerEmbeddingExtractor(so.SpeakerEmbeddingExtractorConfig(
            model=str(ensure("voices")), num_threads=threads))
        self._lock = threading.Lock()

    def __call__(self, wave16k: np.ndarray) -> np.ndarray:
        with self._lock:
            s = self._model.create_stream()
            s.accept_waveform(RATE, np.asarray(wave16k, np.float32))
            s.input_finished()
            return np.array(self._model.compute(s), np.float32)


@dataclass
class Known:
    letter: str
    source: str         # the program it came from: the people in Discord aren't the ones in the game
    total: np.ndarray   # its lines added up, the longer ones counting more
    at: float           # when it was last heard


class Voices:
    # Picked by playing 882 voice lines back as made-up lobbies of 3 to 12 people, half of them under gunfire
    KNOWN = 0.44        # this much alike (1 is the same) to be somebody heard before,
    MARGIN = 0.10       # and this much more than the next best
    NEW = 0.34          # less alike than this to everyone: somebody new
    SHORT, LONG = 0.6, 2.0   # seconds: under SHORT it can't tell, and it takes LONG to be somebody new
    MOST = 5.0          # seconds of a line that are looked at
    KEEP = 1800.0       # who hasn't said anything for this long has left

    def __init__(self, print_: Callable[[np.ndarray], np.ndarray], clock: Callable[[], float] = time.monotonic):
        self._print, self._clock = print_, clock
        self._known: list[Known] = []
        self._lock = threading.Lock()

    def who(self, source: str, wave16k: np.ndarray) -> str:
        """The letter of whoever said this, or nothing if it can't tell."""
        seconds = len(wave16k) / RATE
        if seconds < self.SHORT:
            return ""
        mine = self._print(wave16k[:int(self.MOST * RATE)])
        mine = mine / (np.linalg.norm(mine) + 1e-9)
        weight = min(seconds, self.MOST)
        with self._lock:
            now = self._clock()
            self._known = [k for k in self._known if now - k.at < self.KEEP]
            alike = sorted(((float(k.total @ mine / np.linalg.norm(k.total)), k) for k in self._known
                            if k.source == source), key=lambda pair: -pair[0])
            best = alike[0][0] if alike else -1.0
            if best >= self.KNOWN and (len(alike) < 2 or best - alike[1][0] >= self.MARGIN):
                them = alike[0][1]
                them.at = now
                if seconds >= 2 * self.SHORT:   # too short a line would only blur what it knows
                    them.total = them.total + mine * weight
                return them.letter
            taken = {k.letter for k in self._known}
            letter = next((c for c in ascii_uppercase if c not in taken), "")
            if best >= self.NEW or seconds < self.LONG or not letter:
                return ""
            self._known.append(Known(letter, source, mine * weight, now))
            return letter

    def forget(self) -> None:
        with self._lock:
            self._known.clear()
