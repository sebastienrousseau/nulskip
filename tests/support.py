# SPDX-License-Identifier: MIT OR Apache-2.0
"""A small repository to compare two states of."""

import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from nulskip.cli import main
from nulskip.compare import compare
from nulskip.read import read

QUIET = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
PERSON = ("-c", "user.name=A", "-c", "user.email=a@example.org")


def weaker(path, before, after):
    """The rules that a change of one file breaks, each with its subject."""
    old = {} if before is None else {path: before.encode()}
    new = {} if after is None else {path: after.encode()}
    return [(one.rule, one.subject) for one in compare(read(old), read(new))]


class Repository(unittest.TestCase):
    """A repository of its own for each test."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        kept = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
        change = mock.patch.dict(os.environ, {**kept, **QUIET}, clear=True)
        change.start()
        self.addCleanup(change.stop)
        self.git("init", "-q", "-b", "main")
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)

    def git(self, *words):
        """Run Git here."""
        done = subprocess.run(["git", "-C", self.root, *PERSON, *words], check=True, capture_output=True, text=True)
        return done.stdout.strip()

    def commit(self, message="a change", **files):
        """Write these files, or remove those that are None, and commit. In a name, __ stands for a dot."""
        for name, text in files.items():
            path = self.root / name.replace("__", ".")
            if text is None:
                path.unlink()
            else:
                path.write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def run_it(self, *words):
        """What the command answers: its code, and what it printed."""
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = main(list(words))
        return code, out.getvalue() + err.getvalue()
