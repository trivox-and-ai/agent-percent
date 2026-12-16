---
ticket: AP-40
stage: review
role: reviewer
result: merge
commit: 3185a0ad4c6a6bed536e3e44ee390d378101f49b
model: claude-sonnet-5-5
tokens_out: total 31960
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The process change applies the three proposals of `retro.md` as written, and tightens only. AP-45 is a checkable Bug
a stranger can read. No blocking finding. Commit reviewed: see the `commit:` line (3185a0ad4c6a6bed536e3e44ee390d378101f49b).

## What was done

Read `git diff base...HEAD` outside `runs/`, the retro, `board/backlog/033-AP-45.md`, and the AP-43 records it cites.

## Definition of Done (the three proposals)

| Proposal | Proof |
|---|---|
| 1. `finish/SKILL.md` limit sentence | Present after the refusal-check sentence, same meaning as the retro. It says "input the code did not write itself" where the retro says "what the code did not write itself"; the rewording is clearer and does not change the rule. Adds a duty; removes none. |
| 2. `seen_to_fail.py` docstring and `infra/monitor/README.md` | Both now say several minutes, longer than the 120 s limit, run in the background. The README line sits in the opening paragraph, where the retro asked for line 3; a harmless difference. |
| 3. `pm.md` description | Text matches the retro word for word. |

AP-45: the Bug has version, steps, expected and actual per row, a DoD with three checkable items, and a pointer to
the four AP-43 records. I traced the rows to the records: 99:99:99 (`11-test.md` case 16), "1 outages" (`10-review.md`
line 34, and `infra/prod-server/downtime` line 29), clock step, unreadable file, skipped names, CRLF, letter case, the two
weak tests (`14-test.md` lines 75-81), the best attempt moving (`07-test.md` line 64). `python3 tools/board.py validate`
passes (45 tickets). The README's "Next free key" is AP-46, which fits.

Loosening: none. Proposal 1 adds a plan duty, 2 and 3 are wording; no guard, rule or gate is relaxed.

## Evidence

- `git diff base...HEAD --stat -- . ':!runs'`: six files, all needed (the three proposals, AP-45, the key counter).
- `board.py validate`: valid.
- grep of the AP-43 records for each AP-45 row: all found.
- Not run: `seen_to_fail.py` and the monitor tests (only a docstring and README text changed in them).
- Step 3: no code path changed, so nothing to break; I looked for private paths and personal data in the added text: none.

## Findings

Notes:
- `board/backlog/033-AP-45.md`, "1 outages" row: the `downtime` script already prints the singular for the still-down
  message only; the row is correct for the normal message. No action.
- `infra/monitor/seen_to_fail.py` line 4 is now over the usual line width; cosmetic.

Blocking: none.

## Decisions and open points

None.

## Workflow observations

None.
