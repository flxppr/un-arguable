"""Chess-style ratings, for what was said and for what to say next.

The !! and ?? marks are ordinary chess notation. The badges are drawn in art.py.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Rating:
    name: str
    mark: str     # "star", "check" and "book" are drawn, the rest is text
    color: str


# best first: this is also the order comebacks are shown in
RATINGS = {r.name: r for r in (
    Rating("Brilliant", "!!", "#1FB8AC"),
    Rating("Best", "star", "#86B94B"),
    Rating("Great", "!", "#5B93D6"),
    Rating("Good", "check", "#8FA97A"),
    Rating("Book", "book", "#B58A62"),
    Rating("Inaccuracy", "?!", "#F2BE3E"),
    Rating("Mistake", "?", "#EE8F43"),
    Rating("Blunder", "??", "#E5484D"),
)}
ORDER = list(RATINGS)


def find(word: str) -> Rating | None:
    return RATINGS.get(word.strip("*[]() ").capitalize())
