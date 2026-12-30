# SPDX-License-Identifier: MIT OR Apache-2.0
"""The words that tell a check to be quiet."""

import unittest

from support import weaker

SILENCERS = {
    "a.py": ["# noqa", "# noqa: E501", "# ruff: noqa: E501", "# type: ignore[arg-type]", "# pragma: no cover", "# pylint: disable=no-member", "# nosec B603"],
    "a.go": ["//nolint:errcheck", "// #nosec G204", "//lint:ignore U1000 later"],
    "a.js": ["// eslint-disable-next-line no-eval", "/* eslint-disable */", "// @ts-ignore", "// @ts-expect-error", "/* c8 ignore next */", "// biome-ignore lint/a: b"],
    "a.ts": ["// @ts-nocheck"],
    "a.qml": ["// qmllint disable unqualified", "// eslint-disable-line"],
    "a.rs": ["#[allow(dead_code)]", "#![allow(clippy::all)]", "#[expect(unused, reason = \"b\")]", "#[cfg_attr(test, allow(unused))]"],
    "a.sh": ["# shellcheck disable=SC2086"],
    ".github/workflows/a.yml": ["    continue-on-error: true", "    continue-on-error: ${{ matrix.a }}", "    run: make test || true", "    if: false"],
}


class Silencers(unittest.TestCase):
    """Each is named when it comes, and only then."""

    def test_a_new_silencer_is_named(self):
        for path, lines in SILENCERS.items():
            for line in lines:
                with self.subTest(line):
                    self.assertEqual([rule for rule, _ in weaker(path, "\n", line + "\n")], ["silenced-check"])

    def test_a_silencer_that_was_there_is_no_finding(self):
        for path, lines in SILENCERS.items():
            text = "\n".join(lines) + "\n"
            self.assertEqual(weaker(path, text, "\n" + text), [])

    def test_a_silencer_that_goes_away_is_no_finding(self):
        for path, lines in SILENCERS.items():
            self.assertEqual(weaker(path, "\n".join(lines) + "\n", "\n"), [])

    def test_a_second_one_like_the_first_is_named(self):
        self.assertEqual(weaker("a.py", "a = 1  # noqa\n", "a = 1  # noqa\nb = 1  # noqa\n"), [("silenced-check", "noqa")])

    def test_a_silencer_in_a_string_is_none(self):
        for path, text in (("a.py", "a = '# noqa'\n"), ("a.go", 'var a = "//nolint"\n'), ("a.js", "a = '// @ts-ignore';\n"), ("a.rs", 'const A: &str = "#[allow(b)]";\n')):
            self.assertEqual(weaker(path, "", text), [], path)

    def test_a_workflow_that_only_speaks_of_it_is_no_finding(self):
        path = ".github/workflows/a.yml"
        self.assertEqual(weaker(path, "", "# continue-on-error: true\nrun: a # || true\ncontinue-on-error: false\n"), [])


if __name__ == "__main__":
    unittest.main()
