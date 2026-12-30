<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# Comparison

**A coverage limit** fails when fewer lines run. A lost test goes unseen when another test runs the same lines, and a test without comparisons still runs them.

**Mutation testing** changes the code and looks whether a test fails, so it finds weak tests of every kind. It runs the tests many times, which takes minutes to hours, and it does not look at silenced linters.

**Linters** can forbid a silencer without a reason, or one that is no longer needed. They look at one state and do not know what a change added.

**Skylos** ([duriantaco/skylos](https://github.com/duriantaco/skylos), Apache-2.0) names deleted and skipped tests and tests without asserts in its done gate, among many other checks. The idea of nulskip comes from there; no code does. nulskip does this one thing, without packages, and also reads QML. The two were not measured against each other.
