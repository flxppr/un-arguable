# Un-arguable

It listens to your voice chat while you play. When a debate starts, a small black island at the top of the screen opens with something to say back.

![The island: idle, thinking, paused, a comeback, and a warning that they have a point](docs/island.png)

## What it does

- **Hears both sides separately.** Your microphone is *you*; Discord and the game are *them*. It captures those programs only, so music and videos stay out.
- **Stays quiet until there's a debate.** Simple rules on this PC look for one, and Claude only gets asked when there might be.
- **Gives you one line to say**, plus the hole in their argument and a fact if there's a solid one.
- **Tells you when you're wrong.** If they're the one who's right, the island says "They have a point here" in amber and gives you a graceful way out.
- **Three styles:** facts, calm and roast.
- **Never gets in the way.** Clicks go through it and it never takes focus from the game.

## What you need

- Windows 10 (2004) or 11, and Python 3.12 or newer
- [Claude Code](https://code.claude.com/docs/en/setup), signed in with your own Claude plan. There's no API key. Un-arguable runs your copy of `claude`, never sees your sign-in, and its questions count toward your plan's usage limits.
- About 700 MB of disk space for the speech model, which downloads once (490 MB)

## Run it

```powershell
py -3.12 -m venv .venv
.venv\Scripts\pip install -e .
.venv\Scripts\un-arguable check
.venv\Scripts\un-arguable
```

`check` lists anything that's missing. Two more ways to try it:

```powershell
.venv\Scripts\un-arguable demo
.venv\Scripts\un-arguable --mode roast try "them: you're trash at this game" "you: I carried you"
```

`demo` plays a scripted argument with canned answers, without Claude or a microphone. `try` asks the real Claude about lines you type.

| Key | Does |
|---|---|
| Ctrl+Alt+H | Help now, or give me a different line |
| Ctrl+Alt+P | Pause: hears nothing and forgets what it heard |
| Ctrl+Alt+M | Next style |

The two dots are you (left) and them (right): hollow is not connected, dim is listening, bright is talking. Pause, styles and Quit are also in the tray icon.

## Settings

`%USERPROFILE%\.un-arguable\settings.json`, with only what you want to change:

```json
{
  "apps": ["Discord.exe", "gmod.exe", "cs2.exe"],
  "mic": "Yeti",
  "model": "haiku",
  "per_hour": 30,
  "seconds": 20,
  "key_help": "ctrl+alt+h"
}
```

- `apps` is who counts as *them*. Programs that aren't running join in when they start. `--app NAME.exe` adds one for a single run.
- `model` is `sonnet` by default; `haiku` uses less of your plan.
- `per_hour` limits automatic questions. The help key always works.
- `key_pause` and `key_mode` change the other two keys.

## Privacy

- Speech becomes text on your PC. Audio is never saved or sent.
- The last three minutes of text are kept in memory and never written to disk. When it asks for help, up to 90 seconds of that text goes to Claude.
- It writes down what other people say. Some places require you to tell them, so tell them.

## Limits

- It shows over windowed and borderless games. Exclusive fullscreen will probably hide it.
- It doesn't touch the game: no injection, no reading its memory. No promises about what each anti-cheat thinks of an overlay.
- Everyone who isn't you is one *them*, even with five people in the call.
- Game sound is mixed with in-game voices, so Discord is transcribed better than in-game chat.
- Claude can be wrong. Don't bet money on a FACT.

## Working on it

```powershell
.venv\Scripts\pip install -e .[dev]
.venv\Scripts\python -m pytest
```

The tests need no Claude, microphone or speech model.

## Credits and license

[GPL-3.0](LICENSE). The audio capture, resampling and hotkey code comes from [vrchat-agent](https://github.com/flxppr/vrchat-agent), and parts of that from [gmod-agent](https://github.com/360900/gmod-agent). Speech to text is NVIDIA's Parakeet TDT 0.6B v3 and Silero VAD, through [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx).

Un-arguable isn't made or endorsed by Anthropic.
