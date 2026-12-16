---
ticket: AP-48
stage: review
role: reviewer
result: merge
commit: a58287d2527385cbb91a7367e5874d312627a0a5
model: sonnet
tokens_in:
tokens_out: total 31914
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Merge. Both Definition-of-Done items are proven by tests I ran, and the tests were seen to fail. No blocking finding.

## Definition of Done

1. `monitor.py` writes `alarms-public.json` through `<name>.tmp` and a rename; a test stops the write half-way; it was seen to fail against the write in place. Proven. `write_whole` is used in `round`. `Whole` tests pass (72 monitor tests OK). Mutation "alarms-public.json written in place" is caught by two tests. My own reader loop on a scratch folder: 0 torn reads of 708 on the branch, 2499 torn of 2811 on `main`'s writer.
2. Other files read by another program: `state.json`, outbox texts and filed requests go through `write_whole`. The build record's table says why for the rest (appends, hold markers, logs, lock). Proven by the diff and by the mutations for each call site.

## Evidence

- Ran `infra/monitor/test_monitor.py`: 72 OK. Ran `services/runner/test_show.py`: 116 OK.
- Ran `nice infra/monitor/seen_to_fail.py` to the end: "76 mutations, 0 not caught", including the ten AP-48 ones.
- Wrote my own threaded reader loop (scratch folder only, no real home or show): branch 0 torn, base 2499 torn.
- Read the diff for stray changes: the ticket move, docs/monitoring.md paragraph, monitor.py, tests and mutations. All needed by the items. No secrets or private paths.
- Not run: a real crash or power loss, the live server (build record says so too).

## Findings

None blocking. Note: `cap()` deletes `*.tmp` only over its cap, which the build record already says; a killed state-folder write is cleaned by the next write.
