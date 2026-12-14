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

Decisions are one file each in `docs/decisions/`. The `finish` skill runs a reviewer and a supervisor agent after a
build, and the board tool refuses to close a ticket without both records.

## What was done

- Nine decision files: the eight entries of the old log and the new one about this flow.
- `.claude/agents/reviewer.md`, `.claude/agents/supervisor.md`, `.claude/skills/finish/SKILL.md`, one line in
  `RULES.md`.
- The gate in `tools/board.py move <KEY> done`, with a test.

## Evidence

- `evidence/gate-test-before.txt`: the new test fails without the gate.
- `evidence/gate-test-after.txt`: all 17 tests pass with it.

## Decisions and open points

- The retro runs before the merge, not after it, so that one pull request carries the whole ticket.
- AP-2 was closed before the gate existed; the maintainer approved it directly.
- The gate checks that the records exist and what they say. It cannot prove that a different agent wrote them.

## Workflow observations
