<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# Threat model

nulskip reads repositories whose authors may want it to say nothing.

| What they can try | What stops it |
| :--- | :--- |
| Code that runs when it is read | nothing is imported or executed; Python is only parsed |
| A module in the repository that replaces one of Python's | the command starts with `python3 -I` |
| A branch name that Git takes for an option | `--end-of-options` stands before it |
| Names with signs that steer a terminal | every sign that cannot be printed is replaced |
| A file that no reader understands | it is a finding, `unread-file` |
| A line that allows a finding | it stands in the history with its reason, and nulskip prints it |

**Not covered.** Whoever can change the workflow can remove nulskip from it; protect the branch and review workflow files. A very large file takes long; CI needs a time limit. A test can be weakened in ways that the rules do not name.
