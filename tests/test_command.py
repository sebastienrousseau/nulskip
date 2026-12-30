# SPDX-License-Identifier: MIT OR Apache-2.0
"""The command, on real repositories."""

import os
import runpy
import subprocess
import sys
import unittest
from unittest import mock

from support import Repository

ONE = "def test_a(): assert add(1, 2) == 3\n"
TWO = ONE + "def test_b(): assert open('c').read() == 'd'\n"


class Command(Repository):
    """What a person or a machine gets to see."""

    def test_a_change_that_weakens_nothing_passes(self):
        base = self.commit(test_a__py=ONE)
        self.commit(test_a__py=TWO)
        code, text = self.run_it(base)
        self.assertEqual(code, 0)
        self.assertIn("1 changed files read, 0 to look at", text)

    def test_a_lost_test_fails_and_is_named_with_its_place(self):
        base = self.commit(test_a__py=TWO)
        self.commit(test_a__py=ONE)
        code, text = self.run_it(base)
        self.assertEqual(code, 1)
        self.assertIn("lost-test: 1 tests are gone\n  test_a.py:2  test_b\n", text)
        self.assertIn("Nulskip-Allow", text)

    def test_a_reason_in_a_commit_allows_one_finding(self):
        base = self.commit(test_a__py=TWO)
        self.commit("remove c\n\nNulskip-Allow: lost-test test_b because the file c is gone", test_a__py=ONE)
        code, text = self.run_it(base)
        self.assertEqual(code, 0)
        self.assertIn("test_b  [allowed: the file c is gone]", text)

    def test_a_permission_without_a_reason_allows_nothing(self):
        base = self.commit(test_a__py=TWO)
        self.commit("remove c\n\nNulskip-Allow: lost-test test_b", test_a__py=ONE)
        self.assertEqual(self.run_it(base)[0], 1)

    def test_a_permission_for_one_test_allows_no_other(self):
        base = self.commit(test_a__py=TWO)
        self.commit("remove\n\nNulskip-Allow: lost-test test_b because it is gone", test_a__py="\n")
        code, text = self.run_it(base)
        self.assertEqual(code, 1)
        self.assertIn("1 to look at", text)

    def test_a_renamed_test_is_said_and_passes(self):
        base = self.commit(test_a__py=ONE)
        self.commit(test_a__py=ONE.replace("test_a", "test_sums"))
        code, text = self.run_it(base)
        self.assertEqual(code, 0)
        self.assertIn("test_a -> test_sums", text)

    def test_a_test_that_moved_to_another_file_is_not_lost(self):
        base = self.commit(test_a__py=TWO)
        self.commit(test_a__py=None, test_c__py=TWO)
        self.assertEqual(self.run_it(base)[0], 0)

    def test_a_skip_is_told_with_its_words(self):
        base = self.commit(test_a__py=ONE)
        self.commit(test_a__py="@pytest.mark.skip(reason='slow')\n" + ONE)
        self.assertIn("test_a: pytest.mark.skip(reason='slow')", self.run_it(base)[1])

    def test_what_others_did_on_the_base_is_not_ours(self):
        self.commit(test_a__py=ONE)
        self.git("switch", "-q", "-c", "work")
        self.commit(a__txt="a")
        self.git("switch", "-q", "main")
        self.commit(test_a__py=TWO)
        self.assertEqual(self.run_it("main", "work")[0], 0)

    def test_the_first_commit_can_be_the_base_of_itself(self):
        base = self.commit(test_a__py=ONE)
        self.assertEqual(self.run_it(base)[0], 0)

    def test_a_link_is_not_followed(self):
        base = self.commit(a__txt="a")
        os.symlink("/etc/passwd", self.root / "test_a.py")
        self.commit()
        self.assertIn("0 changed files read", self.run_it(base)[1])

    def test_an_unknown_base_compares_nothing_and_says_so(self):
        self.commit(a__txt="a")
        for base in ("nowhere", "--help"):
            code, text = self.run_it("--", base)
            self.assertEqual(code, 2)
            self.assertIn("nothing was compared", text)

    def test_two_histories_without_a_common_commit_compare_nothing(self):
        self.commit(a__txt="a")
        self.git("switch", "-q", "--orphan", "other")
        self.commit(b__txt="b")
        code, text = self.run_it("main")
        self.assertEqual(code, 2)
        self.assertIn("fetch the whole history", text)

    def test_a_computer_without_git_compares_nothing(self):
        with mock.patch.dict(os.environ, PATH="/nowhere"):
            code, text = self.run_it("main")
        self.assertEqual(code, 2)
        self.assertIn("git did not start", text)

    def test_a_name_cannot_steer_the_terminal(self):
        base = self.commit(a_test__mjs='test("a\x1b[2J", () => { assert(1); });\n')
        self.commit(a_test__mjs=None)
        self.assertNotIn("\x1b", self.run_it(base)[1])

    def test_the_working_folder_stays_as_it_was(self):
        base = self.commit(test_a__py=TWO)
        self.commit(test_a__py=ONE)
        (self.root / "new.txt").write_text("mine")
        before = self.git("status", "--porcelain")
        self.run_it(base)
        self.assertEqual(self.git("status", "--porcelain"), before)

    def test_it_starts_as_a_module(self):
        base = self.commit(test_a__py=ONE)
        with mock.patch.object(sys, "argv", ["nulskip", base]), self.assertRaises(SystemExit) as ended:
            runpy.run_module("nulskip", run_name="__main__")
        self.assertEqual(ended.exception.code, 0)

    def test_no_file_that_it_reads_is_run(self):
        base = self.commit(a__txt="a")
        self.commit(test_a__py=f"open({str(self.root / 'ran')!r}, 'w')\n" + ONE)
        self.run_it(base)
        self.assertFalse((self.root / "ran").exists())


class Own(unittest.TestCase):
    """What it promises about itself."""

    def test_it_needs_nothing_but_python(self):
        text = "import sys; import nulskip.cli; print([n for n in sys.modules if n.partition('.')[0] not in {*sys.stdlib_module_names, 'nulskip', '__main__'}])"
        done = subprocess.run([sys.executable, "-S", "-c", text], capture_output=True, text=True, check=True, env={"PYTHONPATH": ":".join(sys.path)})
        self.assertEqual(done.stdout.strip(), "[]")


if __name__ == "__main__":
    unittest.main()
