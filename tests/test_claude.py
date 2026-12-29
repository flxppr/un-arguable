import sys
from pathlib import Path

import pytest

from unarguable.claude import Claude, ClaudeError, clean_env, reason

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


SIGN_IN = "Claude signed you out. Run: claude auth login"


def test_a_new_sign_in_works_without_a_restart(claude, tmp_path):
    login = tmp_path / "login"
    c = claude(f"needs {login}")
    with pytest.raises(ClaudeError) as e:
        c.ask("hi")
    assert str(e.value) == SIGN_IN
    login.touch()                        # signed in again, in some other window
    assert c.ask("hi") == "SAY: hi 1"


@pytest.mark.parametrize("error,shown", [   # Claude Code's own words, from code.claude.com/docs/en/errors
    ("Not logged in \u00b7 Please run /login", SIGN_IN),
    ("Login expired \u00b7 Please run /login", SIGN_IN),
    ("Please run /login \u00b7 API Error: 401 OAuth access token has expired", SIGN_IN),
    ("Failed to authenticate: OAuth token revoked. Please log in again or contact your administrator.", SIGN_IN),
    ("Failed to authenticate: OAuth session expired and could not be refreshed", SIGN_IN),
    ("You've hit your weekly limit \u00b7 resets Mon 12:00am", None),
    ("Could not refresh your login because another Claude Code process is refreshing it", None),
    ("Your organization has disabled Claude subscription access for Claude Code \u00b7 Use an Anthropic API key instead", None),
    ("", "Claude couldn't answer"),
])
def test_only_says_you_are_signed_out_when_you_are(error, shown):
    assert reason(error) == (error if shown is None else shown)


def test_no_api_key_reaches_it(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "x")
    assert not [k for k in clean_env() if k.startswith(("ANTHROPIC", "CLAUDE"))]


def test_it_gets_no_tools(claude):
    command = claude()._command()
    assert command[command.index("--tools") + 1] == ""
    assert {"--strict-mcp-config", "--no-session-persistence"} <= set(command)
