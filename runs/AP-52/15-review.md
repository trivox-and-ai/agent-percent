---
ticket: AP-52
stage: review
role: reviewer
result: merge
commit: 0854bbd67b3946f6537243501b0e0753142c4ab4
model: sonnet
tokens_in:
tokens_out: total 36921
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Merge, no blocking finding. The one blocking point of `13-review.md` (DoD 5 rested on the builder's run) is closed by the
tester's independent replays in `14-test.md`: three full runs equal each other and the builder's on2. Since the code
commit 10ef1e6 only run records were added, so those runs still hold for the code.

## What was done

Read the ticket, the diff on `base`, `11-build.md`, `13-review.md`, `14-test.md` and the revisit list of
`10-plan-decision.md`. Ran the unit suite once. Started no container, browser or show.

## Definition of Done

| # | Item | Proof |
|---|---|---|
| 1 | Rule in code, numbers in README | `agent.py` and `services/runner/README.md` diffs; `test_show.py` 352 tests OK (my run, 260 s); tester case 3 |
| 2 | Search changes, page says so with the place | `stuck`/`unstuck` events, `index.html` line, `Page` tests under node (in the 352); tester case 1 |
| 3 | No repeat of a same-place same-way death | tests in the suite; tester's `seen_to_fail_stuck.py`: 67 of 67 fail for their reason (not repeated by me) |
| 4 | Cost does not grow, repeat-only run not started | same tests; replays show 0 tokens, ideas 122 to 135 given up as repeats |
| 5 | Replay: new best or new place in one run of 15 ideas | tester (not the builder) ran a1, a2, b1: idea 120 `again` new best, idea 121 new place, `rest` 16 ideas, 1 better; broken run (rotation off): 15 ideas, none better. `git diff --stat 10ef1e6 HEAD` shows only 3 run records, so code is the one exercised. Same machine class and heavy slot held by the tester, whose record names the commands. |

## Evidence

- Revisit list of `10-plan-decision.md`: tester's runs equal each other and on2; no `refused_other`; no film refusal; no
  `agent.py` change for condition 23; fixture is ideas 60 to 119. None came true.
- CI on 10ef1e65f15c266a3d1cb1d9ee148a01e07ff91a: run 51127260020, success. The checked commit adds only run records.
- `git diff --stat 10ef1e6 HEAD`: 3 files, all under `runs/AP-52/`.
- The branch carries one merge of `origin/main` (10ef1e6) made after the privacy-check widening; CI is green, so it is
  allowed under rule 5. The coordinator's comment on replaying without the earlier merge is met.
- `python3 -B services/runner/test_show.py`: 352 tests, OK. Clean tree before.
- Broke nothing new: I did not repeat the replays (no heavy slot); they rest on the tester's three equal runs.
- Files no DoD item needs: `board/backlog/038-AP-74.md` and the `board/README.md` key bump (AP-74, a live-deploy check
  failure found by this work; harmless).

## Findings

1. Note: AP-74 is filed inside this diff; it is outside the ticket's scope.
2. Note: `tools/check_private.py files` printed only a warning that the private list is missing on this machine, so names
   are not checked here. It refused no input.
3. Note: the tester's suggestion that README say `--rotation-off` must be started from another clone is worth a line later.

## Decisions and open points

DoD 5's new best is an `again` re-measure under AP-55's measure plus a new place; the tester flagged this and I accept it
as the item's "new best or new place".
