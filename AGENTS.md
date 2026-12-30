# nulskip: instructions for agents

nulskip compares two commits and names what got weaker: tests that are gone, skipped or emptied, and checks that were told to be quiet. Its value is that it misses little and never guesses: a file that it cannot read is a finding.

This repository follows `sebastienrousseau/standards` (`AGENTS.md`, `REPO-STANDARD.md`).

- **Standard library only.** No package at run time, in tests or in the build. Ruff and Atheris are the only tools around it.
- **Never run what is read.** Files come from strangers.
- **No configuration file.** The only way to allow a finding is a reason in a commit message.
- **A new rule** needs a test for the finding, one for the same thing in a string or comment, and one for a state that did not change.
- **Branch:** `feat/v<next-version>`. `main` takes one pull request for each release.
- **Check a change** with `make check`.

Leave alone: `LICENSES/`, `scripts/check_names.py` (a copy from the standards) and `fuzz/corpus/`, which only grows.
