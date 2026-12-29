"""Speech to text on this PC: Silero finds each utterance, Parakeet writes it down.

One recognizer is shared by both sides, since it's the big one (about 600 MB
in memory); each side gets its own voice detector so they can talk over each
other. Adapted from vrchat-agent's speech.py (GPL-3.0).
"""

from __future__ import annotations

import logging
import queue
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

import numpy as np

from .models import ensure

log = logging.getLogger(__name__)
RATE = 16000


class Recognizer:
    def __init__(self, threads: int = 4):
        import sherpa_onnx as so

        d = ensure("asr")
        self._asr = so.OfflineRecognizer.from_transducer(
            encoder=str(d / "encoder.int8.onnx"), decoder=str(d / "decoder.int8.onnx"),
            joiner=str(d / "joiner.int8.onnx"), tokens=str(d / "tokens.txt"),
            model_type="nemo_transducer", num_threads=threads)
        self._lock = threading.Lock()

    def __call__(self, wave16k: np.ndarray) -> str:
        with self._lock:
            s = self._asr.create_stream()
            s.accept_waveform(RATE, np.asarray(wave16k, np.float32))
            self._asr.decode_stream(s)
            return s.result.text.strip()


class Listener:
    """One side of the conversation. Feed it 16 kHz mono; `on_text(text, voice, seconds)` gets each utterance.
    `who`, if there is one, says whose voice it was."""

    def __init__(self, recognize: Callable[[np.ndarray], str], on_text: Callable[[str, str, float], None],
                 who: Callable[[np.ndarray], str] | None = None):
        import sherpa_onnx as so

        vc = so.VadModelConfig()
        vc.silero_vad.model = str(ensure("vad"))
        vc.silero_vad.min_silence_duration = 0.35
        vc.silero_vad.min_speech_duration = 0.25
        vc.silero_vad.max_speech_duration = 12   # a rant is cut up, so help comes before it ends
        vc.silero_vad.threshold = 0.5
        vc.sample_rate = RATE
        self._vad = so.VoiceActivityDetector(vc, buffer_size_in_seconds=30)
        self._recognize, self._on_text, self._who = recognize, on_text, who
        self._beside = ThreadPoolExecutor(1, "who") if who else None
        self._q: queue.Queue = queue.Queue(maxsize=1000)
        self._buf = np.zeros(0, np.float32)
        self.talking = False
        self._thread = threading.Thread(target=self._run, name="listener", daemon=True)
        self._thread.start()

    def feed(self, samples: np.ndarray) -> None:
        try:
            self._q.put_nowait(samples)
        except queue.Full:
            pass

    def stop(self) -> None:
        self._q.put(None)
        self._thread.join(3)
        if self._beside:
            self._beside.shutdown(wait=False)

    def _run(self) -> None:
        while (chunk := self._q.get()) is not None:
            self._buf = np.concatenate([self._buf, chunk])
            while len(self._buf) >= 512:
                self._vad.accept_waveform(self._buf[:512])
                self._buf = self._buf[512:]
            self.talking = self._vad.is_speech_detected()
            while not self._vad.empty():
                seg = np.array(self._vad.front.samples, np.float32)
                self._vad.pop()
                try:
                    self._utterance(seg)
                except Exception:
                    log.exception("couldn't transcribe that one")

    def _utterance(self, seg: np.ndarray) -> None:
        # both at the same time, so knowing whose voice it is doesn't make the answer come later
        voice = self._beside.submit(self._who, seg) if self._beside else None
        text = self._recognize(seg)
        if len(re.sub(r"\W", "", text)) < 2:
            return
        letter = ""
        if voice:
            try:
                letter = voice.result(2)
            except Exception:
                log.exception("couldn't tell whose voice that was")
        self._on_text(text, letter, len(seg) / RATE)
