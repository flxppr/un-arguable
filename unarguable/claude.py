"""Claude, through the Claude Code program on this PC and the plan it's signed in with.

No API key: this runs the normal `claude` program in print mode, which uses
your own Claude sign-in and counts toward your plan's usage limits. One is
kept running so an answer doesn't wait for it to start. It gets no tools, no
settings, no MCP servers and saves no session, so all it can do is write text.
"""

from __future__ import annotations

import json
import logging
import os
import queue
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Callable

log = logging.getLogger(__name__)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class ClaudeError(RuntimeError):
    """Something the user has to know about; the message is shown as it is."""


SIGNED_OUT = re.compile(r"failed to authenticate|not logged in|please run /login|(sign|log) in again", re.I)


def reason(error: str) -> str:
    """Claude Code's error the way the island shows it. A sign-in ends after a while, and then what counts is
    how to get back in."""
    if SIGNED_OUT.search(error):
        return "Claude signed you out. Run: claude auth login"
    return error[:200] or "Claude couldn't answer"


def find() -> Path | None:
    """The claude program: on PATH, where its installer puts it, or the Claude app's own copy."""
    if hit := shutil.which("claude"):
        return Path(hit)
    if (local := Path.home() / ".local/bin/claude.exe").exists():
        return local
    found: list[Path] = []
    for var, pattern in (("LOCALAPPDATA", "Claude-Data/*/claude-code/*/*/claude.exe"),
                         ("APPDATA", "Claude/claude-code/*/claude.exe")):
        if base := os.environ.get(var):
            found += Path(base).glob(pattern)
    return max(found, key=lambda p: p.stat().st_mtime, default=None)


def clean_env() -> dict[str, str]:
    """Without variables that would switch it to an API key or tie it to another session."""
    return {k: v for k, v in os.environ.items() if not k.upper().startswith(("ANTHROPIC_", "CLAUDE"))}


class Claude:
    def __init__(self, system: str, model: str = "sonnet", program: Path | list[str] | None = None,
                 turns: int = 5):
        self.system, self.model, self.turns = system, model, turns
        self._program = program
        self._proc: subprocess.Popen | None = None
        self._events: queue.Queue = queue.Queue()
        self._used = 0
        self._lock = threading.Lock()

    def _command(self) -> list[str]:
        program = self._program or find()
        if program is None:
            raise ClaudeError("Claude Code isn't installed")
        head = program if isinstance(program, list) else [str(program)]
        return [*head, "-p", "--model", self.model, "--system-prompt", self.system,
                "--tools", "", "--strict-mcp-config", "--setting-sources", "", "--disable-slash-commands",
                "--no-session-persistence", "--input-format", "stream-json", "--output-format", "stream-json",
                "--include-partial-messages", "--verbose"]

    def warm(self) -> None:
        """Start it if it isn't running, so the next answer comes sooner."""
        with self._lock:
            self._start()

    def _start(self) -> None:
        if self._proc is not None and self._proc.poll() is None and self._used < self.turns:
            return
        self._kill()
        self._events, self._used = queue.Queue(), 0
        self._proc = subprocess.Popen(
            self._command(), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, encoding="utf-8", errors="replace", bufsize=1, env=clean_env(),
            cwd=Path.home(), creationflags=NO_WINDOW)
        threading.Thread(target=self._read, args=(self._proc, self._events), name="claude", daemon=True).start()

    @staticmethod
    def _read(proc: subprocess.Popen, events: queue.Queue) -> None:
        for line in proc.stdout:
            try:
                events.put(json.loads(line))
            except ValueError:
                pass
        events.put(None)

    def ask(self, text: str, on_text: Callable[[str], None] | None = None, timeout: float = 15) -> str:
        """Send one message. `on_text` gets the whole answer so far, each time it grows."""
        with self._lock:
            self._start()
            events, answer, end = self._events, "", time.monotonic() + timeout
            message = {"type": "user", "message": {"role": "user", "content": text}}
            try:
                self._proc.stdin.write(json.dumps(message) + "\n")
                self._proc.stdin.flush()
                while True:
                    event = events.get(timeout=max(0.01, end - time.monotonic()))
                    if event is None:
                        raise ClaudeError("Claude Code closed before answering")
                    if event.get("type") == "stream_event":
                        delta = event["event"].get("delta", {})
                        if delta.get("type") == "text_delta":
                            answer += delta["text"]
                            if on_text:
                                on_text(answer)
                    elif event.get("type") == "result":
                        self._used += 1
                        if event.get("is_error"):
                            self._kill()   # start over next time, so a new sign-in counts right away
                            raise ClaudeError(reason(str(event.get("result") or "")))
                        return event.get("result") or answer
            except queue.Empty:
                self._kill()   # a late answer must not land in the next question
                raise ClaudeError("Claude took too long") from None
            except OSError as e:
                self._kill()
                raise ClaudeError("Claude Code closed before answering") from e

    def _kill(self) -> None:
        if self._proc is not None:
            self._proc.kill()
            self._proc.wait(5)
            self._proc = None

    def close(self) -> None:
        with self._lock:
            self._kill()
