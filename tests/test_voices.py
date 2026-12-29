import numpy as np
import pytest

from unarguable.voices import RATE, Voices

ANNA, BEN, CARL, BLEND = range(4)     # the last one is two people talking at once
SOUND = np.eye(40, dtype=np.float32)
SOUND[BLEND] = SOUND[ANNA] + SOUND[BEN]


def say(who, seconds=3.0):
    """Stands in for speech: the voice model below reads who it is straight from the samples."""
    return np.full(int(seconds * RATE), who, np.float32)


@pytest.fixture
def voices():
    now = [0.0]
    v = Voices(lambda wave: SOUND[int(wave[0])], clock=lambda: now[0])
    v.now = now
    return v


def test_everyone_keeps_their_own_letter(voices):
    assert [voices.who("call", say(p)) for p in (ANNA, BEN, ANNA, CARL, BEN, ANNA)] == ["A", "B", "A", "C", "B", "A"]


def test_short_lines_only_get_the_letter_of_someone_it_knows(voices):
    assert voices.who("call", say(ANNA, 1.0)) == ""      # too short to be sure it's somebody new
    assert voices.who("call", say(ANNA, 3.0)) == "A"
    assert voices.who("call", say(ANNA, 1.0)) == "A"
    assert voices.who("call", say(ANNA, 0.4)) == ""      # too short for anything


def test_no_letter_when_it_cannot_tell(voices):
    voices.who("call", say(ANNA)), voices.who("call", say(BEN))
    assert voices.who("call", say(BLEND)) == ""          # as much like one as like the other


def test_the_game_and_discord_are_different_people(voices):
    assert voices.who("Discord.exe", say(ANNA)) == "A"
    assert voices.who("gmod.exe", say(ANNA)) == "B"
    assert voices.who("Discord.exe", say(ANNA)) == "A"


def test_people_leave_and_pausing_forgets_everyone(voices):
    voices.who("call", say(ANNA))
    voices.now[0] = Voices.KEEP + 1
    assert voices.who("call", say(BEN)) == "A"           # that letter is free again
    voices.forget()
    assert voices._known == [] and voices.who("call", say(CARL)) == "A"


def test_it_stops_at_z(voices):
    letters = [voices.who("call", say(p)) for p in range(5, 33)]
    assert letters[25] == "Z" and letters[26:] == ["", ""]
