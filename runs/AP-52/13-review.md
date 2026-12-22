---
ticket: AP-52
stage: review
role: reviewer
result: change
commit: 10ef1e65f15c266a3d1cb1d9ee148a01e07ff91a
model: sonnet
tokens_in:
tokens_out: total 37615
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Verdict `change`, one blocking finding: Definition-of-Done item 5 (the replay) rests only on the builder's runs, which I could not repeat without the heavy slot. Items 1 to 4 are covered by tests I ran. CI on the commit: success (run 51127260020, 5m9s).

## Definition of Done

| # | Item | Proof |
|---|---|---|
| 1 | Rule in code, numbers in `services/runner/README.md` | `agent.py` and README diff read. `test_show.py` ran alone: 352 tests, OK (230 s). |
| 2 | Search changes; page says so with the place | `agent.py` emits `stuck`/`unstuck`. `index.html` shows the line as text and rings the place. Unit tests only. I opened no browser. |
| 3 | No repeat of an idea that died the same way | Tests pass. `seen_to_fail_stuck.py` (67 broken versions) is the builder's run and I did not repeat it. |
| 4 | Cost does not grow; a repeat-only run is not started | Same tests. |
| 5 | Replay reaches a new best or a new place within one run of 15 ideas | Unproven. The proof is the builder's on2 run in `09-build.md`. `11-build.md` and `10-plan-decision.md` ruling 1 move condition 9 (two full runs from a fresh seed) to the tester. It needs the heavy slot, so I could not run it. |

## Evidence

- Read the ticket, the diff, `09-build.md`, `11-build.md` and the plan decisions 03, 05, 08 and 10.
- The "What would make me revisit" lists: none came true on the evidence in the records. The tester's two runs are still to come (10, last list). The on4 film refusal is reported there as suspected environment.
- `agent.py` is unchanged between `c8f34e0` and HEAD: `git diff --stat` for `services` shows no change. `11-build.md` says the same.
- Ran `python3 -B services/runner/test_show.py` alone: 352 tests, OK.
- CI: `gh run list --commit 10ef1e6`: CI, success.
- Not started: container, browser, show, `test_deploy_live.py`.
- AP-74 (a new Bug) is in the diff. Its text is outside this ticket, but its live failure is documented.
- Files no DoD item needs: `board/backlog/038-AP-74.md` and the `board/README.md` key bump belong to AP-74. They are harmless.

## Findings

1. **Blocking** — DoD 5, `runs/AP-52/09-build.md`, `11-build.md`. The replay run was made only by the builder, on the heavy slot. I could not repeat it. The item is unproven. A checker with the heavy slot can close it: two full replays from a fresh seed (at most four starts) must equal each other and on2. That is idea 120 `again` 100, `left` 3538, better; idea 121 at order 115, `left` 5303; and `rest` `ideas` 16, `better` 1, `tokens` 0. A replay with any `refused_other` fails.
2. Note — the live deploy suite fails one check ("no leftover"). This is filed as AP-74 and not caused by this ticket.
3. Note — `11-build.md` says two stand-in reader checks have no broken version of their own. They are covered by a second guard, so I leave them.

## Privacy

`python3 tools/check_private.py files`: see the final message.
