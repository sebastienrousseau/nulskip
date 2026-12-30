# SPDX-License-Identifier: MIT OR Apache-2.0
"""Fuzz target for the readers. The tests replay its seeds."""

from __future__ import annotations

import sys
from pathlib import Path

try:
    import atheris
except ImportError:
    atheris = None

# The fuzzing build puts the package beside this file.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from nulskip.compare import compare
from nulskip.mask import PATTERNS, mask
from nulskip.read import read

PATHS = ("tests/test_a.py", "a.rs", "a_test.go", "a.test.ts", "tst_a.qml", "a.sh", ".github/workflows/a.yml")


def check(data: bytes) -> None:
    """Whatever a file holds, it is read or named, and a state is never weaker than itself."""
    path, body = PATHS[data[0] % len(PATHS)] if data else PATHS[0], data[1:]
    facts = read({path: body})
    if facts.unread:
        return
    if left := [one for one in compare(facts, facts) if one.rule != "unread-file"]:
        raise ValueError(left)
    lines = body.count(b"\n") + 1
    if any(not 1 <= one.line <= lines for one in [*facts.tests, *facts.silencers]):
        raise ValueError(facts)
    text = body.decode()
    for language in PATTERNS:
        code = mask(text, language).code
        if len(code) != len(text) or code.count("\n") != text.count("\n"):
            raise ValueError((language, text))


def main() -> None:
    """Run the fuzzer."""
    atheris.instrument_all()
    atheris.Setup(sys.argv, check)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
