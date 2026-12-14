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

A hook stops every session in this repository, and the agents it started, at 80% of the 5-hour or the weekly limit.
The open fixes from the retros of AP-13 and AP-15 are applied too.

## What was done

- `.claude/hooks/usage_guard.py` runs before every tool call. It remembers the last answer for five minutes, for all
  sessions together, and asks with one call of the smallest model when that is too old or a window was reset.
- `tools/board.py` refuses to close a ticket whose Definition of Done differs from the one that was checked.
- The agents, the `finish` skill and the retro's rule for opening tickets are changed as the retros and the
  maintainer asked.

## Evidence

- `evidence/tests-before.txt`, `evidence/tests-after.txt`: the guard's tests with its denials switched off, and on.
- `evidence/live-stop.txt`: a real session denied at its first call with the threshold at 5%, and a real session whose
  agent was denied in the middle of its work when simulated usage went from 50% to 81%.
- `evidence/board-test-before.txt`, `evidence/board-test-after.txt`: the changed gate.

## Decisions and open points

- Cost: one question takes about two seconds and was billed at 0.0006 USD in API prices when first measured. At most
  twelve an hour while work goes on, none while it is paused. A call in between costs 0.04 seconds.
- The limits the guard does not cover are named in its own file.
- A session started by hand does not wake up after the reset; it goes on at its next message. Waking up stages is the
  foreman's work (AP-9).
- The decision on the operational agent, its milestone in AP-5 and a new ranking travel in this pull request.

## Workflow observations

- The first plan, to watch the output of a running stage, would not have worked: usage is reported once per run.
  Measuring took one small run.
