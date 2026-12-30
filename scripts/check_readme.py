#!/usr/bin/env python3
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Fail unless README.md has every section in order, no open placeholder, and links that lead somewhere."""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECTIONS = [
    "Contents", "Install", "Requirements", "Quick Start", "The nulskip ecosystem", "Capabilities at a glance", "Ecosystem comparison",
    "Benchmarks", "Features", "Configuration", "Examples", "When not to use nulskip", "Development", "Security", "Documentation",
    "Stability guarantees", "License",
]


def faults(root: Path) -> list[str]:
    """What is wrong with the README in this folder."""
    text = (root / "README.md").read_text(encoding="utf-8")
    found = [] if re.findall(r"(?m)^## (.+)$", text) == SECTIONS else ["the sections are not those of the standard, in its order"]
    found += [f"open placeholder {one}" for one in re.findall(r"\{\{[A-Z_]+\}\}", text)]
    links = {link for link in re.findall(r"\]\(([^)#:]+)\)", text) if not (root / link).exists()}
    return found + [f"{link} is not there" for link in sorted(links)]


def main() -> int:
    """Print every fault."""
    found = faults(ROOT)
    for one in found:
        print(f"README.md: {one}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
