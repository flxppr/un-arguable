import sys
from pathlib import Path

import pytest

from unarguable.claude import Claude, ClaudeError, clean_env

FAKE = str(Path(__file__).with_name("fake_claude.py"))


@pytest.fixture
def claude():
    made = []

    def make(how="answers", **kw):
        made.append(Claude("system", program=[sys.executable, FAKE, how], **kw))
        return made[-1]

    yield make
    for c in made:
        c.close()


def test_streams_and_stays_running(claude):
    c, seen = claude(), []
    assert c.ask("hi", seen.append) == "SAY: hi 1"
    assert seen == ["SAY:", "SAY: hi 1"]
    assert c.ask("again") == "SAY: again 2"


def test_starts_fresh_after_a_few_turns(claude):
    c = claude(turns=2)
    assert [c.ask("x")[-1] for _ in range(3)] == ["1", "2", "1"]


@pytest.mark.parametrize("how,message", [("dies", "closed"), ("error", "usage limit"), ("slow", "too long")])
def test_failures_have_a_readable_reason(claude, how, message):
    with pytest.raises(ClaudeError, match=message):
        claude(how).ask("hi", timeout=1 if how == "slow" else 15)


def test_no_api_key_reaches_it(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "x")
    assert not [k for k in clean_env() if k.startswith(("ANTHROPIC", "CLAUDE"))]


def test_it_gets_no_tools(claude):
    command = claude()._command()
    assert command[command.index("--tools") + 1] == ""
    assert {"--strict-mcp-config", "--no-session-persistence"} <= set(command)
