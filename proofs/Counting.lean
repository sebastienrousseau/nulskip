-- SPDX-License-Identifier: MIT OR Apache-2.0
/-!
How nulskip counts the places that tell a check to be quiet.

This is a model of the rule, not of the Python program. `tests/test_scripts.py` holds the program to the
same numbers.
-/

/-- `old` and `new` are how often one silencer stands in the code before and after. -/
def findings (old new : Nat) : Nat := new - old

/-- No finding means that there are no more of them than before. -/
theorem quiet_means_no_more (old new : Nat) (h : findings old new = 0) : new ≤ old := by
  unfold findings at h
  omega

/-- Each one that is new is named. -/
theorem every_new_one_is_named (old new : Nat) (h : old ≤ new) : old + findings old new = new := by
  unfold findings
  omega

/-- A state that is compared with itself has no finding. -/
theorem no_change_no_finding (count : Nat) : findings count count = 0 := by
  unfold findings
  omega

/-- What the command returns: 0 when nothing is left to look at, else 1. -/
def answer (left : Nat) : Nat := if left = 0 then 0 else 1

/-- The command succeeds only when nothing is left to look at. -/
theorem success_means_nothing_left (left : Nat) (h : answer left = 0) : left = 0 := by
  unfold answer at h
  split at h
  · assumption
  · omega
