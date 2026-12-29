import json
import threading

import numpy as np
import pytest

from unarguable.laughs import RATE, Landed, Laughs, same_line

LEASE = "We signed a lease. Eleven more months."


@pytest.mark.parametrize("spoken,suggested,yes", [
    ("we signed a lease eleven more months", LEASE, True),
    ("bro we signed a lease", LEASE, True),                               # a pause cuts a line in two
    ("eleven more months man", LEASE, True),
    ("which time", "Which time?", True),
    ("yeah I know that", "Yeah I know, I'm the one who started the group chat.", False),   # everybody says that
    ("why is this map so bad", LEASE, False),
    ("more people should play this", LEASE, False),
])
def test_knows_when_you_said_its_line(spoken, suggested, yes):
    assert same_line(spoken, suggested) is yes


class Scene:
    """What the others can be heard doing, second by second. The stand-in for the model hears laughter in ones."""

    def __init__(self, laughing=()):
        self.now, self.got = 0.0, []
        self.laughs = Laughs(lambda wave: float(wave.mean()), self.got.append, clock=lambda: self.now)
        for tenth in range(300):
            self.now = tenth / 10 + 0.1
            on = any(a <= tenth / 10 < b for a, b in laughing)
            self.laughs.feed("Discord.exe", np.full(RATE // 10, float(on), np.float32))

    def after_a_line(self):
        """You talk from 11 to 13.5 seconds, and at 14.1 it's written down."""
        self.laughs._listen(LEASE, 14.1, 2.5)
        return self.got


def test_a_laugh_after_your_line_counts():
    assert Scene([(14, 16)]).after_a_line() == [LEASE]
    assert Scene([(18, 19)]).after_a_line() == [LEASE]       # it took them a moment


def test_other_laughs_do_not_count():
    assert Scene().after_a_line() == []
    assert Scene([(22, 25)]).after_a_line() == []            # much later, about something else
    assert Scene([(8, 16)]).after_a_line() == []             # they were laughing before you said a word


def test_pausing_forgets_the_sound():
    scene = Scene([(14, 16)])
    scene.laughs.forget()
    assert scene.laughs._sound == {} and scene.after_a_line() == []


def test_it_only_holds_on_to_a_few_seconds():
    kept = Scene().laughs._sound["Discord.exe"]
    assert sum(len(block) for _, block in kept) <= (Laughs.KEEP + 0.2) * RATE


def test_it_listens_on_its_own_thread(monkeypatch):
    monkeypatch.setattr(Laughs, "WAIT", 0.3)
    heard = threading.Event()
    laughs = Laughs(lambda wave: 1.0, lambda line: heard.set())
    monkeypatch.setattr(laughs, "_laughing", lambda until: until >= began)
    began = laughs._clock()
    laughs.start().after(LEASE, 1.0)
    assert heard.wait(2)
    laughs.stop()
    laughs._thread.join(2)
    assert not laughs._thread.is_alive()


def test_lines_that_landed_are_kept_by_style(tmp_path):
    path = tmp_path / "home" / "landed.json"
    landed = Landed(path)
    landed.add("a", "troll"), landed.add("b", "roast"), landed.add("c", "troll"), landed.add("a", "troll")
    assert Landed(path).best("troll") == ["c", "a"] and Landed(path).best("calm") == []
    assert set(json.loads(path.read_text("utf-8"))[0]) == {"line", "style"}      # and nothing else
    for i in range(100):
        landed.add(f"line {i}", "roast")
    assert len(json.loads(path.read_text("utf-8"))) == Landed.MOST and landed.best("roast", 2) == ["line 98", "line 99"]


def test_a_broken_file_is_no_problem(tmp_path):
    for text in ("{oops", '{"a": 1}', "[1, 2]", '[{"line": "x"}]'):
        (tmp_path / "landed.json").write_text(text)
        assert Landed(tmp_path / "landed.json").best("troll") == []
