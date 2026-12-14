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

Applies the four proposals of the retro. The first one closes a case in which the guard let a call through.

## What was done

- `.claude/hooks/usage_guard.py` waits at most 40 seconds for another session's question and at most 40 for its own.
  Before, calls that queued behind a hanging question outlasted the hook's 90 seconds, and such a call goes through.
- The reviewer, the tester and the `finish` skill are changed as the retro proposed.

## Evidence

- `evidence/waiting-test-before.txt`: five calls at once behind a hanging question; the last waits too long.
- `evidence/tests-after.txt`: all 16 tests pass.

## Decisions and open points

- The retro was written before this build and is not repeated.
