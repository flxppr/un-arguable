import json

import pytest

from unarguable.hotkeys import parse
from unarguable.settings import Settings


def test_only_changes_are_saved(tmp_path):
    path = tmp_path / "a" / "settings.json"
    Settings(mode="roast").save(path)
    assert json.loads(path.read_text()) == {"mode": "roast"}
    assert Settings.load(path) == Settings(mode="roast")


def test_bad_values_fall_back(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text('{"mode": "evil", "per_hour": "lots", "nope": 1, "seconds": 20}')
    assert Settings.load(path) == Settings(seconds=20.0)
    path.write_text("{broken")
    assert Settings.load(path) == Settings()
    assert Settings.load(tmp_path / "none.json") == Settings()


def test_hotkey_names():
    assert parse("ctrl+alt+h") == (0x4003, 0x48)
    assert parse("F9") == (0x4000, 0x78)
    for bad in ("ctrl+alt+banana", "hyper+h"):
        with pytest.raises(ValueError):
            parse(bad)


def test_default_hotkeys_are_valid():
    s = Settings()
    assert len({parse(k) for k in (s.key_help, s.key_pause, s.key_mode)}) == 3
