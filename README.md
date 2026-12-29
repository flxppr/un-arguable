# Un-arguable

It listens to your voice chat while you play. When a debate starts, a small black island at the top of the screen opens with something to say back.

![The island: closed, with a live waveform, thinking, and open with rated claims and comebacks](docs/island.png)

## What it does

- **Hears both sides separately.** Your microphone is *you*; Discord and the game are *them*. It captures those programs only, so music and videos stay out.
- **[Knows who's talking](#whos-talking).** It tells the others apart by their voice, so it answers the right person and notices when somebody contradicts themselves.
- **Stays quiet until there's a debate.** Simple rules on this PC look for one, and Claude only gets asked when there might be.
- **Rates what was just said, like a chess review.** They claimed something false? That's a Mistake, or a Blunder if it's really bad. You get rated too.
- **Gives you up to three comebacks, best first**, each with its own rating, and a fact if there's a solid one.
- **Hunts for a Brilliant**, a line that turns their own words on them. When it finds one, the island sparkles.
- **Sounds like you.** It copies how you talk in the call and avoids the phrases that give a bot away.
- **Tells you when you're wrong.** If they're the one who's right, the island says "They have a point here" in amber and gives you a graceful way out.
- **Five styles:** facts, calm, roast, larp and troll.
- **[Larp mode](#larp-mode)** keeps you in a conversation about something you know nothing about.
- **[Troll mode](#troll-mode)** stops trying to win and messes with them instead.
- **[Has a laugh meter](#laugh-meter).** Say one of its lines and it listens for a laugh. What gets one shapes the next lines.
- **Never gets in the way.** It never takes focus from the game, and only the small closed pill can be clicked. Clicks go through it when it's open.

![A Brilliant comeback, with sparkles](docs/brilliant.png)

## The ratings

![Brilliant, Best, Great, Good, Book, Inaccuracy, Mistake, Blunder](docs/ratings.png)

| | For something said | For a comeback |
|---|---|---|
| **Brilliant** `!!` | True, and it ends the debate | Turns their own words on them and leaves nothing to answer. Rare. |
| **Best** ★ | | The one to say |
| **Great** `!` | True and strong | Lands well |
| **Good** ✓ | True or fair | Works |
| **Book** | An opinion, or can't be checked | |
| **Inaccuracy** `?!` | Exaggerated or half true | |
| **Mistake** `?` | False | |
| **Blunder** `??` | Badly false, or sinks their own argument | |

Claude is the judge, so the ratings can be wrong too.

## Larp mode

For when they're talking about an anime you've never seen, or a car, a player or a game you've never heard of. Click the pill, or press Ctrl+Alt+M, until you see the purple mask.

![Larp mode: what Death Note is, and lines to say](docs/larp.png)

First it tells you what they mean, then it gives you lines a fan would say. It also helps when they only ask you something, without a debate. Some answers it gave in testing:

| They said | It said |
|---|---|
| who's your favorite One Piece character | probably Zoro, dude gets lost walking in a straight line |
| tell me one thing the 2JZ does better | takes big power on stock internals, that's the whole 2JZ thing |
| what did you think of *(a show that doesn't exist)* | don't think I got that far, what happens? |

- **It doesn't make things up on purpose.** When it doesn't know a show or a name, it gets them to explain.
- **It won't bluff about health, money or safety.** There it says you don't know.
- **It doesn't look anything up,** so it may not know a show or patch from the last few months.
- **It doesn't avoid spoilers.**

## Troll mode

For when winning isn't the point. You bait them, and roast them when they bite. Click the pill, or press Ctrl+Alt+M, until you see the green hook.

![Troll mode: three ways to answer someone who blames lag](docs/troll.png)

It doesn't wait for a debate. A brag, an excuse or an accusation is enough. Outside of a real argument it leaves at least 20 seconds between tries, and more after a busy few minutes, so a loud lobby doesn't use up the [hourly limit](#settings). Some answers it gave in testing:

| They said | It said |
|---|---|
| this map is so bad, why do we always play this one | We signed a lease. Eleven more months. |
| bro your mic sounds like you're in a washing machine | Yeah I'm on spin cycle, don't talk to me till it beeps. |
| everybody has a door, you live in a house | Everybody has a door? Listen to this privileged guy. |

- **It keeps a bit going.** If you said something silly on purpose, it doubles down on it, and doesn't warn you that you're wrong.
- **It's told to stay friendly.** Nothing about race, religion, gender, sexuality, disability, looks, family or private life, and no threats.
- **It stops when it's not funny.** If someone sounds truly hurt, it's told to be kind instead.

## Who's talking

Everyone in the call used to be one big *them*. Now each voice gets a letter that only Claude sees, and that changes what it can do:

| What was said | What it does with it |
|---|---|
| **A:** I never blame lag, only bad players blame lag<br>**A, later:** that was so much lag, I shot him first | "Nah I believe you, only bad players blame lag." |
| **A:** I never blame lag, only bad players blame lag<br>**B, later:** that was so much lag, I shot him first | Nothing. Those are two people, so nobody contradicted themselves. |

It's a guess, and Claude is told so. I tested it with recorded voice actors, compressed like a call, half of them under gunfire. With up to six people nearly every letter was right. In a full lobby about 1 in 8 wasn't. Lines under two seconds often get no letter at all.

## Laugh meter

![They laughed: a laughing face and confetti](docs/laugh.png)

When you say one of its lines, it listens to the others for six seconds. If they laugh, the island celebrates and the line is remembered. From then on Claude sees a few of the lines that worked for you in that style, so the next ones go in the same direction.

You don't have to say the line word for word. A laugh that was already going on before you spoke doesn't count. In testing it caught about 19 in 20 laughs, and 1 in 80 times it heard one that wasn't there. Discord's noise suppression may swallow some laughs; I couldn't test that.

## Download

Get `un-arguable-windows.zip` from the [latest release](https://github.com/flxppr/un-arguable/releases/latest), unzip it anywhere, keep the folder together, and double-click `un-arguable.exe`. The first start adds it to your Start menu, so put the folder where you want it to stay. Install [Claude Code](https://code.claude.com/docs/en/setup) and sign in first.

The .exe isn't signed, so Windows may warn that it doesn't know the publisher. If you'd rather not trust it, run it from the source below; it's the same program.

To remove it, delete that folder, the Start menu shortcut and `%USERPROFILE%\.un-arguable`, which holds the speech model, your settings and the lines that got a laugh.

## What you need

- Windows 10 (2004) or 11
- [Claude Code](https://code.claude.com/docs/en/setup), signed in with your own Claude plan. There's no API key. Un-arguable runs your copy of `claude`, never sees your sign-in, and its questions count toward your plan's usage limits. Sign-ins end after a while. When yours does, the island tells you: run `claude auth login` in a terminal, and Un-arguable carries on without a restart.
- About 750 MB of disk space for the models it listens with, which download once (700 MB)

## Run it from the source

This needs Python 3.12 or newer.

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

## Keys

| Key | Does |
|---|---|
| Ctrl+Alt+H | Help now, or give me a different line |
| Ctrl+Alt+P | Pause: hears nothing and forgets what it heard |
| Ctrl+Alt+M | Next style |
| Click the pill | Next style too, with confetti in its color |

The icon on the left is the style: a magnifying glass for facts, a moon for calm, a flame for roast, a mask for larp, a fishing hook for troll. The waveform on the right follows the real voices: white is them, the style's color is you. Pause, styles and Quit are also in the tray icon.

## Build the .exe

```powershell
.venv\Scripts\pip install -e .[build]
.venv\Scripts\python tools\build_exe.py
```

That makes `dist\un-arguable\un-arguable.exe`, which starts with a double-click and needs no Python, and a zip of it to copy to another PC. Keep the whole folder together. On its first start the island shows how far the speech model's download is.

If something goes wrong, look in `%USERPROFILE%\.un-arguable\un-arguable.log`. It has errors only, never what anyone said.

## Settings

`%USERPROFILE%\.un-arguable\settings.json`, with only what you want to change:

```json
{
  "apps": ["Discord.exe", "gmod.exe", "cs2.exe"],
  "mic": "Yeti",
  "model": "haiku",
  "per_hour": 30,
  "seconds": 20,
  "voices": true,
  "laughs": true,
  "key_help": "ctrl+alt+h"
}
```

- `apps` is who counts as *them*. Programs that aren't running join in when they start. `--app NAME.exe` adds one for a single run.
- `model` is `sonnet` by default; `haiku` uses less of your plan.
- `per_hour` limits automatic questions. The help key always works.
- `voices` and `laughs` turn telling people apart and the laugh meter on or off.
- `key_pause` and `key_mode` change the other two keys.

## Privacy

- Speech becomes text on your PC. Audio is never saved or sent.
- The last three minutes of text are kept in memory and never written to disk. When it asks for help, up to 90 seconds of that text goes to Claude, plus what the person who spoke last said earlier in those three minutes.
- A voice gets a letter, not a name. What it sounds like is kept in memory as 256 numbers, and that's gone when you pause or quit.
- The only lines it saves are its own: the ones that got a laugh, in `landed.json` next to your settings.
- It writes down what other people say and tells their voices apart. Some places require you to tell them, so tell them.

## Limits

- It shows over windowed and borderless games. Exclusive fullscreen will probably hide it.
- It doesn't touch the game: no injection, no reading its memory. No promises about what each anti-cheat thinks of an overlay.
- When people talk over each other it can't tell who's who, and in a full lobby some letters are wrong.
- Game sound is mixed with in-game voices, so Discord is transcribed better than in-game chat.
- It's made for English. It answers in English whatever it hears, and only opens by itself for English arguments.
- Claude can be wrong. Don't bet money on a FACT. If it makes a bad call, [tell me about it](https://github.com/flxppr/un-arguable/issues/new?template=bad-call.yml).

## Working on it

```powershell
.venv\Scripts\pip install -e .[dev]
.venv\Scripts\python -m pytest
```

The tests need no Claude, microphone or speech model, and run on GitHub for every push. `un-arguable.exe selftest report.json` checks a built copy.

## Credits and license

[GPL-3.0](LICENSE). The audio capture, resampling and hotkey code comes from [vrchat-agent](https://github.com/flxppr/vrchat-agent), and parts of that from [gmod-agent](https://github.com/360900/gmod-agent). Speech to text is NVIDIA's Parakeet TDT 0.6B v3 and Silero VAD, voices are told apart by [WeSpeaker](https://github.com/wenet-e2e/wespeaker)'s ResNet34, and laughter is heard by [CED-tiny](https://github.com/RicherMans/CED), all through [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx). What makes a line sound like a bot is adapted from [Humanizer](https://github.com/blader/humanizer) by Siqi Chen (MIT).

Un-arguable isn't made or endorsed by Anthropic.
