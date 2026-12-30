#!/usr/bin/env python3
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Time one comparison five times. Use: bench.py REPOSITORY BASE"""

import statistics
import subprocess
import sys
import time
from pathlib import Path

NULSKIP = Path(__file__).resolve().parents[1] / "bin/nulskip"


def main() -> int:
    """Print what was compared, and the middle one of five times."""
    if len(sys.argv) != 3 or not sys.argv[2]:
        sys.exit(__doc__)
    times, last = [], ""
    for _ in range(5):
        start = time.perf_counter()
        done = subprocess.run([sys.executable, "-I", NULSKIP, "--", sys.argv[2]], cwd=sys.argv[1], capture_output=True, text=True, check=False)
        times.append(time.perf_counter() - start)
        if done.returncode == 2:
            sys.exit(done.stderr.strip())
        last = next(line for line in done.stdout.splitlines() if line.startswith("nulskip: "))
    print(f"{last}\nmedian of five: {statistics.median(times):.2f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
