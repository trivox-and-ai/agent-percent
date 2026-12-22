---
ticket: AP-67
stage: compliance-plan
role: compliance
result: clear
commit: fe99d7b81ddb9fca3dead46f9f846eb574f87134
model: sonnet
tokens_out: total 29087
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The plan only tightens a guard; nothing private or unlicensed gets out. The one loosening it touches (three general
IPv6 ranges in the worker script) is held back behind a new request, as the ticket asks.
Conditions for the build are under "Decisions and open points".

## What was done

Read the ticket, `runs/AP-67/01-plan.md`, the answered request of 2026-12-18 and the decision of 2026-12-21 on the worker
script. Ran `python3 tools/check_private.py files` on the clone: no finding (it warned that the private list is absent in this
clone, so names were not checked; that is not a gap in the plan).

1. What the design touches: the address pattern of the privacy check and its tests, one test-data line in
   `services/runner/test_show.py`, new records and a decision. No personal data, credential or outside data is read or stored.
2. Where it ends up: files and the history only; the plan writes no refused value (it uses a placeholder notation), no log,
   site, stream or outside company is added. No licence or platform terms are involved; no money is spent.
3. Less: no new file, no policy file, no new exception for a file, line or folder. The allowance is a constant network in
   the check, bound to two-colon matches, so nothing refused today passes afterwards.
4. Failure: the check keeps failing closed. The plan names the one fail-open case, a clone with older installed hooks, and
   says CI (`files`, `commits`) covers it and the main checkout needs `install` after the merge.

## Evidence

- Plan sections "The rule", "Every way the check runs" (all modes, plus the Claude hook), "What the repository holds today"
  and "Cases": every refusal row has a broken version and is also run against the old pattern; every pass row too.
- The existing answer covers eight values and says no ninth without the maintainer; three general IPv6 ranges are more than that,
  so the plan correctly does not assume cover.
- `git diff` for the plan commit touches only `runs/AP-67/`.

## Decisions and open points

Conditions (not blocks, since they are already in the plan):
1. The request `admin/requests/2026-12-22-worker-script-ipv6-ranges.md` must be filed, name the ranges in words and pieces
   only, and AP-67 gets `blocked_by` it. Nothing is added to `EXCEPTED` before the maintainer answers. I agree with the plan's
   reading that the earlier answer does not cover them. The maintainer decides.
2. Step 1 of the commit order (rewrite of the `test_show.py` example) may go ahead alone; the check change may not be merged
   without the answer, because `files` would refuse the script.
3. The second look must read the script's changed lines whole for personal details, as the decision of 2026-12-21 requires.
4. Rewritten test data must still be joined at run time and not appear plainly in any file, commit message or record.

Notes: allowing `::/3` for two-colon matches is a sound named good set; open point 2 (first eighth) is fine.

## Workflow observations

The check's own pattern forbids quoting examples in the ticket and plan, so placeholders are needed; the plan handled it well.
