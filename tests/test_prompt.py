from unarguable.prompt import Help, build, read
from unarguable.transcript import THEM, YOU, Line

FULL = "POINT: THEM\nSAY: Okay, I had that backwards.\nHOLE: The earth orbits the sun.\nFACT: It takes 365.25 days."


def test_reads_every_field():
    h = read(FULL)
    assert h == Help("Okay, I had that backwards.", "The earth orbits the sun.", "It takes 365.25 days.", "THEM")
    assert h.you_are_wrong


def test_skip_and_junk_are_no_debate():
    assert read("SKIP") is None
    assert read("") is None
    assert read("POINT: YOU") is None


def test_half_written_lines_wait():
    assert read("POINT: YOU\nSAY: Nah that's", done=False) is None
    assert read("POINT: YOU\nSAY: Nah that's a myth.\nHOL", done=False) == Help("Nah that's a myth.", point="YOU")


def test_forgives_markdown_and_quotes():
    h = read('**POINT:** YOU (mostly)\n**SAY:** "Source: trust me isn\'t one."')
    assert h.say == "Source: trust me isn't one." and h.point == "YOU"


def test_keeps_quotes_inside_a_line():
    h = read('SAY: Nope.\nHOLE: "Everyone knows" isn\'t evidence.')
    assert h.hole == '"Everyone knows" isn\'t evidence.'


def test_message_has_both_sides_and_what_was_suggested():
    text = build([Line(THEM, "prove it", 0), Line(YOU, "ok", 1)], "calm", ["try this"], asked=True)
    assert text.index("THEM: prove it") < text.index("YOU: ok")
    assert "try this" in text and "don't SKIP" in text and "temperature" in text
