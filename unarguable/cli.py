"""un-arguable, un-arguable check, un-arguable demo, un-arguable try."""

from __future__ import annotations

import argparse
import logging
import subprocess
import sys
import time

from . import models
from .claude import Claude, ClaudeError, NO_WINDOW, clean_env, find
from .procs import root_pid
from .prompt import MODES, SYSTEM, build, read
from .settings import PATH, Settings
from .transcript import THEM, YOU, Line

DEMO = [   # (who, what they say, seconds until the next line)
    (THEM, "bro you can literally see the great wall of china from space", 2.5),
    (YOU, "no you can't", 1.5),
    (THEM, "yes you can, everyone knows that, it's in every textbook", 9),
    (YOU, "whatever, the sun goes around the earth in 365 days, that's science", 2.5),
    (THEM, "what? no, you're wrong, the earth goes around the sun", 9),
]
CANNED = [
    "POINT: YOU\nSAY: Nah, that's a myth. It's way too narrow to see with just your eyes.\n"
    "HOLE: Being in textbooks isn't proof.\nFACT: China's first astronaut said he couldn't see it from orbit.\n",
    "POINT: THEM\nSAY: Yeah okay, I said that backwards. The 365 days part was right though.\n"
    "HOLE: You flipped it: the Earth orbits the Sun.\n",
]


class Canned:
    """Stands in for Claude in the demo, at about its real speed."""

    def __init__(self):
        self.left = list(CANNED)

    def ask(self, text, on_text=None, timeout=15):
        answer = self.left.pop(0) if self.left else "SKIP"
        time.sleep(1.5)
        for i in range(0, len(answer), 12):
            if on_text:
                on_text(answer[:i + 12])
            time.sleep(0.03)
        return answer

    def warm(self):
        pass


def demo(coach) -> None:
    time.sleep(1)
    for who, text, pause in DEMO:
        print(f"{who:>5}: {text}", flush=True)
        coach.hear(who, text)
        time.sleep(pause)
    print("That's the demo. Quit from the tray icon or with Ctrl+C.", flush=True)


def check(settings: Settings) -> int:
    """Is everything it needs here? Sends nothing to Claude."""
    good = True

    def say(ok: bool | None, text: str) -> None:
        nonlocal good
        good &= ok is not False
        print({True: "[ok]     ", False: "[missing]", None: "[later]  "}[ok], text)

    program = find()
    say(program is not None, f"Claude Code: {program or 'not found, see the README'}")
    if program:
        status = subprocess.run([str(program), "auth", "status"], capture_output=True, text=True, encoding="utf-8",
                                errors="replace", env=clean_env(), timeout=30, creationflags=NO_WINDOW).stdout
        signed_in = '"loggedIn": true' in status
        say(signed_in, "Claude sign-in" if signed_in else "Claude sign-in: run `claude` once and sign in")
    say(True if models.present() else None,
        "speech model" + ("" if models.present() else ": downloads on first start (490 MB)"))
    try:
        from . import procloop  # noqa: F401
        import soundcard as sc

        mic = sc.get_microphone(settings.mic) if settings.mic else sc.default_microphone()
        say(True, f"microphone: {mic.name}")
    except Exception as e:
        say(False, f"microphone: {e}")
    for exe in settings.apps:
        up = root_pid(exe) is not None
        say(up or None, f"{exe}{'' if up else ' (joins in when you start it)'}")
    print(f"settings: {PATH}")
    return 0 if good else 1


def try_it(settings: Settings, talk: list[str]) -> int:
    """Ask the real Claude about lines typed as `them: ...` and `you: ...`."""
    lines = []
    for item in talk:
        who, sep, text = item.partition(":")
        if not sep or who.strip().lower() not in (YOU, THEM):
            print(f"start each line with you: or them: (got {item!r})")
            return 2
        lines.append(Line(who.strip().lower(), text.strip()))
    claude = Claude(SYSTEM, settings.model)
    try:
        claude.warm()
        start = time.monotonic()
        answer = claude.ask(build(lines, settings.mode))
    except ClaudeError as e:
        print(e)
        return 1
    finally:
        claude.close()
    print(answer if read(answer) else "No debate there.")
    print(f"({time.monotonic() - start:.1f} s)")
    return 0


def main(argv: list[str] | None = None) -> int:
    settings = Settings.load()
    p = argparse.ArgumentParser(prog="un-arguable", description="Hands you the comeback while you argue online.")
    p.add_argument("--mode", choices=MODES, help="facts, calm or roast")
    p.add_argument("--app", action="append", metavar="NAME.exe", help="also listen to this program (repeatable)")
    p.add_argument("--show-text", action="store_true", help="print what it hears in this terminal")
    sub = p.add_subparsers(dest="command")
    sub.add_parser("check", help="see if everything it needs is there")
    sub.add_parser("demo", help="a scripted argument with canned answers; uses no Claude and no microphone")
    t = sub.add_parser("try", help='ask Claude about typed lines: try "them: ..." "you: ..."')
    t.add_argument("lines", nargs="+")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    if args.show_text:
        logging.getLogger("unarguable").setLevel(logging.DEBUG)
    settings.mode = args.mode or settings.mode
    settings.apps += [a for a in args.app or [] if a not in settings.apps]
    if args.command == "check":
        return check(settings)
    if args.command == "try":
        return try_it(settings, args.lines)
    from .app import run   # Qt only when there's a window

    if args.command == "demo":
        return run(settings, claude=Canned(), listen=False, script=demo)
    return run(settings)


if __name__ == "__main__":
    sys.exit(main())
