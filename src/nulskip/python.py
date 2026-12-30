# SPDX-License-Identifier: MIT OR Apache-2.0
"""Read the tests of a Python file from its syntax tree."""

import ast
import io
import re
import tokenize
from collections.abc import Iterator

from nulskip.facts import Test

SKIPS = re.compile(r"\b(?:skip\w*|xfail|expectedFailure|SkipTest|importorskip)\b")
CONDITIONS = re.compile(r"\b(?:skip[iI]f|skipUnless|importorskip)\b|xfail\(.*condition")
CHECKS = re.compile(r"assert|fail$|raises$|warns$")


def is_test_file(path: str) -> bool:
    """Whether the runners look for tests in it."""
    *folders, name = path.split("/")
    return name.startswith("test") or name.endswith("_test.py") or "tests" in folders


def called(node: ast.AST) -> str:
    """The last word of the name of what is called or named."""
    if isinstance(node, ast.Call):
        node = node.func
    return node.attr if isinstance(node, ast.Attribute) else getattr(node, "id", "")


def reason(node: ast.AST) -> str:
    """The decorator or mark that keeps a test from running."""
    marks = getattr(node, "decorator_list", [node])
    return next((text for mark in marks if SKIPS.search(text := ast.unparse(mark))), "")


def reason_inside(function: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[str, bool]:
    """The call in a test that ends it early, and whether it stands under a condition."""
    for statement in function.body:
        for node in ast.walk(statement):
            if isinstance(node, ast.Call | ast.Name) and SKIPS.fullmatch(called(node)):
                return ast.unparse(node), not isinstance(statement, ast.Expr | ast.Raise)
    return "", False


def count_checks(function: ast.AST, helpers: set[str]) -> int:
    """How often the test compares something, itself or through a function of its file."""
    return sum(
        isinstance(node, ast.Assert)
        or isinstance(node, ast.Call)
        and (called(node) in helpers or bool(CHECKS.search(called(node))))
        for node in ast.walk(function)
    )


def helpers_of(tree: ast.Module) -> set[str]:
    """The functions of a file that compare something and are no tests, and those that call them."""
    functions = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)]
    names: set[str] = set()
    while more := {one.name for one in functions if count_checks(one, names)} - names:
        names |= more
    return {name for name in names if not name.startswith("test")}


def walk(body: list[ast.stmt], skip: str) -> Iterator[tuple[ast.FunctionDef | ast.AsyncFunctionDef, str]]:
    """Every test in these statements, with the reason that stands above it."""
    marks = [node.value for node in body if isinstance(node, ast.Assign) and called(node.targets[0]) == "pytestmark"]
    skip = skip or next(filter(None, map(reason, marks)), "")
    for node in body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            if node.name.startswith("test"):
                yield node, skip
        else:
            inner = [part for name in ("body", "orelse", "handlers", "finalbody") for part in getattr(node, name, [])]
            if inner:
                yield from walk(inner, skip or (reason(node) if isinstance(node, ast.ClassDef) else ""))


def read_tests(text: str, path: str) -> list[Test]:
    """The tests of this file. A file that is not Python is a SyntaxError."""
    if not is_test_file(path):
        ast.parse(text)
        return []
    tests, tree = [], ast.parse(text)
    helpers = helpers_of(tree)
    for node, above in walk(tree.body, ""):
        body = " ".join(map(ast.unparse, node.body))
        words = tuple(re.findall(r"\w+|[^\w\s]", body))
        why = above or reason(node)
        sometimes = bool(CONDITIONS.search(why))
        if not why:
            why, sometimes = reason_inside(node)
        tests.append(Test("python", node.name, path, node.lineno, why, sometimes, count_checks(node, helpers), words))
    return tests


def read_comments(text: str) -> list[tuple[int, str]]:
    """The comments, each with the place where it begins."""
    starts = [0]
    for line in text.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    tokens = tokenize.generate_tokens(io.StringIO(text).readline)
    return [(starts[token.start[0] - 1] + token.start[1], token.string) for token in tokens if token.type == tokenize.COMMENT]
