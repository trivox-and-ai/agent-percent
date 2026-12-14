---
ticket: AP-17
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

Fixes the failure the test found: an agent's command can no longer switch the guard off for a session it starts.

## What was done

- `.claude/hooks/usage_guard.py` denies a command that names one of its switches, and its file names what is left: a
  switch hidden in a script, or a session started without the project's settings.
- Each question for the usage is logged with its cost, which the test found was not recorded (case 42).

## Evidence

- `evidence/switch-off-test-before.txt`: the new tests fail on the first version.
- `evidence/tests-after.txt`: all 14 tests pass.

## Decisions and open points

- The review's first note stands: without its file the guard is skipped, or nobody could restore the file. It ends
  with the merge, when every new branch has the file.
