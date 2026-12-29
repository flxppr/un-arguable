import json
import logging

import pytest

from unarguable.hotkeys import parse
from unarguable.settings import Settings


def test_only_changes_are_saved(tmp_path):
    path = tmp_path / "a" / "settings.json"
    Settings(mode="roast").save(path)
    assert json.loads(path.read_text()) == {"mode": "roast"}
    assert Settings.load(path) == Settings(mode="roast")


def test_the_extras_can_be_turned_off(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"voices": false, "laughs": "no"}')
    s = Settings.load(path)
    assert s.voices is False and s.laughs is True


def test_bad_values_fall_back(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"mode": "evil", "per_hour": "lots", "nope": 1, "seconds": 20}')
    assert Settings.load(path) == Settings(seconds=20.0)
    path.write_text("{broken")
    assert Settings.load(path) == Settings()
    assert Settings.load(tmp_path / "none.json") == Settings()


def test_the_log_has_problems_but_never_what_people_say(tmp_path):
    from unarguable.cli import write_log

    root, before = logging.getLogger(), list(logging.getLogger().handlers)
    path = tmp_path / "x" / "log.txt"
    write_log(path)
    speech = logging.getLogger("unarguable.app")
    speech.setLevel(logging.DEBUG)   # as with --show-text
    try:
        speech.debug("%s: %s", "them", "something private")
        speech.warning("the microphone went away")
    finally:
        speech.setLevel(logging.NOTSET)
        for handler in set(root.handlers) - set(before):
            root.removeHandler(handler)
            handler.close()
    assert "microphone went away" in path.read_text() and "private" not in path.read_text()


def test_hotkey_names():
    assert parse("ctrl+alt+h") == (0x4003, 0x48)
    assert parse("F9") == (0x4000, 0x78)
    for bad in ("ctrl+alt+banana", "hyper+h"):
        with pytest.raises(ValueError):
            parse(bad)


def test_default_hotkeys_are_valid():
    s = Settings()
    assert len({parse(k) for k in (s.key_help, s.key_pause, s.key_mode)}) == 3
