# SPDX-License-Identifier: MIT OR Apache-2.0
"""The words that tell a check to be quiet."""

import re

CODES = r"(?:[:=]?\s*\[?[A-Za-z]+[\w-]*\d*(?:\s*,\s*[A-Za-z][\w/-]*)*\]?)?"
COMMENTS = {
    "python": r"(?:ruff:\s*|flake8:\s*)?noqa(?::\s*[A-Z]+\d+(?:[,\s]+[A-Z]+\d+)*)?"
    r"|(?:type|pyright|mypy):\s*ignore(?:-errors)?(?:\[[\w, -]*\])?"
    r"|pragma:\s*no\s*(?:cover|branch|mutate)|pylint:\s*(?:disable|skip-file)" + CODES + r"|nosec\b(?:\s+B\d+)?|nosemgrep\b",
    "go": r"nolint(?::[\w,-]+)?|#nosec\b(?:\s+G\d+)?|lint:(?:file-)?ignore\s+\S+|coverage:ignore",
    "javascript": r"eslint-disable(?:-next-line|-line)?(?:\s+[\w@/-]+(?:\s*,\s*[\w@/-]+)*)?"
    r"|@ts-(?:ignore|nocheck|expect-error)|biome-ignore\s+[\w/]+"
    r"|(?:istanbul|c8|v8)\s+ignore(?:\s+\w+)?|node:coverage\s+(?:ignore|disable)(?:\s+next)?",
    "rust": r"\bcoverage:\s*ignore|\bnosemgrep\b",
    "shell": r"shellcheck\s+disable=[\w,]+",
}
COMMENTS["qml"] = COMMENTS["javascript"] + r"|qmllint\s+disable(?:\s+[\w-]+)?"
IN_COMMENTS = {language: re.compile(pattern) for language, pattern in COMMENTS.items()}

# Rust says it in an attribute, which is code.
RUST = re.compile(r"\b(?:allow|expect)\s*\([^()]*\)")
ATTRIBUTE = re.compile(r"#!?\[(?:[^\[\]]|\[[^\[\]]*\])*\]")
WORKFLOW = re.compile(r"continue-on-error:\s*(?!false\b)\S.*|\|\|\s*(?:true|:)(?=\s|$)|\bif:\s*(?:\$\{\{\s*)?false\b")


def one_line(text: str) -> str:
    """The text without needless spaces."""
    return " ".join(text.split())


def in_comments(comments: list[tuple[int, str]], language: str) -> list[tuple[int, str]]:
    """The silencers in these comments, each with its place."""
    pattern = IN_COMMENTS[language]
    return [(place + found.start(), one_line(found[0])) for place, text in comments for found in pattern.finditer(text)]


def in_attributes(code: str) -> list[tuple[int, str]]:
    """The lints that a file of Rust switches off."""
    return [
        (attribute.start(), one_line(found[0]))
        for attribute in ATTRIBUTE.finditer(code)
        for found in RUST.finditer(attribute[0])
    ]


def in_workflow(text: str) -> list[tuple[int, str]]:
    """The steps of a workflow that may fail unseen."""
    code = re.sub(r"(?:^|(?<=\s))#[^\n]*", lambda comment: " " * len(comment[0]), text)
    return [(found.start(), one_line(found[0])) for found in WORKFLOW.finditer(code)]


def in_shell(text: str) -> list[tuple[int, str]]:
    """The checks that a script switches off."""
    lines = re.finditer(r"^[ \t]*#[^\n]*", text, re.MULTILINE)
    return in_comments([(line.start(), line[0]) for line in lines], "shell")
