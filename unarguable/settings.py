"""Settings, in ~/.un-arguable/settings.json. Only what differs from the defaults has to be there."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from .models import HOME
from .prompt import MODES

log = logging.getLogger(__name__)
PATH = HOME / "settings.json"


@dataclass
class Settings:
    apps: list[str] = field(default_factory=lambda: ["Discord.exe", "gmod.exe", "VRChat.exe"])
    mic: str = ""             # part of a microphone's name; empty is the Windows default
    model: str = "sonnet"     # haiku uses less of your plan
    mode: str = "facts"
    per_hour: int = 60        # automatic questions an hour; the help key always works
    seconds: float = 14       # how long a suggestion stays up
    voices: bool = True       # tell the others apart by their voice
    laughs: bool = True       # hear whether they laugh at your line, and learn from it
    key_help: str = "ctrl+alt+h"
    key_pause: str = "ctrl+alt+p"
    key_mode: str = "ctrl+alt+m"

    @classmethod
    def load(cls, path: Path = PATH) -> "Settings":
        try:
            data = json.loads(path.read_text("utf-8"))
        except FileNotFoundError:
            return cls()
        except (OSError, ValueError) as e:
            log.warning("ignoring %s: %s", path, e)
            return cls()
        known = {f.name: f for f in fields(cls)}
        default, good = asdict(cls()), {}
        for name, value in data.items() if isinstance(data, dict) else ():
            kind = type(default[name]) if name in known else None
            if kind is float and type(value) is int:
                value = float(value)
            if kind is None or type(value) is not kind or (name == "mode" and value not in MODES):
                log.warning("ignoring %r in %s", name, path)
            else:
                good[name] = value
        return cls(**good)

    def save(self, path: Path = PATH) -> None:
        default = asdict(Settings())
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({k: v for k, v in asdict(self).items() if v != default[k]}, indent=2), "utf-8")
