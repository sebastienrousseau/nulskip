# SPDX-License-Identifier: MIT OR Apache-2.0
"""What a source file says about its tests and its silenced checks."""

from typing import NamedTuple


class Test(NamedTuple):
    """One test. `skip` says why it does not run, and `sometimes` that this depends on the computer."""

    language: str
    name: str
    path: str
    line: int
    skip: str
    sometimes: bool
    checks: int
    words: tuple[str, ...]


class Silencer(NamedTuple):
    """A place that tells a check to be quiet, or a step of CI that may fail."""

    path: str
    line: int
    text: str


class Facts(NamedTuple):
    """All that was read. `unread` holds the files that could not be."""

    tests: list[Test]
    silencers: list[Silencer]
    unread: list[tuple[str, str]]
