---
ticket: AP-14
stage: build
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Closes the failure of `20-test.md` and the kind it belongs to. The hook now lists the git commands that pass, where it
used to list the forms that do not. The maintainer asked for this fix and for one more round after the third.

## What was done

**The kind of fault.** Four test rounds failed on four different details with one cause: a check that lists bad forms
of an open-ended input, the shell and git's settings. Each fix added the form that was found, and the next fresh
tester found another.

- `.claude/hooks/private_data.py`: only commands in `GIT_COMMANDS` pass. A git alias is therefore denied when it is
  used, wherever it was set. Commands that send without the hook for a push, such as `send-pack`, are not in the list.
- No command may name a variable that gives git other settings, hooks or programs, whether set in front of git, with
  `export`, or before a `;`. `HOME` may not be set, as git looks for its settings there.
- A command that `rebase`, `bisect` or `submodule` runs is checked like any other.
- The hook's limits now also name a clone that has no hooks.

**So that it does not happen again.**

- The `finish` skill: the plan of a guard says what it must stop, what it does not and what covers that; it allows the
  known good. After a failure the kind of fault is fixed, not the case, and a second failure of a kind changes the design.
- The tester looks for others of the same kind when a case fails.

No check was loosened.

## Evidence

- `evidence/git-class-tests-before.txt`: 22 new cases fail on the version before.
- `evidence/git-class-more.txt`: others of the kind that were tried after the first fix; those still open were closed.
- `evidence/git-class-tests-after.txt`: all tests pass.

## Decisions and open points

- Agents that need another `HOME` or other git settings for a test put the commands in a script file.
- The notes of `20-test.md` stay notes.
- The retro was written before this build and is not repeated.
