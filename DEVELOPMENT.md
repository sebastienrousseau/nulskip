# Development

You need Python 3.12 or later, Git and Ruff (the version in `.github/ruff.txt`).

| Command | What it does |
| :--- | :--- |
| `make check` | all that CI runs, but for the proof |
| `make test` | the tests alone |
| `make coverage` | the tests, and every line that none of them reached |
| `make bench BASE=... IN=...` | the time of one comparison |

The tests that need a repository make one in a temporary folder.

`proofs/Counting.lean` holds the counting rule. CI checks it with Lean, and a test holds the program to the same numbers.

`fuzz/fuzz_read.py` is the fuzz target. An input that once found a fault goes into `fuzz/corpus/`, where the tests replay it.
