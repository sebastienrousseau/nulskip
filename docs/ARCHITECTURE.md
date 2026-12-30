<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# How nulskip works

**The data.** A state of the repository is a set of `Facts`: tests, silencers, and files that could not be read. A test holds its language, name, place, whether and why it does not run, how often it compares, and its words. nulskip keeps the facts of two states in memory while it compares them, and nothing after that.

```mermaid
flowchart LR
    git["git.py: files that changed"] --> read["read.py: choose a reader"]
    read --> python["python.py: syntax tree"]
    read --> braces["braces.py: other languages"]
    read --> silencers["silencers.py: quiet words"]
    python --> compare["compare.py: two states"]
    braces --> compare
    silencers --> compare
    compare --> cli["cli.py: print, exit code"]
```

*Figure 1. The way of a changed file. Terms: a silencer is a comment, attribute or workflow line that tells a check to be quiet.*

- `mask.py` blanks strings and comments in Rust, Go, JavaScript and QML, so that code is only found in code. Every place keeps its number.
- `compare.py` pairs tests by name, then by their words. Two tests are one when 70 % of their words are the same.
- Only files that differ are read, all with one call of Git.
