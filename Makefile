.PHONY: check test coverage lint bench fuzz-seeds

# Everything that CI runs, but for the proof, which needs Lean.
check: lint coverage

lint:
	@ruff check .
	@python3 scripts/check_names.py
	@python3 scripts/check_readme.py

# Runs every test, and fails when a line of the program is reached by none.
coverage:
	@python3 scripts/coverage.py 100

test:
	@PYTHONPATH=src python3 -m unittest discover -s tests

# How long one comparison takes: make bench BASE=v0.0.1 IN=/path/to/a/repository
IN ?= .
bench:
	@python3 scripts/bench.py "$(IN)" "$(BASE)"
