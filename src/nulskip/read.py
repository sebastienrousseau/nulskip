# SPDX-License-Identifier: MIT OR Apache-2.0
"""Choose how a file is read by its name."""

import tokenize

from nulskip import braces, python, silencers
from nulskip.facts import Facts, Silencer
from nulskip.mask import mask

ENDINGS = {
    "bash": "shell",
    "bats": "shell",
    "cjs": "javascript",
    "go": "go",
    "js": "javascript",
    "jsx": "javascript",
    "mjs": "javascript",
    "py": "python",
    "qml": "qml",
    "rs": "rust",
    "sh": "shell",
    "ts": "javascript",
    "tsx": "javascript",
    "zsh": "shell",
}


def language_of(path: str) -> str:
    """The language of a file, or nothing when it is of no interest."""
    ending = path.rpartition(".")[2]
    if ending in ("yml", "yaml"):
        return "workflow" if ".github/" in path else ""
    return ENDINGS.get(ending, "")


def places(text: str, path: str, language: str, facts: Facts) -> list[tuple[int, str]]:
    """Add the tests of this text to the facts, and return its silencers with their places."""
    if language == "workflow":
        return silencers.in_workflow(text)
    if language == "shell":
        return silencers.in_shell(text)
    if language == "python":
        facts.tests.extend(python.read_tests(text, path))
        return silencers.in_comments(python.read_comments(text), language)
    masked = mask(text, language)
    facts.tests.extend(braces.read_tests(text, masked, path, language))
    found = silencers.in_comments(masked.comments, language)
    return found + silencers.in_attributes(masked.code) if language == "rust" else found


def read(files: dict[str, bytes]) -> Facts:
    """The facts of these files. What cannot be read is said and never passed over."""
    facts = Facts([], [], [])
    for path, data in sorted(files.items()):
        language = language_of(path)
        if not language:
            continue
        try:
            text = data.decode()
            for place, words in places(text, path, language, facts):
                facts.silencers.append(Silencer(path, text.count("\n", 0, place) + 1, words))
        except (SyntaxError, ValueError, RecursionError, tokenize.TokenError) as fault:
            facts.unread.append((path, f"{type(fault).__name__}: {str(fault).partition(chr(10))[0]}"))
    return facts
