---
ticket: AP-13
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

A tester agent joins the reviewer. The board tool closes a ticket only when both agree on the code as it is now, and
the session then merges without asking.

## What was done

- `.claude/agents/tester.md`; the `finish` skill, the reviewer and one line of `RULES.md` are changed to match.
- `tools/board.py`: `move <KEY> done` also needs a passed test and refuses code that changed after a check;
  `ready <KEY>` repeats the checks on the committed branch.

## Evidence

- `evidence/tests-before.txt`: the changed and new tests fail without the checks.
- `evidence/tests-after.txt`: all 22 tests pass with them.

## Decisions and open points

- What counts as a record, and may change after a check, is the `RECORDS` list in `tools/board.py`.
- A branch that takes in a newer `main` with other code needs a new review and test. This costs tokens but is right:
  the combination was never checked.
- The tool cannot prove that different agents wrote the records.
- Two notes of the AP-11 test are fixed here: a record that is not UTF-8 is refused in one line, with a test seen to
  fail first, and `CLAUDE.md` no longer names `STATUS.md` as the place for decisions.
- AP-12, a ticket without a build, travels in this pull request.

## Workflow observations

- The bootstrap builds still have no token count.
