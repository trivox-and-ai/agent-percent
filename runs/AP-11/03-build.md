---
ticket: AP-11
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

The five proposals of the retro are applied. The first one changes the closing gate, so this build needs a new review.

## What was done

- `tools/board.py move <KEY> done` refuses a retro with a proposal that has no outcome.
- The `finish` skill, the reviewer agent and ticket AP-3 are changed as the retro proposed.

## Evidence

- `evidence/proposal-test-before.txt`: the new test fails without the check.
- `evidence/proposal-test-after.txt`: all 18 tests pass with it.

## Decisions and open points

- The retro was written before this build, as the `finish` skill now says; it is not repeated.

## Workflow observations

- Token counts of an interactive build are not available to the session that does it.
