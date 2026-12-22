---
ticket: AP-52
stage: test
role: tester
result: pass
commit: 10ef1e65f15c266a3d1cb1d9ee148a01e07ff91a
model: sonnet
tokens_out: total 90407
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Pass. 352 unit tests ran with none skipped (`node` v22.23.3 present) and 67 of 67 broken versions failed for their own
reason. Three full replays on the change (a1, a2, b1) are identical to each other and to the builder's on2: idea 120
`again` 100 is a new best (`left` 3538, `USED` band), idea 121 a new place, `rest` `done`, 16 ideas, 1 better, 0
tokens, no `refused_other`. The broken replay (rotation off) gave 15 ideas, no better attempt and no new place.
CI on this commit: success. Conditions 9, 10, 11, 12, 24 and 25 are closed by cases 6 to 12 below.

## What was done

Read the ticket, the diff on `base`, and conditions 8 to 13 and 23 to 26 of `03`, `05`, `08` and `10-plan-decision.md`.
No earlier test record exists. Cases were written from the Definition of Done and those conditions, then run in copies
of the tester's clone only. The heavy slot was held (the caller said so): one replay at a time, test show
`LAB_NAME=agent-percent-lab-tst52` on port 8152, started by a script with `show start`, then `show think 15` with the
stand-in first on `PATH` for that command only, then `show stop`. After each run the copy was deleted and only its
jsonl/json/text results kept. The public lab container (`agent-percent-lab`, id and start time) was read-only inspected
before and after all runs: unchanged. `docker ps --all --filter name=agent-percent-lab-tst52` printed nothing after
every run. The guard's switch variables were not named in any command. The image was in the cache (the `lab-tree`
label of `HEAD:services/runner/lab` matched an image), so nothing was downloaded. The live show's results and the show's
checkout were not read. No outside service was called.

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | `python3 -B services/runner/test_show.py` (whole suite, own clone; `node` present so the `Page` class ran) | all OK, no skips (DoD 1 to 4 checks, page line, bad shapes) | 352 tests, OK, 3m33 |
| 2 | `python3 -B services/runner/seen_to_fail_stuck.py` (broken versions: rule, repeats, cost, page, stand-in, bad-shape readers) | every broken version fails its own test | "67 of 67 broken versions fail for their own reason", exit 0, 0 "NOT CAUGHT" |
| 3 | DoD 1 by reading: README states the rule and numbers | `STUCK_IDEAS` 10, `WALL_IDEAS` 5, `WALL_RADIUS` 256, modes, cost fields written in `services/runner/README.md` | present in the diff, and the unit tests of case 1 tie the numbers to the code |
| 4 | Replay a1: fresh copy, `replay_fixture.py seed` (60 ideas), `show start`, `show think 15` with stand-in | `rest` `done`, stand-in thoughts above 0, no `refused_other` | `stuck` mode `again`, `unstuck`; idea 120 `again` 100, better, `left` 3538 (`<=49999`, `USED` band), died at order 134, 103 units from the wall; idea 121 died at order 115, 831 units from the wall, `left` 5303, new place, not better; ideas 122 to 135 given up as repeats; `rest` done, ideas 16, better 1, tokens 0, uncounted 0; stand-in counts `{"thoughts": 58, "ideas": 43}`, no refusal of any kind |
| 5 | Replay a2: a second fresh copy, same commands | same as a1 (condition 9) | identical: `diff` of the two reports and counts empty; idea fields (end, `again`, mode, `left`, better, tokens), the order and kinds of the story's `start`, `stuck`, `unstuck`, `question` and `rest` events, and the `rest` event all equal |
| 6 | Replay b1: a third run on the change (it was meant to be the broken run; my script called the broken-version script from the copy, which refused "only in a clone of its own", so nothing was changed) | same as a1 | identical to a1 (report diff empty) |
| 7 | Condition 9: are a1 and a2 equal to the builder's on2? | idea 120 `again` 100 better `left` 3538; 121 order 115, 831 units, `left` 5303, not better; 122 to 135 repeats; `rest` ideas 16, better 1, tokens 0 | yes, every value as listed; `agent.py` unchanged since the build, so on2 stays the reference |
| 8 | Guard stops: any `rest` with `why` `tokens` in a1, a2, b1 | none, or "not run" | none in three runs; 0 starts were stopped, 0 film refusals; `refused_guard`/`refused_other` absent from the counts, so condition 24's fail rule did not trigger |
| 9 | Broken replay c1 (condition 11): `seen_to_fail_stuck.py --rotation-off <copy>` on a fresh copy, then the same replay | 15 ideas, no better attempt, no new place, DoD 5 fails | "rotation off in agent.py"; 15 ideas (120 to 134), all given up as repeats, no attempt flown; `rest` done, ideas 15, better 0, new_places 0, tokens 0; no `stuck` event; stand-in thoughts 60. The broken version fails DoD 5 |
| 10 | Container check after each `show stop` (condition 12), and the public lab before and after | nothing left; public lab unchanged | `docker ps --all` for the test name printed nothing after a1, a2, b1, c1; public lab id and start time identical before and after |
| 11 | Own extra: `replay_fixture.py seed` run twice in one clone | second refuses, no overwrite | exit 1, "results is there already" |
| 12 | Own extra: `report` on a folder holding undecodable bytes, a list line, `number` as text, `story.jsonl` as a list, counts not JSON; on a missing folder; unknown mode | no crash, no wait, said as missing or skipped | exit 0 with "2 unreadable lines and 1 ideas of another shape skipped" and "counted as missing"; unknown mode prints usage, exit 2 |
| 13 | Own extra: stand-in with answers as a pipe, a link to nowhere and a folder; the guard's exact question; a plain `-p hello` call (10 s limit) | exit 1, no wait, no crash; guard question counted `refused_guard`, other `refused_other` (condition 24) | all three exit 1 at once; counts `{"unanswered": 3, "refused_guard": 1, "refused_other": 1}` |
| 14 | Definition of Done 5 on the replay: new best or new place within one run of 15 ideas, and the record says which | stated | new best at idea 120 (a re-measured attempt by `again`, under AP-55's measure; under the old measure it was not better) and a new place at idea 121 |

CI on commit 10ef1e65f15c266a3d1cb1d9ee148a01e07ff91a: success.

Not run: the live read against the show's checkout (condition 15 is the developer's step and the decision says the tester
does not run it). No browser was needed: the page line is proved through the `Page` harness under `node` (case 1).

## Decisions and open points

- Condition 9 is met: two full runs from fresh seeds, equal to each other (and a third), and to on2.
- The fixture is ideas 60 to 119, a recorded stuck history of the same shape, as condition 25 asks; this record does not
  call it runs 4 to 7.
- DoD 5's new best is `again` plus AP-55's measure on a re-flown earlier attempt (case 14); the reviewer should keep that
  in view.
- Lasting scratch files were deleted by the tester when done.

## Workflow observations

- `seen_to_fail_stuck.py --rotation-off <clone>` refuses to run when started from the same clone it is asked to change,
  so a replay script has to call it from another clone; the README or the decision could say this in one line.
- A replay run takes about 7 to 8 minutes and needs a tool call every 4 minutes to keep the usage guard's cache fresh;
  the test suite plus broken-version script take about 6.5 minutes in all.
