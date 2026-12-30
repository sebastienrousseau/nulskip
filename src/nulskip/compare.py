# SPDX-License-Identifier: MIT OR Apache-2.0
"""Hold two states of a repository against each other."""

from collections import Counter, defaultdict
from typing import NamedTuple

from nulskip.facts import Facts, Silencer, Test

# So much of two tests has to be the same for one to be the other under a new name.
ALIKE = 0.7


class Finding(NamedTuple):
    """One thing that a person has to look at. A renamed or a depending test is only said."""

    rule: str
    path: str
    line: int
    subject: str
    detail: str


Pair = tuple[Test, Test]


def pair_by_name(old: list[Test], new: list[Test]) -> tuple[list[Pair], list[Test], list[Test]]:
    """The tests that kept their names, and those left on each side. Of two with one name, those of one file belong together."""
    waiting = defaultdict(list)
    for test in new:
        waiting[test.language, test.name].append(test)
    pairs, left = [], []
    for test in sorted(old, key=lambda one: all(one.path != other.path for other in waiting[one.language, one.name])):
        others = waiting[test.language, test.name]
        if others:
            others.sort(key=lambda other: other.path != test.path)
            pairs.append((test, others.pop(0)))
        else:
            left.append(test)
    return pairs, left, [test for others in waiting.values() for test in others]


def likeness(one: Counter, other: Counter) -> float:
    """How much of two tests is the same, from 0 to 1."""
    small, large = sorted((one.total(), other.total()))
    if small < ALIKE * large or not large:
        return 0.0  # They cannot be alike enough, whatever they say.
    shared = (one & other).total()
    return shared / (small + large - shared)


def pair_the_alike(old: list[Test], new: list[Test]) -> list[Pair]:
    """The tests that say nearly the same, the most alike first."""
    first_words, second_words = [Counter(one.words) for one in old], [Counter(one.words) for one in new]
    scores = sorted(
        (-score, first, second)
        for first, one in enumerate(first_words)
        for second, other in enumerate(second_words)
        if (score := likeness(one, other)) >= ALIKE
    )
    pairs, used = {}, set()
    for _, first, second in scores:
        if first not in pairs and second not in used:
            pairs[first] = second
            used.add(second)
    return [(old[first], new[second]) for first, second in pairs.items()]


def pair_by_text(old: list[Test], new: list[Test]) -> tuple[list[Pair], list[Test], list[Test]]:
    """The tests with a new name: first those of one file, then those that also moved."""
    pairs: list[Pair] = []
    for key in (lambda one: (one.language, one.path), lambda one: (one.language, "")):
        here, there = defaultdict(list), defaultdict(list)
        for tests, groups in ((old, here), (new, there)):
            for test in tests:
                groups[key(test)].append(test)
        found = [pair for group, tests in here.items() for pair in pair_the_alike(tests, there[group])]
        gone, came = {id(one) for one, _ in found}, {id(other) for _, other in found}
        old, new = [one for one in old if id(one) not in gone], [one for one in new if id(one) not in came]
        pairs += found
    return pairs, old, new


def weakened(old: Test | None, new: Test) -> list[Finding]:
    """What a test lost that is still there."""
    found = []
    if new.skip and not old and new.sometimes:
        found.append(Finding("depending-test", new.path, new.line, new.name, new.skip))
    elif new.skip and (not old or not old.skip or old.sometimes and not new.sometimes):
        found.append(Finding("skipped-test", new.path, new.line, new.name, new.skip))
    if old and old.checks and not new.checks:
        found.append(Finding("emptied-test", new.path, new.line, new.name, f"it compared {old.checks} times, and now never"))
    return found


def compare_tests(old: list[Test], new: list[Test]) -> list[Finding]:
    """Tests that are gone, skipped, emptied or renamed."""
    same, gone, added = pair_by_name(old, new)
    renamed, gone, added = pair_by_text(gone, added)
    found = [Finding("lost-test", test.path, test.line, test.name, "") for test in gone if not test.skip or test.sometimes]
    found += [Finding("renamed-test", new.path, new.line, old.name, new.name) for old, new in renamed]
    for before, after in same + renamed:
        found += weakened(before, after)
    for test in added:
        found += weakened(None, test)
    return found


def compare_silencers(old: list[Silencer], new: list[Silencer]) -> list[Finding]:
    """Silencers that are there more often than before. One that moved is not new."""
    spare = Counter(one.text for one in old)
    homes = Counter((one.path, one.text) for one in old)
    found = []
    # Those that stand where they stood come first, so that the new place is the one that is named.
    for one in sorted(new, key=lambda one: homes[one.path, one.text] == 0):
        if spare[one.text] > 0:
            spare[one.text] -= 1
        else:
            found.append(Finding("silenced-check", one.path, one.line, one.text, ""))
    return found


def compare(old: Facts, new: Facts) -> list[Finding]:
    """Everything that got weaker from the old state to the new one."""
    found = compare_tests(old.tests, new.tests) + compare_silencers(old.silencers, new.silencers)
    unread = dict(old.unread) | dict(new.unread)
    found += [Finding("unread-file", path, 1, path, why) for path, why in unread.items()]
    return sorted(found, key=lambda one: (one.rule, one.path, one.line, one.subject))
