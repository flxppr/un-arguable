import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from unarguable.island import HEIGHT, OPEN_WIDTH, PILL, TOP, Island  # noqa: E402
from unarguable.prompt import Help  # noqa: E402

LONG = Help("word " * 22, "word " * 12, "word " * 16, "THEM")


@pytest.fixture(scope="module")
def qt():
    yield QApplication.instance() or QApplication([])


def settle():
    QTest.qWait(420)


def test_opens_for_help_and_closes_by_itself(qt):
    island = Island(seconds=0.6)
    island.show_help(Help("Nah, that's a myth."))
    settle()
    assert island._w == OPEN_WIDTH and island._h > PILL[1]
    QTest.qWait(300)
    settle()
    assert (island._w, island._h) == PILL and island.help is None


def test_the_longest_answer_fits(qt):
    island = Island()
    island.show_help(LONG)
    needed = sum(island._height(text, f) + gap for text, f, _, gap in island.rows()) + 32
    assert needed <= HEIGHT - TOP - 4


def test_warns_only_when_you_are_wrong(qt):
    island = Island()
    island.show_help(LONG)
    assert island.rows()[0][0] == "They have a point here"
    island.show_help(Help("Fair enough.", point="EVEN"))
    assert island.rows()[0][0] == "Fair enough."


def test_a_note_does_not_close_help_that_came_after(qt):
    island = Island()
    island.show_note("Calm mode", 50)
    island.show_help(Help("Fair enough."))
    QTest.qWait(120)
    assert island.help is not None


def test_never_takes_clicks_or_focus(qt):
    flags = Island().windowFlags()
    assert flags & Qt.WindowType.WindowTransparentForInput and flags & Qt.WindowType.WindowDoesNotAcceptFocus
