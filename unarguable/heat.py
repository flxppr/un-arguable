"""Does this sound like an argument? Plain word rules, so Claude isn't asked about every callout.

It only has to be roughly right. Plenty of debates are too calm for word rules, so
a weak hint is still worth asking about now and then: a false alarm costs one
short question that comes back SKIP.
"""

from __future__ import annotations

import re

from .transcript import Line, words

STRONG = re.compile(r"""\b(
    (you'?re|you\ are|that'?s|that\ is|thats|he'?s|she'?s)\ (so\ |just\ |literally\ |actually\ |completely\ |dead\ )*
        (wrong|not\ true|not\ right|false|a\ lie|a\ myth|lying|cap|capping|bullshit|bs|nonsense|stupid|dumb)
  | not\ true | prove\ it | (what'?s|where'?s)\ your\ (source|proof|evidence) | no\ proof | look\ it\ up | google\ it
  | (that|it)\ (doesn'?t|does\ not)\ (make\ (any\ )?sense|work\ like\ that|mean)
  | you\ (don'?t|do\ not)\ (even\ )?(know|understand|get\ it) | i\ (don'?t\ agree|disagree)
  | (that|which)\ (has|had)\ nothing\ to\ do | stop\ (lying|capping) | your\ fault | you\ always | you\ never
  | how\ do\ you\ know | by\ definition | (yes|no)\ (it|they|you|he|she|we|i)\ (is|are|do|does|did|can|can'?t|don'?t|doesn'?t|isn'?t|aren'?t|didn'?t)
  | bull\ ?shit | nonsense | ridiculous | shut\ up | delusional | clueless
)\b""", re.X | re.I)
MILD = re.compile(r"""\b(
    no | nah | nope | wrong | actually | but | because | literally | obviously | everyone\ knows | scientifically
  | statistically | the\ fact | facts? | evidence | proof | source | (better|worse|faster|harder|stronger|smarter)\ than | (the\ )?(best|worst)\ | (don'?t|doesn'?t)\ matter
  | waste\ of | clears | washed | depends | overrated | underrated
  | should(n'?t)?\ be | how\ is | how\ does | why\ would | your\ point | my\ point | argument | bro\ what | whatever
  | don'?t\ think | can'?t\ | isn'?t | aren'?t | doesn'?t | never | always | myth | cap
)\b""", re.X | re.I)

NEGATION = re.compile(r"\b(no|nah|nope|not|never|less|\w+n'?t)\b", re.I)
COMMON = set("""a an the i you he she it we they me him her them my your his its our their this that these those there
is are was were be been am do does did have has had can will would could should and or but so if of to in on at for from
with by about up out just like get got go going one what who how why when where yeah yes no nah not all some any really
literally bro dude man guy here now then too very i'm it's that's he's she's you're they're don't doesn't isn't can't
didn't aren't wasn't there's""".split())

HOT = 1.6     # clearly an argument
WARM = 0.5    # maybe one: calm debates often have no telltale words, so Claude gets to judge
WINDOW = 40.0   # seconds that count, fading out


def line_heat(text: str) -> float:
    n = len(text.split())
    mild = min(3, len(MILD.findall(text)))
    score = 2.0 * min(2, len(STRONG.findall(text))) + 0.6 * mild
    if n >= 9 and mild:   # people explain themselves in an argument; callouts are short
        score += 0.6
    return score


QUESTION = re.compile(r"""\?\s*$ | ^\W*(so\ |wait\ |bro\ |okay\ |ok\ |and\ |then\ )*(
    who | what | which | where | when | why | how | have\ you | did\ you | do\ you | you\ (ever|seen|watch|like|know)
  | are\ you | is\ (it|he|she|that) | favou?rite | name\ (one|a|your)
)\b""", re.X | re.I)


def asks(text: str) -> bool:
    """A question, with or without its question mark."""
    return bool(QUESTION.search(text)) and len(text.split()) >= 3


def pushback(line: Line, before: list[Line]) -> bool:
    """Saying no to the other side in their own words: "it's a sandwich" / "it's not a sandwich"."""
    if not NEGATION.search(line.text):
        return False
    theirs = {w for o in before if o.who != line.who for w in words(o.text)} - COMMON
    return bool(theirs & set(words(line.text)))


def heat(lines: list[Line], now: float) -> float:
    """How heated the last moments are. One person ranting at nobody counts half."""
    recent = [line for line in lines if now - line.at <= WINDOW]
    total = 0.0
    for i, line in enumerate(recent):
        score = line_heat(line.text) + (1.5 if pushback(line, recent[max(0, i - 3):i]) else 0)
        total += score * (1 - (now - line.at) / WINDOW)
    return total if len({line.who for line in recent}) > 1 else total / 2
