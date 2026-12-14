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

Fixes the failure the test found: only documents and evidence files count as records now. Reviewer and tester get
clones of their own.

## What was done

- `tools/board.py`: a record is `STATUS.md`, `CHANGELOG.md`, or a document, log or picture in a record folder. This
  settles the test's rows 25, 26 and 61 and the review's first note.
- The tester's setup script had run in the real checkout, made one local commit and reset it. Nothing was pushed and
  branch, settings and board were verified unchanged. The `finish` skill now gives each agent a clone without a
  remote, and the tester's scripts stop on a failed `cd`.
- The maintainer's answers are recorded: the test levels (AP-12) and the LinkedIn link. AP-8 and a request ask for a
  separate GitHub login for the foreman.

## Evidence

- `evidence/records-test-before.txt`: the new test fails on the old rule.
- `evidence/tests-after.txt`: all 23 tests pass.

## Decisions and open points

## Workflow observations

- An instruction to change nothing did not protect the real checkout; a separate clone does.
