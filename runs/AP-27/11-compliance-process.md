---
ticket: AP-27
stage: compliance
role: compliance
result: clear
commit: ef8b3ede8ff359be8d7f552a12871a0c5e883bf5
model: sonnet
tokens_out: total 18549
started:
ended:
---

## Summary

Process change from the AP-27 retro: two wording edits in `finish/SKILL.md` and one in `agents/tester.md`.
Nothing private, no new data path, no licence or spend. Clear.

## What was done

Read `git diff base...HEAD` (two files, +7 -4) and ran the private-value check.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: exit 0, no finding. It warned that the private list is missing or empty in this clone, so names and streets were not checked by pattern; I read the diff by eye: no personal data, address, token or secret in it.
- Tightening only: one plan row per case; the tester uses a test show of its own instead of stopping the live service; the tester's pid recipe is a safe form (no `pkill -f`).
- Committed tester evidence files (screenshots) are an existing practice. The new rule makes the tester run alone first. The clear and review stages then see them before merge, which is good for public data.

## Decisions and open points

Note: the new rule lets screenshots and recordings be committed. Those are already checked by the compliance second look of the ticket that makes them. The rule does not weaken that.

## Workflow observations

None.
