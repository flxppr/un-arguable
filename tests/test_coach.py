import time

import pytest

from unarguable.claude import ClaudeError
from unarguable.coach import Coach
from unarguable.laughs import Landed
from unarguable.transcript import THEM, YOU

ANSWER = ("POINT: YOU\nTHEM: MISTAKE | Too narrow to see\nSAY: BEST | Nah, that's a myth.\n"
          "SAY: GOOD | Textbooks aren't proof.\n")


class FakeClaude:
    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    def ask(self, text, on_text=None, timeout=15):
        self.asked.append(text)
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        for i in range(0, len(answer), 7):
            on_text(answer[:i + 7])
        return answer

    def warm(self):
        pass


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


def wait(check, seconds=2):
    end = time.monotonic() + seconds
    while time.monotonic() < end and not check():
        time.sleep(0.005)
    return check()


@pytest.fixture
def setup(tmp_path):
    made = []

    def make(*answers, **kw):
        events, clock, claude = [], Clock(), FakeClaude(*answers)
        kw.setdefault("landed", Landed(tmp_path / "landed.json"))   # never your own
        coach = Coach(claude, lambda k, v: events.append((k, v)), clock=clock, **kw).start()
        made.append(coach)
        return coach, claude, clock, events

    yield make
    for coach in made:
        coach.close()


def argue(coach, clock):
    coach.hear(THEM, "you can literally see the great wall from space")
    clock.now += 2
    coach.hear(YOU, "no you can't that's not true")
    clock.now += 2
    coach.hear(THEM, "yes you can everyone knows that, look it up")


def kinds(events):
    return [k for k, _ in events]


def test_an_argument_gets_help_and_it_grows(setup):
    coach, claude, clock, events = setup(ANSWER)
    argue(coach, clock)
    assert wait(lambda: coach.said)
    shown = [v for k, v in events if k == "help"]
    assert kinds(events)[0] == "thinking"
    assert [len(h.replies) for h in shown] == [0, 1, 2]   # the verdict, then the comebacks
    assert shown[0].them.rating.name == "Mistake" and shown[-1].replies[1].text == "Textbooks aren't proof."
    assert list(coach.said) == ["Nah, that's a myth.", "Textbooks aren't proof."]


def test_normal_chat_never_reaches_claude(setup):
    coach, claude, clock, events = setup(ANSWER)
    for text in ("two on the left", "nice shot", "what are we playing next"):
        coach.hear(THEM, text)
        clock.now += 10
    time.sleep(0.05)
    assert claude.asked == [] and events == []


def test_no_debate_backs_off_and_a_real_one_resets(setup):
    coach, claude, clock, events = setup("SKIP", ANSWER)
    argue(coach, clock)
    assert wait(lambda: "quiet" in kinds(events))
    assert coach.gap == 2 * Coach.GAP
    clock.now += 13
    argue(coach, clock)
    assert wait(lambda: coach.said)
    assert coach.gap == Coach.GAP


def test_a_maybe_is_only_asked_now_and_then(setup):
    coach, claude, clock, events = setup("SKIP")
    for _ in range(4):   # 40 seconds of calm disagreement
        coach.hear(YOU, "some jobs need people")
        coach.hear(THEM, "nah name one job")
        time.sleep(0.05)   # let it answer before the clock moves
        clock.now += 10
    assert len(claude.asked) == 2


def test_larp_mode_helps_when_you_are_asked_something(setup):
    question = "who's your favorite one piece character"
    coach, claude, clock, events = setup(ANSWER)
    coach.hear(THEM, question)
    time.sleep(0.05)
    assert claude.asked == []            # in the other modes that's just chat
    coach.set_mode("larp")
    coach.hear(THEM, question)
    assert wait(lambda: coach.said)
    clock.now += 1
    coach.hear(THEM, question)
    time.sleep(0.05)
    assert len(claude.asked) == 1        # still not every second


def test_troll_mode_needs_no_debate_but_waits_in_between(setup):
    brag = "i swear i'm the best shot in this lobby"
    coach, claude, clock, events = setup(ANSWER, mode="troll")
    coach.hear(THEM, "two on the left")     # too short to play with
    time.sleep(0.05)
    assert claude.asked == []
    coach.hear(THEM, brag)
    assert wait(lambda: coach.said)
    clock.now += Coach.GAP + 1
    coach.hear(THEM, "okay now we go to the other building")
    time.sleep(0.05)
    assert len(claude.asked) == 1
    clock.now += Coach.TROLL_GAP
    coach.hear(THEM, brag)
    assert wait(lambda: len(claude.asked) == 2)


def test_troll_mode_lasts_the_whole_hour_in_a_loud_lobby(setup):
    coach, claude, clock, events = setup(ANSWER, mode="troll")
    asked = []
    coach._request = lambda kind: (asked.append(clock.now), coach._answer(False))   # right here, not on its thread
    for _ in range(900):          # someone brags every four seconds, for an hour
        clock.now += 4
        coach.hear(THEM, "i swear i'm the best shot in this lobby")
    silences = [b - a for a, b in zip(asked, [*asked[1:], clock.now])]
    assert max(silences) < 150 and 30 < len(asked) <= coach.per_hour


def test_not_asked_again_right_away(setup):
    coach, claude, clock, events = setup(ANSWER)
    argue(coach, clock)
    assert wait(lambda: coach.said)
    clock.now += 1
    coach.hear(THEM, "that's bullshit you're wrong prove it")
    time.sleep(0.05)
    assert len(claude.asked) == 1


def test_hourly_limit_stops_automatic_help_but_not_the_button(setup):
    coach, claude, clock, events = setup(ANSWER, per_hour=1)
    argue(coach, clock)
    assert wait(lambda: coach.said)
    clock.now += 20
    argue(coach, clock)
    time.sleep(0.05)
    assert len(claude.asked) == 1
    coach.help_now()
    assert wait(lambda: len(claude.asked) == 2)
    assert "don't SKIP" in claude.asked[1] and "Nah, that's a myth." in claude.asked[1]


def test_paused_is_deaf_and_forgets(setup):
    coach, claude, clock, events = setup(ANSWER)
    coach.hear(THEM, "something private")
    coach.toggle_pause()
    argue(coach, clock)
    coach.help_now()
    time.sleep(0.05)
    assert claude.asked == [] and coach.transcript.recent(now=clock.now) == []
    assert events == [("paused", True)]


def test_errors_are_shown_and_slow_it_down(setup):
    coach, claude, clock, events = setup(ClaudeError("Claude took too long"))
    argue(coach, clock)
    assert wait(lambda: ("error", "Claude took too long") in events)
    assert coach.gap == Coach.MAX_GAP


def test_modes_go_around(setup):
    coach, claude, clock, events = setup(ANSWER)
    for _ in range(5):
        coach.next_mode()
    assert [v for _, v in events] == ["calm", "roast", "larp", "troll", "facts"]


class FakeLaughs:
    def __init__(self):
        self.after_lines = []

    def after(self, line, seconds):
        self.after_lines.append((line, seconds))


def test_saying_its_line_makes_it_listen_for_a_laugh(setup):
    coach, claude, clock, events = setup(ANSWER, mode="roast")
    coach.laughs = FakeLaughs()
    coach.hear(YOU, "nah that's a myth", seconds=1.5)      # nothing was suggested yet
    argue(coach, clock)
    assert wait(lambda: coach.said)
    coach.hear(YOU, "textbooks aren't proof man", seconds=1.8)
    clock.now += Coach.SAID_WITHIN + 1
    coach.hear(YOU, "textbooks aren't proof", seconds=1.6)  # too long ago to be a reply
    assert coach.laughs.after_lines == [("Textbooks aren't proof.", 1.8)]


def test_it_learns_from_what_got_a_laugh(setup):
    coach, claude, clock, events = setup(ANSWER, mode="roast")
    argue(coach, clock)
    assert wait(lambda: coach.said)
    coach.laugh("Textbooks aren't proof."), coach.laugh("Textbooks aren't proof.")   # one laugh, heard twice
    assert [v for k, v in events if k == "laugh"] == [1]
    coach.said.clear()                       # so it can only come from what landed
    coach.help_now()
    assert wait(lambda: len(claude.asked) == 2)
    assert "real laughs" in claude.asked[1] and "Textbooks aren't proof." in claude.asked[1]
    assert "real laughs" not in claude.asked[0]
    coach.set_mode("calm")
    coach.said.clear()
    coach.help_now()
    assert wait(lambda: len(claude.asked) == 3)
    assert "real laughs" not in claude.asked[2]   # every style has its own


def test_older_lines_come_along_only_from_whoever_spoke_last(setup):
    coach, claude, clock, events = setup(ANSWER)
    coach.hear(THEM, "I never blame lag", "A")
    coach.hear(THEM, "the roof is clear", "B")
    clock.now += Coach.CONTEXT + 10
    coach.hear(THEM, "that was so much lag", "A")
    coach.help_now()
    assert wait(lambda: claude.asked)
    assert "THEM A: I never blame lag" in claude.asked[0] and "roof" not in claude.asked[0]
    clock.now += Coach.CONTEXT + 10          # nobody said anything for a while
    assert coach._context() == []


def test_pausing_makes_the_extras_forget_too(setup):
    coach, claude, clock, events = setup(ANSWER)
    forgot = []
    coach.forget.append(lambda: forgot.append(True))
    coach.toggle_pause()
    assert forgot == [True]
