import sys
import time

import numpy as np
import pytest

from unarguable.audio import App, Decimator, Source, loudness
from unarguable.procs import root_pid, running


def tone(freq, seconds=0.5, rate=48000):
    return np.sin(2 * np.pi * freq * np.arange(int(seconds * rate)) / rate).astype(np.float32)


@pytest.mark.parametrize("freq,kept", [(1000, True), (11000, False)])
def test_decimator_keeps_speech_and_cuts_alias(freq, kept):
    d, x = Decimator(), tone(freq)
    y = np.concatenate([d(x[k:k + 500]) for k in range(0, len(x), 500)])
    assert len(y) == pytest.approx(len(x) / 3, abs=2)
    rms = float(np.sqrt(np.mean(y[200:] ** 2)))
    assert rms == pytest.approx(0.707, rel=0.05) if kept else rms < 0.05


def test_loudness_runs_from_silence_to_shouting():
    steps = [loudness(tone(300) * a) for a in (0, 0.003, 0.03, 0.1, 1)]
    assert steps[0] == 0 and steps[-1] == 1 and steps == sorted(steps) and 0.3 < steps[2] < 0.7
    assert loudness(np.zeros(0, np.float32)) == 0


def test_root_of_a_tree_of_the_same_program():
    table = [(10, 1, "explorer.exe"), (31, 30, "Discord.exe"), (30, 10, "Discord.exe"), (32, 30, "Discord.exe")]
    assert root_pid("discord.exe", table) == 30
    assert root_pid("gmod.exe", table) is None


@pytest.mark.skipif(sys.platform != "win32", reason="Windows")
def test_running_lists_this_python():
    import os
    assert os.getpid() in [pid for pid, _, _ in running()]


def test_source_reconnects_after_an_error():
    got = []

    class Flaky(Source):
        RETRY = 0.01
        tries = 0

        def _listen(self, down):
            self.tries += 1
            if self.tries < 3:
                raise RuntimeError("not running")
            self._push(down, np.ones((480, 2), np.float32))
            self._stop.wait()

    s = Flaky("x", got.append).start()
    end = time.monotonic() + 3
    while not got and time.monotonic() < end:
        time.sleep(0.01)
    assert s.connected and s.error == "" and len(got[0]) == 160 and s.loud == 1
    s.stop()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows")
def test_app_follows_a_game_that_restarts(monkeypatch):
    """Windows goes on sending silence for a program that has closed, so silence can't be the sign."""
    pids, captured = [1], []

    class Capture:
        def __init__(self, pid):
            captured.append(pid)

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            pass

        def read(self):
            return np.zeros((480, 2), np.float32)

    monkeypatch.setattr("unarguable.procloop.ProcessCapture", Capture)
    monkeypatch.setattr("unarguable.audio.root_pid", lambda exe: pids[0])
    monkeypatch.setattr(App, "RETRY", 0.05)
    app = App(lambda block: None, "game.exe").start()
    try:
        for pid in (1, None, 2):    # open, closed, open again
            pids[0] = pid
            end = time.monotonic() + 3
            while (app.connected if pid is None else captured[-1:] != [pid]) and time.monotonic() < end:
                time.sleep(0.01)
            assert app.connected is False if pid is None else captured[-1] == pid
    finally:
        app.stop()
    assert captured == [1, 2]
