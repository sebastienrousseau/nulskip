<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# Policies

**Python.** nulskip runs on every version of Python from 3.12 on that still gets security repairs. A version is dropped only after that, with a line in the changelog.

**Breaking changes.** The exit codes, the names of the rules and `Nulskip-Allow` are the interface. A change to one of them is announced in the changelog one release before it happens. More findings are no breaking change.

**Packages.** None, neither at run time nor for the tests.
