# SPDX-License-Identifier: MIT OR Apache-2.0
"""The command."""

import argparse
import sys

from nulskip import __version__
from nulskip.compare import Finding, compare
from nulskip.git import Trouble, allowances, changed_files, commit_of, starting_point
from nulskip.read import language_of, read

TITLES = {
    "lost-test": "tests are gone",
    "skipped-test": "tests do not run any more",
    "emptied-test": "tests compare nothing any more",
    "silenced-check": "checks were told to be quiet",
    "unread-file": "files could not be read",
    "depending-test": "new tests run only where the computer allows it (nothing to do)",
    "renamed-test": "tests have a new name (nothing to do)",
}
ONLY_SAID = ("depending-test", "renamed-test")
HELP = (
    "To allow one of them, a line in a commit message says why: "
    "Nulskip-Allow: lost-test NAME because REASON"
)


def options(words: list[str] | None) -> argparse.Namespace:
    """What was asked for."""
    parser = argparse.ArgumentParser(prog="nulskip", description=sys.modules["nulskip"].__doc__, epilog=HELP)
    parser.add_argument("base", help="the branch or commit that the work started from, such as origin/main")
    parser.add_argument("head", nargs="?", default="HEAD", help="the work to look at (HEAD)")
    parser.add_argument("--version", action="version", version=f"nulskip {__version__}")
    return parser.parse_args(words)


def show(findings: list[Finding], allowed: dict[tuple[str, str], str]) -> int:
    """Print what was found, and return how much of it nobody has allowed."""
    open_ones = 0
    for rule, title in TITLES.items():
        ours = [one for one in findings if one.rule == rule]
        if not ours:
            continue
        print(f"\n{rule}: {len(ours)} {title}")
        for one in ours:
            why = allowed.get((rule, one.subject))
            open_ones += why is None and rule not in ONLY_SAID
            detail = (" -> " if rule == "renamed-test" else ": ") + one.detail if one.detail else ""
            reason = f"  [allowed: {why}]" if why else ""
            print(printable(f"  {one.path}:{one.line}  {one.subject}{detail}{reason}"))
    return open_ones


def printable(text: str) -> str:
    """The text without signs that steer a terminal. Names come from files of others."""
    return "".join(sign if sign.isprintable() else "\N{REPLACEMENT CHARACTER}" for sign in text)


def main(words: list[str] | None = None) -> int:
    """Compare two states. 0: nothing got weaker, 1: something did, 2: it could not be compared."""
    asked = options(words)
    try:
        new = commit_of(asked.head)
        old = starting_point(asked.base, asked.head)
        before, after = changed_files(old, new)
        allowed = allowances(old, new)
    except Trouble as fault:
        print(printable(f"nulskip: nothing was compared. {fault}"), file=sys.stderr)
        return 2
    left = show(compare(read(before), read(after)), allowed)
    looked = sum(bool(language_of(path)) for path in {*before, *after})
    print(f"\nnulskip: {old[:10]}..{new[:10]}, {looked} changed files read, {left} to look at")
    if left:
        print(HELP)
    return 1 if left else 0
