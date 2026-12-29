import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from unarguable import models  # noqa: E402
from unarguable.app import Ears  # noqa: E402
from unarguable.settings import Settings  # noqa: E402
from unarguable.transcribe import RATE, Listener  # noqa: E402


def listener(who):
    """A listener without its speech models."""
    heard, it = [], object.__new__(Listener)
    it._recognize, it._on_text, it._who = lambda seg: "nice shot", lambda *a: heard.append(a), who
    it._beside = ThreadPoolExecutor(1) if who else None
    it._utterance(np.zeros(RATE * 2, np.float32))
    return heard


def test_every_line_comes_with_whose_voice_it_was():
    assert listener(lambda seg: "B") == [("nice shot", "B", 2.0)]
    assert listener(None) == [("nice shot", "", 2.0)]


def test_a_line_is_never_lost_because_of_the_voice():
    def broken(seg):
        raise RuntimeError("no idea")
    assert listener(broken) == [("nice shot", "", 2.0)]


def test_it_works_without_the_extras(monkeypatch):
    asked = []

    def ensure(name, tell=None):
        asked.append(name)
        raise OSError("no internet")

    monkeypatch.setattr(models, "ensure", ensure)
    ears = Ears(Settings(), None)
    assert ears._extra("voices", lambda: "voices") is None and asked == ["voices"]
    ears.settings.voices = False         # turned off means not even downloaded
    assert ears._extra("voices", lambda: "voices") is None and asked == ["voices"]
    ears.settings.voices = True
    monkeypatch.setattr(models, "ensure", lambda name, tell=None: None)
    assert ears._extra("voices", lambda: "voices") == "voices"
