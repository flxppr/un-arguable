import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QRectF, Qt  # noqa: E402
from PySide6.QtGui import QImage, QPainter  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from unarguable import art  # noqa: E402
from unarguable.island import IDLE, OPEN_WIDTH, TALKING, TALLEST, Island  # noqa: E402
from unarguable.prompt import MODES, Help, Reply, Verdict  # noqa: E402
from unarguable.ratings import RATINGS  # noqa: E402

BEST, BLUNDER, BRILLIANT = RATINGS["Best"], RATINGS["Blunder"], RATINGS["Brilliant"]
SHORT = Help((Reply(BEST, "Nah, that's a myth."),))
LONG = Help((Reply(BEST, "wording " * 20), Reply(BEST, "wording " * 12), Reply(BEST, "wording " * 12)),
            Verdict(BEST, "wording " * 7), Verdict(BLUNDER, "wording " * 7), "wording " * 14, "THEM")


@pytest.fixture(scope="module")
def qt():
    yield QApplication.instance() or QApplication([])


def size(island):
    return island._w.value, island._h.value


def settled(island):
    for _ in range(200):
        QTest.qWait(20)
        if not island._frame.isActive():
            return True
    return False


def test_opens_for_help_closes_by_itself_and_stops_drawing(qt):
    island = Island(seconds=1.8)
    island.show_help(SHORT)
    assert settled(island)
    assert island._w.value == OPEN_WIDTH and island._h.value > IDLE[1]
    QTest.qWait(1900)
    assert settled(island) and size(island) == IDLE and island.help is None


def test_a_rambling_answer_still_fits(qt):
    island = Island()
    island.show_help(LONG)
    assert island.target()[1] <= TALLEST
    assert "say0" in [row.key for row in island.rows]
    assert all(a.y + a.height <= b.y for a, b in zip(island.rows, island.rows[1:]))


def test_warns_only_when_you_are_wrong(qt):
    island = Island()
    island.show_help(LONG)
    assert island.rows[0].text == "They have a point here"
    island.show_help(SHORT)
    assert island.rows[0].text == "Nah, that's a myth."


def test_rows_that_were_there_do_not_fade_in_again(qt):
    island = Island()
    island.show_help(Help((), Verdict(BLUNDER, "nope")))
    born = island._born["them"]
    QTest.qWait(30)
    island.show_help(Help(SHORT.replies, Verdict(BLUNDER, "nope")))
    assert island._born["them"] == born < island._born["say0"]


def test_a_brilliant_comeback_sparkles_once(qt):
    island = Island()
    island.show_help(Help(SHORT.replies, Verdict(BRILLIANT, "their claim")))
    assert not island._sparks                       # only for something you can say
    line = Reply(BRILLIANT, "two thousand hours and you're still on bounce testing")
    island.show_help(Help((line,)))
    sparks = island._sparks
    assert sparks
    island.show_help(Help((line, *SHORT.replies)))   # the same answer, still growing
    assert island._sparks is sparks
    assert settled(island) and not island._sparks    # over, and it stops drawing


def test_the_explainer_comes_before_the_lines(qt):
    island = Island(mode="larp")
    island.show_help(Help(SHORT.replies, Verdict(BLUNDER, "nope"), know="An anime about a notebook."))
    assert [row.key for row in island.rows] == ["them", "know", "say0"]
    assert island.rows[0].label == "Them: Blunder" and island.rows[1].icon == "larp"


def test_being_wrong_on_purpose_gets_no_warning(qt):
    wrong = Help(SHORT.replies, point="THEM")
    for mode, keys in (("roast", ["wrong", "say0"]), ("troll", ["say0"])):
        island = Island(mode=mode)
        island.show_help(wrong)
        assert [row.key for row in island.rows] == keys


def test_widens_while_someone_talks(qt):
    island = Island()
    island.set_sound(True, 0, 0.8)
    QTest.qWait(900)
    assert size(island) == TALKING and island._shown["them"] > 0.7 and island._frame.isActive()
    island.set_sound(True, 0, 0)
    assert settled(island) and size(island) == IDLE


def test_paused_ignores_sound(qt):
    island = Island()
    island.set_paused(True)
    island.set_sound(True, 0.9, 0.9)
    assert settled(island) and size(island) == IDLE


def test_a_note_does_not_close_help_that_came_after(qt):
    island = Island()
    island.show_note("Calm", 50)
    island.show_help(SHORT)
    QTest.qWait(120)
    assert island.help is not None


def test_a_long_note_is_never_cut_off(qt):
    def picture(note):
        island = Island()
        island.show_note(note, 60_000)
        assert settled(island)
        return island.target(), island.grab().toImage()

    words = "word " * 38                      # with the end, the 200 characters an error can have
    (wide, tall), end = picture(words + "the end")
    assert wide == OPEN_WIDTH and tall > 36
    assert end != picture(words + "t")[1]     # its last words can be seen
    assert picture("x" * 198 + "yy")[1] != picture("x" * 198)[1]   # also without a space to break at, as in a path
    assert picture("Calm")[0][1] == 36        # a short one looks like it always did


def test_never_takes_clicks_or_focus(qt):
    flags = Island().windowFlags()
    assert flags & Qt.WindowType.WindowTransparentForInput and flags & Qt.WindowType.WindowDoesNotAcceptFocus


def test_clicking_the_closed_pill(qt):
    island, clicks = Island(), []
    island.pad.clicked.connect(lambda: clicks.append(1))
    island.show()
    pad = island.pad
    assert pad.isVisible() and (pad.width(), pad.height()) == IDLE
    assert pad.geometry().center().x() - island.geometry().center().x() in (-1, 0, 1)
    QTest.mouseClick(pad, Qt.MouseButton.LeftButton)
    QTest.mouseClick(pad, Qt.MouseButton.RightButton)
    assert clicks == [1]
    assert pad.windowFlags() & Qt.WindowType.WindowDoesNotAcceptFocus
    island.show_help(SHORT)
    assert not pad.isVisible()       # open, it must not block the game
    island.collapse()
    assert pad.isVisible()
    island.hide()
    assert not pad.isVisible()


def test_changing_the_style_throws_confetti_that_ends(qt):
    island = Island()
    for mode in ("calm", "roast", "larp", "troll", "facts", "calm", "roast"):   # clicking like mad
        island.set_mode(mode)
    assert len(island._thrown) == 4
    colors = {piece.color.name() for piece in island._thrown[-1][1]}
    assert art.MODE_COLORS["roast"].name() in colors and art.MODE_COLORS["calm"].name() not in colors
    assert settled(island) and not island._thrown


def test_a_laugh_shows_a_face_and_confetti_and_then_goes(qt):
    island = Island(mode="calm")
    island.show_help(SHORT)
    island.show_laugh(3)
    assert island.note == "They laughed, that's 3 so far" and island.laughed and not island.rows
    assert art.LAUGH.name() in {piece.color.name() for piece in island._thrown[-1][1]}
    island.show_note("Roast", 60_000)
    assert not island.laughed


def test_every_badge_and_icon_draws_something_different(qt):
    seen = set()
    for draw in ([lambda p, r=r: art.badge(p, QRectF(2, 2, 28, 28), r) for r in RATINGS.values()]
                 + [lambda p, m=m: art.mode_icon(p, QRectF(0, 0, 32, 32).center(), m) for m in MODES]
                 + [lambda p: art.laugh(p, QRectF(0, 0, 32, 32).center())]):
        image = QImage(32, 32, QImage.Format.Format_ARGB32)
        image.fill(0)
        p = QPainter(image)
        draw(p)
        p.end()
        seen.add(bytes(image.constBits()))
    assert len(seen) == len(RATINGS) + len(MODES) + 1
