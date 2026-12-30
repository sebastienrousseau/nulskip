# SPDX-License-Identifier: MIT OR Apache-2.0
"""The seeds of the fuzzer, and random changes of them."""

import random
import sys
import time
import unittest
from pathlib import Path

from support import weaker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "fuzz"))

from fuzz_read import check


class Seeds(unittest.TestCase):
    """What the fuzzer checks holds here too."""

    def test_every_seed_is_read(self):
        for seed in sorted((ROOT / "fuzz/corpus").iterdir()):
            with self.subTest(seed.name):
                check(seed.read_bytes())

    def test_a_damaged_seed_is_read_or_refused(self):
        chance = random.Random(1)
        seeds = [seed.read_bytes() for seed in sorted((ROOT / "fuzz/corpus").iterdir())]
        signs = b"#[](){}\"'`/*\\\n skiptest"
        for _ in range(3000):
            data = bytearray(chance.choice(seeds))
            for _ in range(chance.randint(1, 6)):
                place = chance.randrange(1, len(data))
                data[place : place + chance.randint(0, 3)] = bytes(chance.choices(signs, k=chance.randint(0, 3)))
            with self.subTest(bytes(data)):
                check(bytes(data))

    def test_a_file_made_to_be_slow_is_read_in_time(self):
        for path, text in (
            ("a.rs", "#[a]" * 20_000), ("a.rs", "/*" * 100_000), ("a.rs", "#[test] fn a(" * 5_000),
            ("a.js", "(/" * 50_000), ("a.js", "{" + " " * 200_000), ("a.js", "test(" * 10_000), ("a.js", "`" * 100_001),
            ("a_test.go", "func TestA(\n" * 3_000), ("a.sh", "#" * 200_000), (".github/a.yml", "|| " * 60_000),
        ):
            with self.subTest(text[:12]):
                start = time.monotonic()
                weaker(path, "", text)
                self.assertLess(time.monotonic() - start, 5)
