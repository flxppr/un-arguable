import pytest

from unarguable.heat import HOT, WARM, asks, heat
from unarguable.transcript import THEM, YOU, Line


def score(*lines):
    talk = [Line(who, text, at=i * 3.0) for i, (who, text) in enumerate(lines)]
    return heat(talk, now=len(lines) * 3.0)


ARGUMENTS = [
    [(THEM, "bro you can literally see the great wall of china from space"), (YOU, "no you can't"),
     (THEM, "yes you can everyone knows that it's in every textbook")],
    [(THEM, "you threw the round you had the bomb and just stood there"), (YOU, "I was covering you"),
     (THEM, "covering what, that's bullshit, you always do this")],
    [(YOU, "the earth is not flat"), (THEM, "prove it then, where's your proof")],
    [(YOU, "I don't think that's right"), (THEM, "you don't even know what you're talking about, look it up")],
]
CALM_DEBATES = [
    [(THEM, "a hot dog is a sandwich"), (YOU, "it's not a sandwich"),
     (THEM, "it's meat between bread that is a sandwich by definition")],
    [(THEM, "messi is washed ronaldo clears him easily"), (YOU, "ronaldo has less assists though"),
     (THEM, "assists don't matter goals matter")],
    [(THEM, "the pyramids were built by slaves"), (YOU, "they were paid workers"),
     (THEM, "no they weren't that's what they teach you in school")],
    [(THEM, "ai is going to take every job in five years"), (YOU, "no chance some jobs need people"),
     (THEM, "name one job")],
]
CHAT = [
    [(THEM, "no don't go there there's a guy"), (YOU, "I got him"), (THEM, "nah there's another one behind you")],
    [(THEM, "what gun is that"), (YOU, "the deagle it's the best one"), (THEM, "where do I buy it")],
    [(THEM, "I'm so tired today"), (YOU, "same I didn't sleep"), (THEM, "one more game then bed")],
    [(THEM, "two on the left two on the left"), (YOU, "he's behind the crate"), (THEM, "nice shot push push")],
    [(THEM, "what are we playing tonight"), (YOU, "maybe some gmod"), (THEM, "alright let me eat first")],
    [(THEM, "no way that was insane"), (YOU, "did you see that"), (THEM, "clip it clip it")],
    [(YOU, "one sec my mom is calling"), (THEM, "all good take your time")],
]


@pytest.mark.parametrize("lines", ARGUMENTS)
def test_heated_arguments_are_hot(lines):
    assert score(*lines) >= HOT


@pytest.mark.parametrize("lines", CALM_DEBATES)
def test_calm_debates_are_at_least_warm(lines):
    assert score(*lines) >= WARM


@pytest.mark.parametrize("lines", CHAT)
def test_normal_chat_is_not_hot(lines):
    assert score(*lines) < HOT


def test_knows_a_question():
    for text in ("who's your favorite one piece character", "Bro have you seen death note", "you've watched it, right?",
                 "okay then which part is better"):
        assert asks(text), text
    for text in ("two on the left", "nice shot push push", "really?", "that part was insane"):
        assert not asks(text), text


def test_it_cools_down():
    talk = [Line(w, t, at=0) for w, t in ARGUMENTS[0]]
    assert heat(talk, now=1) >= HOT > heat(talk, now=38)
