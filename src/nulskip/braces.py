# SPDX-License-Identifier: MIT OR Apache-2.0
"""Read the tests of Rust, Go, JavaScript, TypeScript and QML."""

import re
from collections.abc import Iterator

from nulskip.facts import Test
from nulskip.mask import Masked, ends_of_groups
from nulskip.silencers import ATTRIBUTE

RUST = re.compile(r"\s*(?:pub(?:\([^)]*\))?\s+)?(?:(?:async|const|unsafe)\s+)*fn\s+(?P<name>\w+)")
RUST_TEST = re.compile(r"#\[\s*(?:\w+\s*::\s*)*(?:test|rstest|test_case|bench|proof)\b")
RUST_SKIP = re.compile(r"#\[\s*ignore\b|\bcfg_attr\s*\([^\]]*\bignore\b")
GO = re.compile(r"^func\s+(?P<name>(?:Test|Fuzz|Benchmark|Example)\w*)\s*\(", re.MULTILINE)
QML = re.compile(r"\bfunction\s+(?P<name>(?:test|benchmark)_\w+)\s*\(")
SCRIPT = re.compile(r"(?<![\w.$])(?P<short>[xf]?)(?P<what>test|it|describe)(?P<marks>(?:\.\w+)*)\s*(?=\()")
FIRST_TEXT = re.compile(r"\(\s*(?P<quote>[\"'`])")
OPTIONS = re.compile(r"^\(\s*[\"'`]\s*[\"'`]\s*,\s*\{[^{}]*\b(?P<why>skip|todo|only)\b(?!\s*:\s*false)(?P<value>\s*:\s*(?!true\b|[\"'`])\S)?")

SKIPS = {
    "go": re.compile(r"\b\w+\.Skip(?:f|Now)?\s*\("),
    "javascript": re.compile(r"\.(?:skip|todo|fixme)\s*\("),
    "qml": re.compile(r"(?<![\w.])skip\s*\("),
    "rust": re.compile(r"(?!)"),
}
CHECKS = {
    "go": re.compile(r"\b\w+\.(?:Error|Fatal|Fail)\w*\s*\(|\b(?:assert|require)\.\w+\s*\("),
    "javascript": re.compile(r"\bassert\b|\bexpect\s*\(|\bt\.(?!test\b|after\b|before\b|mock\b)\w+\s*\("),
    "qml": re.compile(r"\b(?:compare|verify|tryCompare|tryVerify|fuzzyCompare|fail|wait)\s*\("),
    "rust": re.compile(r"\b\w*(?:assert|panic)\w*!|\bunwrap\w*\s*\(|\bexpect\w*\s*\(|\?"),
}


def words_of(text: str, start: int, end: int) -> tuple[str, ...]:
    """The words of a test, to know it again under another name."""
    return tuple(re.findall(r"\w+|[^\w\s]", text[start:end]))


def end_of(ends: dict[int, int], start: int, name: str) -> int:
    """Where a test ends. One without an end was not understood, and nothing is guessed about it."""
    if start not in ends:
        raise ValueError(f"the test {name!r} has no end")
    return ends[start]


def script_name(text: str, masked: Masked, start: int, ends: dict[int, int]) -> tuple[str, int]:
    """The text that names a test, and the bracket before it. A table of cases can stand in between."""
    for _ in range(2):
        if quote := FIRST_TEXT.match(masked.code, start):
            begin = quote.end()
            return text[begin : masked.code.index(quote["quote"], begin)], start
        start = ends.get(start, len(text))
        if not masked.code.startswith("(", start):
            break
    return "", start


def reason_inside(code: str, language: str) -> tuple[str, bool]:
    """The call in a test that ends it early, and whether it stands under a condition."""
    found = SKIPS[language].search(code)
    if not found:
        return "", False
    before = code[: found.start()]
    return found[0].strip(".( "), before.count("{") - before.count("}") > 1


def script_reason(found: re.Match, code: str) -> tuple[str, bool]:
    """Why a test of JavaScript does not run, or keeps the others from running."""
    marks = found["marks"].split(".")[1:]
    if found["short"]:
        return found["short"] + found["what"], False
    if stopped := next((mark for mark in marks if mark in ("skip", "todo", "fixme", "only", "fails")), ""):
        return f"{found['what']}.{stopped}", False
    if options := OPTIONS.match(code):
        return options["why"], bool(options["value"])
    return ("", False) if found["what"] == "describe" else reason_inside(code, "javascript")


def read_script(text: str, masked: Masked, path: str) -> Iterator[Test]:
    """The tests of JavaScript and TypeScript. A group counts only when it does not run."""
    ends = ends_of_groups(masked.code)
    for found in SCRIPT.finditer(masked.code):
        name, start = script_name(text, masked, found.end(), ends)
        if not name:
            continue
        end = end_of(ends, start, name)
        code = masked.code[start:end]
        why, sometimes = script_reason(found, code)
        if found["what"] == "describe" and not why:
            continue
        yield Test(
            "javascript",
            name,
            path,
            text.count("\n", 0, found.start()) + 1,
            why,
            sometimes,
            len(CHECKS["javascript"].findall(code)),
            words_of(text, start + len(name) + 3, end),
        )


def marked_functions(code: str) -> Iterator[tuple[re.Match, str]]:
    """The functions of Rust that have marks above them, with these marks."""
    marks, end = "", -1
    for mark in ATTRIBUTE.finditer(code):
        marks = marks + mark[0] if end >= 0 and not code[end : mark.start()].strip() else mark[0]
        end = mark.end()
        if found := RUST.match(code, end):
            yield found, marks


def read_functions(text: str, masked: Masked, path: str, language: str) -> Iterator[Test]:
    """The tests of a language in which a test is a function."""
    code_of_file, ends = masked.code, ends_of_groups(masked.code)
    if language == "rust":
        functions = ((found, marks) for found, marks in marked_functions(code_of_file) if RUST_TEST.search(marks))
    else:
        functions = ((found, "") for found in {"go": GO, "qml": QML}[language].finditer(code_of_file))
    for found, marks in functions:
        start = code_of_file.find("{", found.end())
        end = end_of(ends, start, found["name"])
        code = code_of_file[start:end]
        ignored = RUST_SKIP.search(marks)
        why, sometimes = (ignored[0].strip("#[( "), "cfg_attr" in ignored[0]) if ignored else reason_inside(code, language)
        yield Test(
            language,
            found["name"],
            path,
            text.count("\n", 0, found.start("name")) + 1,
            why,
            sometimes,
            len(CHECKS[language].findall(code)) + marks.count("should_panic"),
            words_of(text, start, end),
        )


def read_tests(text: str, masked: Masked, path: str, language: str) -> list[Test]:
    """The tests of this file."""
    if language == "javascript":
        return list(read_script(text, masked, path))
    if language == "go" and not path.endswith("_test.go"):
        return []
    return list(read_functions(text, masked, path, language))
