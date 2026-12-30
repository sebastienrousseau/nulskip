<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

<p align="center">
  <img src="https://cloudcdn.pro/nulskip/v1/logos/nulskip.svg" alt="nulskip logo" width="128" />
</p>

<h1 align="center">nulskip</h1>

<p align="center">
  Names every test that a change lost, skipped or emptied, and every check that it told to be quiet.
</p>

<p align="center">
  <a href="https://github.com/sebastienrousseau/nulskip/actions"><img src="https://img.shields.io/github/actions/workflow/status/sebastienrousseau/nulskip/ci.yml?style=for-the-badge&logo=github" alt="Build" height="28" /></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/sebastienrousseau/nulskip"><img src="https://img.shields.io/ossf-scorecard/github.com/sebastienrousseau/nulskip?style=for-the-badge&label=OpenSSF%20Scorecard&logo=openssf" alt="OpenSSF Scorecard" height="28" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-blue.svg?style=for-the-badge" alt="License: MIT OR Apache-2.0" height="28" /></a>
  <a href="docs/POLICIES.md"><img src="https://img.shields.io/badge/python-3.12%2B-93450a.svg?style=for-the-badge&logo=python" alt="Python 3.12 or later" height="28" /></a>
</p>

---

## Contents

**Getting started**

- [Install](#install): a clone, or one line in GitHub Actions
- [Requirements](#requirements): Python, Git, platforms
- [Quick Start](#quick-start): compare your work with the main branch

**The nulskip ecosystem**

- [The nulskip ecosystem](#the-nulskip-ecosystem): one repository

**Reference**

- [Capabilities at a glance](#capabilities-at-a-glance): what it finds, in which languages
- [Ecosystem comparison](#ecosystem-comparison): short matrix; the reasons are in [`docs/COMPARISON.md`](docs/COMPARISON.md)
- [Benchmarks](#benchmarks): two real repositories; the method is in [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)
- [Features](#features): the rules
- [Configuration](#configuration): how to allow a finding
- [Examples](#examples): a pull request, a night of work

**Operational**

- [When not to use nulskip](#when-not-to-use-nulskip): limits
- [Development](#development): make targets, fuzzing, CI
- [Security](#security): what it does with files of strangers
- [Documentation](#documentation): all documents
- [Stability guarantees](#stability-guarantees): versions and exit codes
- [License](#license)

---

## Install

Nothing has to be installed beside Python and Git. Clone it and start it from its folder:

```sh
git clone https://github.com/sebastienrousseau/nulskip.git
nulskip/bin/nulskip --version
```

In GitHub Actions, fetch the whole history, then add one step. Pin it to the commit of a release:

```yaml
- uses: actions/checkout@v7
  with:
    fetch-depth: 0
- uses: sebastienrousseau/nulskip@v0.0.1
```

nulskip is not on PyPI.

---

## Requirements

- Python 3.12 or later. CI runs 3.12, 3.13 and 3.14 on Linux and macOS. Windows is not tested.
- Git, and the history back to where the work began.
- No other package.

---

## Quick Start

```sh
cd your-repository
/path/to/nulskip/bin/nulskip origin/main
```

It compares your last commit with the place where your work left `origin/main`:

```text
lost-test: 1 tests are gone
  tests/test_a.py:2  test_b

nulskip: 1f0c2ab39d..83d91c7e02, 1 changed files read, 1 to look at
To allow one of them, a line in a commit message says why: Nulskip-Allow: lost-test NAME because REASON
```

It ends with 0 when nothing is left to look at, with 1 when something is, and with 2 when it could not compare.

---

## The nulskip ecosystem

nulskip is one repository. It has no plugins and no service.

| Component | Purpose | Use case |
| :--- | :--- | :--- |
| `bin/nulskip` | the command | on your computer, before you push |
| `action.yml` | the same command as a GitHub Action | on every pull request |

---

## Capabilities at a glance

| Area | Capability | Status |
| :--- | :--- | :--- |
| Python, Rust, Go, JavaScript, TypeScript, QML | tests that are gone, skipped or emptied | works |
| The same languages and shell scripts | comments and attributes that silence a check | works |
| GitHub workflows | steps that may fail unseen | works |
| Renamed and moved tests | known again by what they say | works |

---

## Ecosystem comparison

Other tools answer other questions. This one only asks what got weaker.

| Tool | A lost test | An emptied test | A new silencer |
| :--- | :---: | :---: | :---: |
| **nulskip** | yes | yes | yes |
| A coverage limit | only if coverage falls | no | no |
| Mutation testing | often | often | no |
| Reading the diff | if you see it | if you see it | if you see it |

See [`docs/COMPARISON.md`](docs/COMPARISON.md) for the reasons, and for Skylos, where the idea comes from.

---

## Benchmarks

The middle one of five runs on 30 December 2026.

| Scenario | Result | Environment |
| :--- | ---: | :--- |
| 33 changed files (Python, shell, workflows) | 0.35 s | Apple M1 Pro, Python 3.12.16 |
| 2,487 changed files (QML, Go, JavaScript) | 1.94 s | Apple M1 Pro, Python 3.12.16 |

See [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) for the method.

---

## Features

| Rule | It means | Stops |
| :--- | :--- | :---: |
| `lost-test` | a test that ran is gone, and no new one says nearly the same | yes |
| `skipped-test` | a test does not run any more, whatever the computer | yes |
| `emptied-test` | a test is there and compares nothing any more | yes |
| `silenced-check` | a comment, an attribute or a workflow tells a check to be quiet | yes |
| `unread-file` | a file could not be read, so nothing is known about it | yes |
| `depending-test` | a new test runs only where the computer allows it | no |
| `renamed-test` | a test has a new name | no |

---

## Configuration

There is no configuration file, because such a file could switch the check off without a word. To allow one finding, write the reason into a commit message:

```text
Nulskip-Allow: lost-test test_b because the file it read is gone
```

The rule and the name have to be those that nulskip printed. Without a reason, the line allows nothing.

---

## Examples

A pull request in GitHub Actions needs no input: the step in [Install](#install) finds the base by itself.

What did an agent do last night, from one commit to another?

```sh
/path/to/nulskip/bin/nulskip 4f2a91c HEAD
```

---

## When not to use nulskip

- It reads code and does not run it. A test that is there, runs and compares the wrong thing is no finding.
- It counts comparisons. A test that keeps one weak comparison out of ten strong ones is no finding.
- It finds a renamed test by its words. If a test is renamed and rewritten at once, it is called lost.
- It does not read Java, C, C++, C#, Ruby or Swift.
- Helpers that compare are followed inside one Python file only.

---

## Development

```sh
make check      # lint, names, README, every test, every line reached
make bench BASE=origin/main IN=/path/to/a/repository
```

The readers take files of strangers, so they are fuzzed with Atheris on ClusterFuzzLite, and the tests replay the seeds. [`DEVELOPMENT.md`](DEVELOPMENT.md) says more.

---

## Security

nulskip starts Git and nothing else, writes no file and opens no connection. It never runs the code that it reads.

Report vulnerabilities according to [`SECURITY.md`](SECURITY.md).

---

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md): the data and the way through the program
- [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md): what a hostile repository can try
- [`docs/COMPARISON.md`](docs/COMPARISON.md) and [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)
- [`docs/POLICIES.md`](docs/POLICIES.md): versions of Python, and what counts as a breaking change
- [`CHANGELOG.md`](CHANGELOG.md), [`CONTRIBUTING.md`](CONTRIBUTING.md), [`GOVERNANCE.md`](GOVERNANCE.md), [`SUPPORT.md`](SUPPORT.md)

---

## Stability guarantees

Versions rise by 0.0.1. The exit codes 0, 1 and 2, the names of the rules and the line `Nulskip-Allow` keep their meaning. A release may find more than the one before it, so pin the version in CI.

---

## License

[MIT](LICENSES/MIT.txt) or [Apache 2.0](LICENSES/Apache-2.0.txt), at your choice.
