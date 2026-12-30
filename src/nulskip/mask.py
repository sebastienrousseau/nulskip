# SPDX-License-Identifier: MIT OR Apache-2.0
"""Blank out strings and comments, so that only code is searched for code."""

import re
from typing import NamedTuple

LINE = r"//[^\n]*"
BLOCK = r"/\*.*?(?:\*/|\Z)"
DOUBLE = r'"(?:\\.|[^"\\\n])*"'
SINGLE = r"'(?:\\.|[^'\\\n])*'"
# A slash begins a regular expression only where a value can begin.
REGEX = r"(?:(?<=[(,=:\[!&|?{};+*%~^<>])|(?<=\breturn))\s*/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/"
SCRIPT = f"{LINE}|{BLOCK}|{DOUBLE}|{SINGLE}|`(?:\\\\.|[^`\\\\])*`|{REGEX}"

SPOKEN = {
    "go": f"{LINE}|{BLOCK}|{DOUBLE}|{SINGLE}|`[^`]*`",
    "javascript": SCRIPT,
    "qml": SCRIPT,
    # A quote also begins a lifetime, which has no second one.
    "rust": rf"""{LINE}|/\*|\bb?r(?P<fence>\#*)".*?"(?P=fence)|"(?:\\.|[^"\\])*"|'(?:\\[^\n]+?|[^'\\\n])'""",
}
PATTERNS = {language: re.compile(pattern, re.DOTALL) for language, pattern in SPOKEN.items()}


class Masked(NamedTuple):
    """The code with blanks for strings and comments, at the same places, and the comments."""

    code: str
    comments: list[tuple[int, str]]


def blank(text: str) -> str:
    """Spaces in place of everything but the ends of lines."""
    return re.sub(r"[^\n]", " ", text)


def end_of_nested(text: str, start: int) -> int:
    """Where a comment of Rust ends, which can hold other comments."""
    depth = 0
    for mark in re.compile(r"/\*|\*/").finditer(text, start):
        depth += 1 if mark[0] == "/*" else -1
        if depth == 0:
            return mark.end()
    return len(text)


def mask(text: str, language: str) -> Masked:
    """Take strings and comments out of the code. A string keeps its quotes."""
    pattern, parts, comments, place = PATTERNS[language], [], [], 0
    while found := pattern.search(text, place):
        start, end = found.span()
        if found[0] == "/*":
            end = end_of_nested(text, start)
        piece = text[start:end]
        parts.append(text[place:start])
        if piece.startswith(("//", "/*")):
            comments.append((start, piece))
            parts.append(blank(piece))
        else:
            parts.append(piece[0] + blank(piece[1:-1]) + piece[-1])
        place = end
    return Masked("".join(parts) + text[place:], comments)


def ends_of_groups(code: str) -> dict[int, int]:
    """Where each bracket closes, by the place where it opens. The code has to be masked."""
    ends, waiting = {}, []
    for mark in re.finditer(r"[(\[{)\]}]", code):
        if mark[0] in "([{":
            waiting.append(mark.start())
        elif waiting:
            ends[waiting.pop()] = mark.end()
    return ends
