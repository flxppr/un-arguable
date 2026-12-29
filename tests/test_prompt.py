from unarguable.prompt import SYSTEM, build, read
from unarguable.ratings import RATINGS, find
from unarguable.transcript import THEM, YOU, Line

FULL = """POINT: THEM
THEM: BRILLIANT | Earth orbits the Sun
YOU: BLUNDER | Backwards, and "look it up" backfires
SAY: BEST | Yeah, I had that backwards.
SAY: GREAT | The year part was right, though.
SAY: GOOD | Okay, don't look it up.
FACT: One orbit takes 365.25 days."""


def names(help_):
    return [r.rating.name for r in help_.replies]


def test_reads_every_field():
    h = read(FULL)
    assert h.you_are_wrong and h.fact == "One orbit takes 365.25 days."
    assert (h.them.rating.name, h.them.why) == ("Brilliant", "Earth orbits the Sun")
    assert (h.you.rating.mark, h.you.why) == ("??", 'Backwards, and "look it up" backfires')
    assert names(h) == ["Best", "Great", "Good"] and h.replies[0].text == "Yeah, I had that backwards."


def test_skip_and_junk_are_no_debate():
    for answer in ("SKIP", "", "POINT: YOU", "THEM: BLUNDER | no comeback followed"):
        assert read(answer) is None


def test_it_grows_as_it_is_written():
    assert read(FULL[:30], done=False) is None                      # half of the first verdict
    h = read(FULL[:FULL.index("SAY: BEST") + 14], done=False)
    assert h.them and h.you and h.replies == ()                     # verdicts show before any comeback
    h = read(FULL[:FULL.index("SAY: GOOD")], done=False)
    assert names(h) == ["Best", "Great"]


def test_the_best_comeback_comes_first_and_three_is_enough():
    h = read("SAY: GOOD | a\nSAY: BRILLIANT | b\nSAY: GREAT | c\nSAY: BEST | d")
    assert [(r.rating.name, r.text) for r in h.replies] == [("Brilliant", "b"), ("Great", "c"), ("Good", "a")]


def test_larp_mode_explains_the_topic():
    h = read("KNOW: Anime where Light kills with a notebook.\nSAY: BE", done=False)
    assert h.know == "Anime where Light kills with a notebook." and h.replies == ()
    assert "next to nothing" in build([Line(THEM, "seen it?", 0)], "larp")
    assert read("KNOW: something") is None   # an explanation alone is no help


def test_troll_mode_baits_and_has_limits():
    text = build([Line(THEM, "I saw you kill him", 0)], "troll")
    assert "bait them" in text and "never about race" in text


def test_letters_tell_people_apart_but_stay_secret():
    text = build([Line(THEM, "prove it", 0, "B"), Line(THEM, "yeah", 1), Line(YOU, "ok", 2)])
    assert "THEM B: prove it" in text and "THEM: yeah" in text and "YOU: ok" in text
    assert "never write one in your answer" in SYSTEM


def test_only_english_is_shown():
    h = read("POINT: YOU\nTHEM: MISTAKE | \u03bb\u03ac\u03b8\u03bf\u03c2\nSAY: BEST | \u03ba\u03ac\u03bd\u03b5\u03b9\u03c2 \u03bb\u03ac\u03b8\u03bf\u03c2\n"
             "SAY: GOOD | nah, Pokémon and \u03c0 are fine\nFACT: \u03bd\u03b1\u03b9")
    assert [r.text for r in h.replies] == ["nah, Pokémon and \u03c0 are fine"]
    assert h.them is None and h.fact == "" and h.point == "YOU"
    assert read("SAY: BEST | \u03ba\u03ac\u03bd\u03b5\u03b9\u03c2 \u03bb\u03ac\u03b8\u03bf\u03c2") is None


def test_forgives_markdown_quotes_and_missing_ratings():
    h = read('**POINT:** YOU (mostly)\n**THEM:** **Mistake** | nope\n**SAY:** "Trust me isn\'t a source."\n'
             'SAY: SPICY | so spicy')
    assert h.point == "YOU" and h.them.rating.name == "Mistake"
    assert [r.text for r in h.replies] == ["Trust me isn't a source.", "SPICY | so spicy"]
    assert names(h) == ["Good", "Good"]


def test_keeps_quotes_inside_a_line():
    assert read('SAY: BEST | "Everyone knows" isn\'t evidence.').replies[0].text == '"Everyone knows" isn\'t evidence.'


def test_nobody_says_a_dash():
    h = read("SAY: BEST | yeah \u2014 that's a well-known one\nSAY: GOOD | nope - try again")
    assert [r.text for r in h.replies] == ["yeah, that's a well-known one", "nope, try again"]


def test_claude_is_told_about_every_rating():
    assert all(name.upper() in SYSTEM for name in RATINGS)
    assert find("blunder") is RATINGS["Blunder"] and find("epic") is None


def test_message_has_both_sides_and_what_was_suggested():
    text = build([Line(THEM, "prove it", 0), Line(YOU, "ok", 1)], "calm", ["try this"], asked=True)
    assert text.index("THEM: prove it") < text.index("YOU: ok")
    assert "try this" in text and "don't SKIP" in text and "temperature" in text
