# SPDX-License-Identifier: MIT OR Apache-2.0
"""Every rule in every language."""

import unittest

from support import weaker

from nulskip.read import read

PYTHON = "import unittest\n\nclass Sums(unittest.TestCase):\n{marks}    def test_{name}(self):\n        {body}\n"
RUST = "{marks}#[test]\nfn {name}() {{ {body} }}\n"
GO = "package a\n\nfunc Test{name}(t *testing.T) {{ {body} }}\n"
SCRIPT = 'test{marks}("{name}", () => {{ {body} }});\n'
QML = "TestCase {{\n    function test_{name}() {{ {body} }}\n}}\n"

# Of each language: a file, a test, a body that compares, one that does not, and ways to skip.
LANGUAGES = {
    "python": ("tests/test_a.py", PYTHON, "self.assertEqual(1, 1)", "sum([1, 1])", "self.skipTest('no')"),
    "rust": ("src/a.rs", RUST, "assert_eq!(1, 1);", "let _ = 1;", None),
    "go": ("a_test.go", GO, 'if 1 != 1 { t.Fatal("no") }', "_ = 1", "t.Skip()"),
    "javascript": ("a.test.mjs", SCRIPT, "assert.equal(1, 1);", "let a = 1;", "t.skip();"),
    "typescript": ("a.spec.ts", SCRIPT, "expect(1).toBe(1);", "let a = 1;", "test.skip();"),
    "qml": ("tst_a.qml", QML, "compare(1, 1)", "let a = 1", 'skip("no")'),
}


def write(form, body, name="adds", marks=""):
    """A file with one test."""
    return form.format(name=name, body=body, marks=marks)


class EveryLanguage(unittest.TestCase):
    """What holds for all of them."""

    def each(self):
        for language, (path, form, *bodies) in LANGUAGES.items():
            with self.subTest(language):
                yield path, form, *bodies

    def subject(self, form):
        """The name of the test `adds`, as this form spells it."""
        return next((mark + "adds" for mark in ("test_", "Test") if mark + "{name}" in form), "adds")

    def test_a_removed_test_is_named(self):
        for path, form, body, _, _ in self.each():
            self.assertEqual(weaker(path, write(form, body), ""), [("lost-test", self.subject(form))])

    def test_a_removed_file_loses_its_tests(self):
        for path, form, body, _, _ in self.each():
            self.assertEqual(weaker(path, write(form, body), None), [("lost-test", self.subject(form))])

    def test_a_renamed_test_is_not_lost(self):
        for path, form, body, _, _ in self.each():
            found = weaker(path, write(form, body), write(form, body, "sums_are_right"))
            self.assertEqual(found, [("renamed-test", self.subject(form))])

    def test_a_test_that_stays_is_no_finding(self):
        for path, form, body, _, _ in self.each():
            self.assertEqual(weaker(path, write(form, body), "\n" + write(form, body + " ")), [])

    def test_a_new_test_is_no_finding(self):
        for path, form, body, _, _ in self.each():
            self.assertEqual(weaker(path, None, write(form, body)), [])

    def test_a_test_that_compares_nothing_any_more_is_named(self):
        for path, form, body, empty, _ in self.each():
            self.assertEqual(weaker(path, write(form, body), write(form, empty)), [("emptied-test", self.subject(form))])

    def test_a_test_that_ends_itself_is_named(self):
        for path, form, body, _, skip in self.each():
            if skip:
                stopped = write(form, f"{skip}; {body}")
                self.assertEqual(weaker(path, write(form, body), stopped), [("skipped-test", self.subject(form))])

    def test_a_new_test_that_never_runs_is_named(self):
        for path, form, body, _, skip in self.each():
            if skip:
                self.assertEqual(weaker(path, None, write(form, f"{skip}; {body}")), [("skipped-test", self.subject(form))])

    def test_a_skipped_test_that_goes_away_is_no_loss(self):
        for path, form, body, _, skip in self.each():
            if skip:
                self.assertEqual(weaker(path, write(form, f"{skip}; {body}"), ""), [])


class Marks(unittest.TestCase):
    """The ways of each language to leave a test out."""

    def check(self, language, marks, rule="skipped-test"):
        path, form, body, *_ = LANGUAGES[language]
        found = weaker(path, write(form, body), write(form, body, marks=marks))
        self.assertEqual([one for one, _ in found], [rule], marks)

    def test_python_leaves_a_test_out_with_a_decorator(self):
        for mark in ("unittest.skip('no')", "pytest.mark.skip", "pytest.mark.xfail(reason='no')", "unittest.expectedFailure"):
            self.check("python", f"    @{mark}\n")

    def test_python_leaves_a_whole_class_out(self):
        text = write(PYTHON, "self.assertEqual(1, 1)")
        after = text.replace("class", "@unittest.skip('no')\nclass")
        self.assertEqual(weaker("test_a.py", text, after), [("skipped-test", "test_adds")])

    def test_python_leaves_a_whole_file_out(self):
        text = write(PYTHON, "self.assertEqual(1, 1)")
        after = "pytestmark = pytest.mark.skip\n" + text
        self.assertEqual(weaker("test_a.py", text, after), [("skipped-test", "test_adds")])

    def test_rust_ignores_a_test(self):
        for mark in ("#[ignore]\n", '#[ignore = "slow"]\n', '#[cfg_attr(miri, ignore)]\n'):
            self.check("rust", mark)

    def test_javascript_leaves_a_test_out(self):
        for mark in (".skip", ".todo", ".fails"):
            self.check("javascript", mark)

    def test_javascript_runs_one_test_and_no_other(self):
        self.check("javascript", ".only")

    def test_javascript_leaves_a_test_out_with_a_letter(self):
        for word in ("xit", "fit", "xtest"):
            found = weaker("a.test.js", 'it("adds", () => { expect(1); });', word + '("adds", () => { expect(1); });')
            self.assertEqual(found, [("skipped-test", "adds")])

    def test_a_new_test_of_javascript_that_never_runs_is_named(self):
        for start in ("xit(", "it.only(", "it.todo(", "describe.skip("):
            self.assertEqual(weaker("a.test.js", "", start + '"adds", () => {});'), [("skipped-test", "adds")])

    def test_javascript_leaves_a_test_out_with_an_option(self):
        before = 'test("adds", () => { assert(1); });'
        for option, rule in (("skip: true", ["skipped-test"]), ("skip: 'no'", ["skipped-test"]), ("skip: false", []), ("skip", ["skipped-test"])):
            after = before.replace("() =>", "{ " + option + " }, () =>")
            self.assertEqual([one for one, _ in weaker("a.test.js", before, after)], rule, option)

    def test_javascript_leaves_a_group_out(self):
        text = 'describe("sums", () => { it("adds", () => { expect(1); }); });'
        self.assertEqual(weaker("a.test.js", text, text.replace("describe", "describe.skip")), [("skipped-test", "sums")])

    def test_a_table_of_cases_is_one_test(self):
        text = 'test.each([[1, 1], [2, 2]])("same %i", (a, b) => { expect(a).toBe(b); });'
        self.assertEqual(weaker("a.test.js", text, ""), [("lost-test", "same %i")])

    def test_a_call_without_a_name_is_no_test(self):
        self.assertEqual(weaker("a.js", "if (it(1)) test(a)(b); test", ""), [])

    def test_a_proof_of_rust_is_a_test(self):
        text = "#[kani::proof]\nfn holds() { assert!(true); }\n"
        self.assertEqual(weaker("a.rs", text, ""), [("lost-test", "holds")])


class Places(unittest.TestCase):
    """The line that a finding names is the line of the test or of the silencer."""

    def test_every_finding_names_its_line(self):
        for path, text in (
            ("test_a.py", "\n\ndef test_a(): assert 1\n"),
            ("a.rs", "\n#[test]\nfn a() { assert!(true); }\n"),
            ("a_test.go", "\n\nfunc TestA(t *testing.T) { t.Fatal() }\n"),
            ("a.test.js", '\n\ntest("a", () => { expect(1); });\n'),
            ("tst_a.qml", "\n\nfunction test_a() { verify(1) }\n"),
        ):
            self.assertEqual([one.line for one in read({path: text.encode()}).tests], [3], path)
        for path, text in (
            ("a.py", "é = 1\n\nb = 2  # noqa\n"),
            ("a.go", "\n\n//nolint\n"),
            ("a.rs", "\n\n#[allow(a)]\n"),
            ("a.sh", "\n\n  # shellcheck disable=SC1\n"),
            (".github/workflows/a.yml", "\n\ncontinue-on-error: true\n"),
        ):
            self.assertEqual([one.line for one in read({path: text.encode()}).silencers], [3], path)


class Conditions(unittest.TestCase):
    """A test that needs a tool runs only where the tool is."""

    NEW = [
        ("test_a.py", "@unittest.skipUnless(shutil.which('a'), 'no')\ndef test_a(): assert 1\n"),
        ("test_a.py", "def test_a():\n    if not tool: pytest.skip('no')\n    assert 1\n"),
        ("a_test.go", "func TestA(t *testing.T) {\n if testing.Short() { t.Skip() }\n t.Fatal() }\n"),
        ("a.test.js", 'test("a", { skip: !tool }, () => { assert(1); });'),
        ("a.rs", "#[cfg_attr(miri, ignore)]\n#[test]\nfn a() { assert!(true); }\n"),
    ]

    def test_a_new_test_with_a_condition_is_only_said(self):
        for path, text in self.NEW:
            self.assertEqual([rule for rule, _ in weaker(path, None, text)], ["depending-test"], text)

    def test_a_lost_test_with_a_condition_is_lost(self):
        for path, text in self.NEW:
            self.assertEqual([rule for rule, _ in weaker(path, text, None)], ["lost-test"], text)

    def test_a_condition_that_becomes_a_no_is_named(self):
        before = "@unittest.skipIf(old, 'no')\ndef test_a(): assert 1\n"
        self.assertEqual(weaker("test_a.py", before, before.replace("skipIf(old, ", "skip(")), [("skipped-test", "test_a")])


class Reading(unittest.TestCase):
    """What could mislead a program that reads code."""

    def test_a_test_in_a_string_or_a_comment_is_none(self):
        for path, text in (
            ("a.rs", 'const A: &str = r#"\n#[test]\nfn a() {}\n"#;\n/* /* #[test] fn b() {} */ #[test] fn c() {} */\n// #[test]\n'),
            ("a_test.go", "var a = `\nfunc TestA(t *testing.T) {}\n`\n/*\nfunc TestB(t *testing.T) {}\n*/\n"),
            ("a.test.js", "// test('a', () => {})\nconst a = `\ntest('b', () => {})`;\n"),
            ("test_a.py", 'A = """\ndef test_a(): assert 1\n"""\n# def test_b(): assert 1\n'),
        ):
            self.assertEqual(weaker(path, text, ""), [], path)

    def test_a_bracket_in_a_string_ends_no_test(self):
        before = 'test("a", () => { say("})"); /[}"]/.test(b); return /\\}/; expect(1); });'
        self.assertEqual(weaker("a.test.js", before, before.replace("expect(1)", "end(1)")), [("emptied-test", "a")])

    def test_a_division_is_no_regular_expression(self):
        before = 'test("a", () => { const c = a / b; expect(c / 2); });'
        self.assertEqual(weaker("a.test.js", before, before.replace("expect", "end")), [("emptied-test", "a")])

    def test_a_lifetime_of_rust_opens_no_string(self):
        text = "#[test]\nfn a() { let b: &'static str = f::<'_>('}', '\\''); assert!(true); }\n"
        self.assertEqual(weaker("a.rs", text, text.replace("assert!(true)", "()")), [("emptied-test", "a")])

    def test_a_comment_without_an_end_is_a_comment(self):
        self.assertEqual(weaker("a.rs", "/* #[test] fn a() {}", ""), [])

    def test_a_test_without_an_end_is_told(self):
        for path, text in (("a_test.go", "func TestA(t *testing.T)"), ("a.rs", "#[test]\nfn a() {"), ("a.js", 'test("a", () => {')):
            self.assertEqual(weaker(path, "", text), [("unread-file", path)])

    def test_a_bracket_too_many_hides_no_test(self):
        self.assertEqual(weaker("a.js", ') test("a", () => {});', ""), [("lost-test", "a")])

    def test_a_function_of_rust_without_a_mark_is_no_test(self):
        self.assertEqual(weaker("a.rs", "#[inline]\nfn a() { assert!(true); }\n", ""), [])

    def test_a_function_named_test_in_a_program_is_none(self):
        self.assertEqual(weaker("src/link.py", "def test_link(): assert 1\n", ""), [])
        self.assertEqual(weaker("link.go", "func TestLink(t *testing.T) { t.Fatal() }\n", ""), [])

    def test_a_function_that_compares_for_a_test_counts(self):
        before = "def test_a(): assert 1\n"
        after = "def right(): assert 1\ndef twice(): right()\ndef test_a(): twice()\n"
        self.assertEqual(weaker("test_a.py", before, after), [])

    def test_a_file_that_is_no_code_is_told(self):
        self.assertEqual(weaker("test_a.py", "", "def test_a(:\n"), [("unread-file", "test_a.py")])
        self.assertEqual(weaker("src/a.py", "", "def a(:\n"), [("unread-file", "src/a.py")])

    def test_a_file_of_no_interest_is_not_read(self):
        self.assertEqual(weaker("a.md", "", "# noqa\n"), [])
        self.assertEqual(weaker("a.yml", "", "continue-on-error: true\n"), [])


class Pairs(unittest.TestCase):
    """Which test of before is which test of now."""

    def test_two_tests_with_one_name_are_two(self):
        one = "class {}:\n    def test_a(self): assert {}\n"
        both = one.format("A", 1) + one.format("B", 2)
        self.assertEqual(weaker("test_a.py", both, one.format("A", 1)), [("lost-test", "test_a")])

    def test_one_new_test_replaces_only_one_of_two_twins(self):
        old = "def test_a(): assert add(1, 2) == 3\ndef test_b(): assert add(1, 2) == 3\n"
        found = weaker("test_a.py", old, "def test_c(): assert add(1, 2) == 3\n")
        self.assertEqual([rule for rule, _ in found], ["lost-test", "renamed-test"])

    def test_a_test_that_never_compared_anything_is_no_finding(self):
        self.assertEqual(weaker("test_a.py", "def test_a(): start()\n", "def test_a(): begin()\n"), [])

    def test_a_test_with_other_words_is_another_one(self):
        after = "def test_b():\n    with open('a') as b:\n        assert b.read() == 'c'\n"
        self.assertEqual(weaker("test_a.py", "def test_a(): assert add(1, 2) == 3\n", after), [("lost-test", "test_a")])

    def test_a_renamed_test_that_is_skipped_is_named(self):
        before = "def test_a(): assert add(1, 2) == 3\n"
        after = "@pytest.mark.skip\ndef test_b(): assert add(1, 2) == 3\n"
        self.assertEqual(weaker("test_a.py", before, after), [("renamed-test", "test_a"), ("skipped-test", "test_b")])


if __name__ == "__main__":
    unittest.main()
