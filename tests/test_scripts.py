# SPDX-License-Identifier: MIT OR Apache-2.0
"""The scripts of this repository."""

import contextlib
import io
import json
import random
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from support import Repository

from nulskip.compare import compare_silencers
from nulskip.facts import Silencer

ROOT = Path(__file__).resolve().parents[1]


def run(name, *words):
    """Run a script as a program. What it printed, and how it ended."""
    said = io.StringIO()
    with mock.patch.object(sys, "argv", [name, *words]), contextlib.redirect_stdout(said):
        try:
            runpy.run_path(str(ROOT / "scripts" / name), run_name="__main__")
        except SystemExit as end:
            return said.getvalue(), end.code
    raise AssertionError("a program ends with a code")


class ReadmeCheck(unittest.TestCase):
    """scripts/check_readme.py"""

    def test_the_readme_has_every_section_and_no_dead_link(self):
        self.assertEqual(run("check_readme.py"), ("", 0))

    def test_a_readme_with_faults_is_refused(self):
        script = runpy.run_path(str(ROOT / "scripts/check_readme.py"))
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "README.md").write_text("## Install\n{{NAME}} [a](docs/a.md) [b](#b) [c](https://c.example)\n", encoding="utf-8")
            found = script["faults"](Path(folder))
            self.assertEqual(len(found), 3)
            script["main"].__globals__["ROOT"] = Path(folder)
            with contextlib.redirect_stdout(io.StringIO()) as said:
                self.assertEqual(script["main"](), 1)
        self.assertIn("README.md: docs/a.md is not there", said.getvalue())


class Workflows(unittest.TestCase):
    """.github/workflows and proofs, which only GitHub runs."""

    def test_a_command_with_a_colon_and_a_space_stands_in_quotes(self):
        # Without them GitHub cannot read the file, and runs none of its checks.
        for file in sorted(ROOT.glob(".github/workflows/*.yml")):
            for line in file.read_text(encoding="utf-8").splitlines():
                command = line.partition("run: ")[2]
                self.assertFalse(": " in command and command[0] not in "\"'|>", f"{file.name}: {line.strip()}")

    def test_the_proof_has_the_manifest_that_lean_asks_for(self):
        manifest = json.loads((ROOT / "proofs/lake-manifest.json").read_text(encoding="utf-8"))
        self.assertIn(f'name = "{manifest["name"]}"', (ROOT / "proofs/lakefile.toml").read_text(encoding="utf-8"))
        self.assertEqual(manifest["packages"], [])


class Bench(Repository):
    """scripts/bench.py"""

    def test_the_benchmark_names_what_it_compared(self):
        base = self.commit(test_a__py="def test_a(): assert 1\n")
        self.commit(test_a__py="def test_a(): assert 2\n")
        said, code = run("bench.py", str(Path.cwd()), base)
        self.assertEqual(code, 0)
        self.assertRegex(said, r"1 changed files read[^\n]*\nmedian of five: \d+\.\d\d s")

    def test_the_benchmark_says_what_went_wrong(self):
        self.commit(test_a__py="a = 1\n")
        self.assertIn("nothing was compared", run("bench.py", str(Path.cwd()), "no-such-branch")[1])
        self.assertIn("Use: bench.py", run("bench.py")[1])


class Coverage(unittest.TestCase):
    """scripts/coverage.py, on a small repository of its own."""

    def measure(self, test):
        """What it says of a program with two lines in a function."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            for name, text in (("src/part.py", "def half(a):\n    return a / 2\n"), ("tests/test_part.py", test), ("tool", "#!/usr/bin/env python3\n")):
                (root / name).parent.mkdir(exist_ok=True)
                (root / name).write_text(text, encoding="utf-8")
            subprocess.run(["git", "init", "-q", root], check=True)
            subprocess.run(["git", "-C", root, "add", "."], check=True)
            return run("coverage.py", "100", str(root))

    def test_a_line_that_no_test_runs_is_named(self):
        said, code = self.measure("import unittest, part\nclass A(unittest.TestCase):\n    def test_a(self): pass\n")
        self.assertEqual(code, 1)
        self.assertIn("src/part.py: 1 of 2 lines never run: [2]", said)

    def test_a_program_that_its_tests_reach_passes(self):
        said, code = self.measure("import unittest, part\nclass A(unittest.TestCase):\n    def test_a(self): self.assertEqual(part.half(4), 2)\n")
        self.assertEqual((code, said), (0, "[coverage] 100.00% of 2 lines, at least 100% needed\n"))


class Proof(unittest.TestCase):
    """proofs/Counting.lean speaks of numbers. This holds the program to the same numbers."""

    def test_the_program_counts_silencers_as_the_proof_does(self):
        chance = random.Random(1)
        for _ in range(500):
            old, new = ([Silencer(chance.choice("ab"), 1, "noqa") for _ in range(chance.randrange(6))] for _ in range(2))
            self.assertEqual(len(compare_silencers(old, new)), max(0, len(new) - len(old)))


if __name__ == "__main__":
    unittest.main()
