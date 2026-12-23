"""The two things it hears: your microphone, and the apps other people talk through."""

from __future__ import annotations

import logging
import threading
import time
from typing import Callable

import numpy as np

from .procs import root_pid

log = logging.getLogger(__name__)


class Decimator:
    """Streaming 48 kHz -> 16 kHz (low-pass, then every third sample). From vrchat-agent."""

    def __init__(self, factor: int = 3, rate: int = 48000, taps: int = 63):
        m = np.arange(taps) - (taps - 1) / 2
        cutoff = 0.45 / factor
        h = np.sinc(2 * cutoff * m) * np.hamming(taps)
        self.h = (h / h.sum()).astype(np.float32)
        self.factor, self.pos = factor, 0
        self.hist = np.zeros(taps - 1, np.float32)

    def __call__(self, x: np.ndarray) -> np.ndarray:
        if len(x) == 0:
            return np.zeros(0, np.float32)
        joined = np.concatenate([self.hist, x])
        y = np.convolve(joined, self.h, "valid")
        self.hist = joined[-(len(self.h) - 1):]
        start = (-self.pos) % self.factor
        self.pos += len(x)
        return y[start::self.factor].astype(np.float32)


def loudness(block: np.ndarray) -> float:
    """0 for silence, 1 for shouting, in steps the ear would call even (-50 to -15 dB)."""
    rms = float(np.sqrt(np.mean(np.square(block)))) if len(block) else 0.0
    return min(1.0, max(0.0, (20 * np.log10(rms + 1e-9) + 50) / 35))


class Source:
    """Audio on its own thread, handed to `feed` as 16 kHz mono. Reconnects by itself."""

    RETRY = 3.0

    def __init__(self, name: str, feed: Callable[[np.ndarray], None]):
        self.name, self._feed = name, feed
        self.connected = False
        self.loud = 0.0     # of the last block, 0 to 1
        self.error = ""
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name=f"audio-{name}", daemon=True)

    def start(self) -> "Source":
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(3)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self._listen(Decimator())
            except Exception as e:
                if str(e) != self.error:
                    log.warning("%s: %s", self.name, e)
                self.error = str(e)
            self.connected, self.loud = False, 0.0
            self._stop.wait(self.RETRY)

    def _push(self, down: Decimator, block: np.ndarray) -> None:
        self.connected, self.error = True, ""
        mono = block.mean(axis=1) if block.ndim == 2 else block
        self.loud = loudness(mono)
        self._feed(down(mono.astype(np.float32)))

    def _listen(self, down: Decimator) -> None:
        raise NotImplementedError


class Mic(Source):
    """You: the microphone Windows uses by default, or one picked by name."""

    def __init__(self, feed, device: str = ""):
        super().__init__("mic", feed)
        self.device = device

    def _listen(self, down: Decimator) -> None:
        from . import procloop  # noqa: F401  (loads soundcard and comtypes in the right order)
        import soundcard as sc

        mic = sc.get_microphone(self.device) if self.device else sc.default_microphone()
        with mic.recorder(samplerate=48000, channels=1, blocksize=1920) as rec:
            while not self._stop.is_set():
                self._push(down, rec.record(numframes=1920))


class App(Source):
    """Them: one program's sound, and nothing else playing on the PC."""

    def __init__(self, feed, exe: str):
        super().__init__(exe, feed)
        self.exe = exe

    def _listen(self, down: Decimator) -> None:
        pid = root_pid(self.exe)
        if pid is None:
            raise RuntimeError(f"{self.exe} isn't running")
        from .procloop import ProcessCapture

        with ProcessCapture(pid) as cap:
            self.connected, self.error = True, ""
            quiet, check = 0, time.monotonic() + self.RETRY
            while not self._stop.wait(0.03):
                if time.monotonic() >= check:   # by the clock: a closed program still sends silence
                    if root_pid(self.exe) != pid:   # closed or restarted
                        return
                    check = time.monotonic() + self.RETRY
                block = cap.read()
                quiet = 0 if len(block) else quiet + 1
                if len(block):
                    self._push(down, block)
                elif quiet == 5:
                    self.loud = 0.0
