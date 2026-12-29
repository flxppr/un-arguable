"""Decides when to ask Claude, and passes on what comes back."""

from __future__ import annotations

import logging
import threading
import time
from collections import deque
from typing import Callable, Protocol

from . import prompt
from .claude import ClaudeError
from .heat import HOT, WARM, asks, heat
from .laughs import Landed, Laughs, same_line
from .prompt import MODES, Help
from .transcript import THEM, YOU, Line, Transcript

log = logging.getLogger(__name__)


class Asker(Protocol):
    def ask(self, text: str, on_text: Callable[[str], None] | None = None) -> str: ...
    def warm(self) -> None: ...


class Coach:
    """`on_event(kind, value)` gets: thinking, help (a Help, growing as it's written), quiet, error (text),
    paused (bool), mode (name), laugh (how many so far). It runs on the coach's thread or the caller's."""

    GAP = 6.0            # seconds between automatic questions in a debate
    WARM_GAP = 30.0      # and at least this long when it's only a maybe
    TROLL_GAP = 20.0     # in troll mode anything they say will do, but not all the time
    MAX_GAP = 60.0       # it backs off to this when the answers keep being "no debate"
    ENGAGED = 45.0       # after a real one, any follow-up counts for this long
    CONTEXT = 90.0       # seconds of conversation shown to Claude
    SAID_WITHIN = 45.0   # seconds after a line is suggested in which saying it counts

    def __init__(self, claude: Asker, on_event: Callable[[str, object], None], mode: str = "facts",
                 per_hour: int = 60, clock: Callable[[], float] = time.monotonic, landed: Landed | None = None):
        self.claude, self.on_event, self.per_hour, self.clock = claude, on_event, per_hour, clock
        self.mode = mode
        self.paused = False
        self.transcript = Transcript()
        self.said: deque[str] = deque(maxlen=6)
        self.landed = landed or Landed()
        self.laughs: Laughs | None = None     # set once its model is there
        self.forget: list[Callable[[], None]] = [self.transcript.clear, self.said.clear]   # what pausing drops
        self._offered: deque[tuple[str, str, float]] = deque(maxlen=12)   # lines, their style, and when
        self._laughed: set[str] = set()
        self.gap = self.GAP
        self._last_auto = self._last_debate = float("-inf")
        self._autos: deque[float] = deque()
        self._want: str | None = None
        self._cond = threading.Condition()
        self._closed = False
        self._thread = threading.Thread(target=self._run, name="coach", daemon=True)

    def start(self) -> "Coach":
        self._thread.start()
        return self

    def close(self) -> None:
        with self._cond:
            self._closed = True
            self._cond.notify()
        self.transcript.clear()

    # what comes in ------------------------------------------------------------------
    def hear(self, who: str, text: str, voice: str = "", seconds: float = 0.0) -> None:
        if self.paused:
            return
        line = self.transcript.add(who, text, self.clock(), voice)
        if line and who == YOU and self.laughs:
            now = self.clock()
            its = next((o for o, _, at in reversed(self._offered)
                        if now - at <= self.SAID_WITHIN and same_line(text, o)), None)
            if its:
                self.laughs.after(its, seconds)
        if line and who == THEM and self.should_ask(line.text):   # they made a point; never while you talk
            self._request("auto")

    def should_ask(self, text: str = "") -> bool:
        now = self.clock()
        while self._autos and now - self._autos[0] > 3600:
            self._autos.popleft()
        waited = now - self._last_auto
        if waited < self.gap or len(self._autos) >= self.per_hour:
            return False
        if self.mode == "larp" and asks(text):
            return True    # being asked about something you don't know is the moment it's for
        if self.mode == "troll":
            # The more of the hour's questions are used, the longer the wait. Without it a loud lobby
            # uses them all up in 20 minutes and gets nothing for the next 40.
            if waited < 2 * 3600 * len(self._autos) / self.per_hour ** 2:
                return False
            if waited >= self.TROLL_GAP and len(text.split()) >= 5:
                return True    # no debate needed, just something to play with
        level = heat(self.transcript.recent(now=now), now)
        engaged = now - self._last_debate < self.ENGAGED
        return level >= HOT or (level >= WARM and (engaged or waited >= self.WARM_GAP))

    def help_now(self) -> None:
        """The help button: always answers, and doesn't count toward the hourly limit."""
        if not self.paused:
            self._request("asked")

    def toggle_pause(self) -> None:
        """Paused means deaf: nothing is kept, and what was heard is dropped."""
        self.paused = not self.paused
        for forget in self.forget:
            forget()
        self._offered.clear()
        self.on_event("paused", self.paused)

    def next_mode(self) -> None:
        names = list(MODES)
        self.set_mode(names[(names.index(self.mode) + 1) % len(names)])

    def set_mode(self, mode: str) -> None:
        self.mode = mode
        self.on_event("mode", mode)

    def laugh(self, line: str) -> None:
        """They laughed at a line of its that you said. Remember it, so the next ones can be like it."""
        if line in self._laughed:
            return
        self._laughed.add(line)
        self.landed.add(line, next((style for o, style, _ in reversed(self._offered) if o == line), self.mode))
        self.on_event("laugh", len(self._laughed))

    # what goes out ------------------------------------------------------------------
    def _context(self) -> list[Line]:
        """What Claude gets to see: the last bit of the conversation, and whatever else whoever spoke last said
        in the last few minutes. People contradict themselves."""
        now = self.clock()
        lines = self.transcript.recent(now=now)
        fresh = [line for line in lines if now - line.at <= self.CONTEXT]
        last = next((line.voice for line in reversed(fresh) if line.who == THEM), "")
        return [line for line in lines if now - line.at <= self.CONTEXT or (last and line.voice == last)]

    def _request(self, kind: str) -> None:
        with self._cond:
            if self._want != "asked":
                self._want = kind
            self._cond.notify()

    def _run(self) -> None:
        while True:
            with self._cond:
                self._cond.wait_for(lambda: self._want or self._closed)
                if self._closed:
                    return
                kind, self._want = self._want, None
            try:
                self._answer(kind == "asked")
            except ClaudeError as e:
                self.gap = self.MAX_GAP   # don't hammer it when signed out or out of usage
                self.on_event("error", str(e))
            except Exception:
                log.exception("coach")
                self.on_event("error", "Something broke, see the log")

    def _answer(self, asked: bool) -> None:
        lines = self._context()
        if not lines:
            self.on_event("error", "Haven't heard anything yet")
            return
        if not asked:
            self._last_auto = self.clock()
            self._autos.append(self._last_auto)
        self.on_event("thinking", asked)
        shown: list[Help] = []

        def growing(answer: str) -> None:
            help_ = prompt.read(answer, done=False)
            if help_ and not self.paused and (not shown or shown[-1] != help_):
                shown.append(help_)
                self.on_event("help", help_)

        mode = self.mode
        answer = self.claude.ask(prompt.build(lines, mode, list(self.said), asked, self.landed.best(mode)), growing)
        if self.paused:
            return
        help_ = prompt.read(answer)
        if help_ is None:
            if not asked:
                self.gap = min(self.MAX_GAP, self.gap * 2)
            self.on_event("quiet", None)
        else:
            self.gap, self._last_debate = self.GAP, self.clock()
            self.said.extend(reply.text for reply in help_.replies)
            self._offered.extend((reply.text, mode, self.clock()) for reply in help_.replies)
            if not shown or shown[-1] != help_:
                self.on_event("help", help_)
        self.claude.warm()
