from unarguable.transcript import THEM, YOU, Transcript


def texts(t):
    return [(line.who, line.text) for line in t.recent(now=0)]


def test_old_lines_are_forgotten():
    t = Transcript(keep_seconds=60)
    t.add(THEM, "first thing said", at=0)
    t.add(YOU, "second thing said", at=61)
    assert [line.text for line in t.recent(now=61)] == ["second thing said"]


def test_only_the_last_lines_are_kept():
    t = Transcript(keep_lines=3)
    for i in range(10):
        t.add(YOU, f"number {i}", at=i)
    assert [line.text for line in t.recent(now=10)] == ["number 7", "number 8", "number 9"]


def test_speakers_leaking_into_the_mic_are_not_you():
    t = Transcript()
    t.add(THEM, "The moon landing was filmed in a studio.", at=0)
    assert t.add(YOU, "the moon landing was filmed in studio", at=1) is None
    assert texts(t) == [(THEM, "The moon landing was filmed in a studio.")]


def test_a_leak_heard_first_is_given_back_to_them():
    t = Transcript()
    t.add(YOU, "the moon landing was filmed in studio", at=0)
    t.add(THEM, "The moon landing was filmed in a studio.", at=1)
    assert texts(t) == [(THEM, "The moon landing was filmed in a studio.")]


def test_short_agreement_and_late_repeats_are_kept():
    t = Transcript()
    t.add(THEM, "no way", at=0)
    assert t.add(YOU, "no way", at=1)
    t.add(THEM, "you never even played that game", at=2)
    assert t.add(YOU, "you never even played that game", at=20)   # quoting them back


def test_clear():
    t = Transcript()
    t.add(YOU, "hello there")
    t.clear()
    assert t.recent() == []
