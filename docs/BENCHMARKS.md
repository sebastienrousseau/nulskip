<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# Benchmarks

`make bench BASE=<commit> IN=<repository>` runs one comparison five times and prints the middle time, with Python's start.

| Repository | From | To | Changed files read | Middle of five |
| :--- | :--- | :--- | ---: | ---: |
| beonux/beonux-core | `d3ebda3d50` | `86f1d83cec` | 33 | 0.35 s |
| beonux/beonux-shell | `8c6c715f62` | `1e4edae3a3` | 2,487 | 1.94 s |

Measured on 30 December 2026 on an Apple M1 Pro with 16 GB, macOS 27.3 and Python 3.12.16. Other programs were running.
