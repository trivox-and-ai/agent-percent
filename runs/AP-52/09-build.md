---
ticket: AP-52
stage: build
role: developer
result: done
commit: 6daa60e76020ee6edf30f984f7fa8ed7536fb03f
model: opus
tokens_out: total 627494 (274769 first start, 352725 fixture and replays)
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Parts B to D are built, and 45 of 45 broken versions fail for their own reason. Condition 15's committed read matches the
scratch read. **The replay (DoD 5):** on the change, the agent gets out of the fixture's wall at its first idea: `again`
flies idea 100 again, and the merged measure judges it a **new best** (a re-measure, `left` 3538 in the `USED` band,
against 6024). Its next idea ends at a **new place**, 831 units from the wall. The broken replay (rotation off) gives 15
ideas with no better attempt and no new place. **Condition 9 is only partly met**: one full run on the change. Two other
runs were stopped by the usage guard and count as "not run", and a fourth failed to start.

## What was done

Read `.claude/rules/RULES.md`, `CLAUDE.md`, `.claude/skills/finish/SKILL.md`, the ticket with its comments, and
`runs/AP-52/01-plan.md` to `08-plan-decision.md`. Built against conditions 1 to 22 of `05-plan-decision.md`, with
condition 15 as `08-plan-decision.md` words it.

Files:

- `services/runner/agent/agent.py`: the rule (`stop_of`, `find_wall`, `further`, `spell`), the rotation (`next_step`,
  `Agent.situation`, `plan_of`, `refly`, `around`, `base`), the refusal (`Agent.repeat`, `GiveUp`), the run number and
  totals (`run_number`, `totals`, the `rest` event), the `STUCK` block (`stuck_block`, `capped`); `lines()`, `best.json`
  and the lab's answers read only as regular files.
- `services/web/live/index.html`: `<p class="stuck" id="stuck" role="status" hidden>` under `#goals`, the `stuck` and
  `unstuck` events in `take()` (text only), a dashed ring at the wall on the map, one word in the map's key.
- `services/runner/README.md`: the paragraph "When the agent is stuck, and what it does then (AP-52)".
- `services/runner/replay_fixture.py` (new): `live` (condition 15), `fixture` and `seed` (conditions 9 and 13).
- `services/runner/stand_in/claude` (new): the stand-in model of condition 10.
- `services/runner/seen_to_fail_stuck.py` (new): the broken versions (condition 19).
- `services/runner/test_show.py`: classes `Stuck`, `StuckFiles`, `StuckPage`, `ReplayFixture`, `StandInModelProgram`;
  one existing test changed (below).

Second build commit (`6daa60e`): the fixture `runs/AP-52/replay/ideas.jsonl` and `best.json`, the stand-in's answers
`runs/AP-52/replay/answers.jsonl`, the modes `answers` and `report` of `replay_fixture.py`, and the switch
`seen_to_fail_stuck.py --rotation-off <clone>`, which applies the broken replay to a clone of its own (an exact
replacement asserted once). The two new modes read only the committed fixture and a replay's own results, through the
same reader. They have no unit tests of their own; the replay runs below are their use.

**The first stop of this build came from the coordinator's brief, not the plan.** The brief allowed only condition 15's
read outside the worktree. The fixture read of conditions 8 and 13 is in the approved plan. The coordinator then corrected
the brief and allowed that read once, and the replays below followed.

Not touched (condition 2): in `lab/lab.py` `judge`, `far`, `USED`, `CLOSED`, `NO_WAY` and `look`; `ways.py`;
`seen_to_fail_judge.py`; the README's paragraph "How far an attempt got (AP-55)". `git diff --stat` of the build commit
against its parent lists no file under `services/runner/lab/`.

## Evidence

### Condition 15, the committed live read (marked: reads another checkout)

Run once, alone, from this worktree, after the bad-shape tests of `ReplayFixture` passed and before anything heavy, at
2026-12-22T15:15Z:
`python3 -B services/runner/replay_fixture.py live ~/show/agent-percent/services/runner/results/story.jsonl`

```
attempts since 1797936177 : 2
unreadable lines (whole file): 0
keys 2, left <=49999: 2
better true: 2
ids with left 99999: []
latest at: 1797950622.96
exit 0
```

The scratch read of `06-plan.md` (made at 14:53Z) gave the same: 2 attempts, both with two keys and `left` up to 49999,
both `better`, no `id` with `left` 99999, latest at 1797950622.96. No disagreement, and no attempt since. The build goes
on (08, condition 15). Only that one file was opened (`O_RDONLY | O_NOFOLLOW | O_NONBLOCK`, regular file only); nothing
in that checkout was written.

### Conditions, one by one

| # | What it got | Evidence |
|---|---|---|
| 1 | Met before the build (`04-pm.md`, AP-55 merged) | - |
| 2 | Met: none of the AP-55 names or files is in the diff | diff of the build commit |
| 3 | Every number is a named constant with its value in the README: `STUCK_IDEAS`, `WALL_IDEAS`, `WALL_RADIUS`, `CELL`, `MODE_IDEAS`, `REFLIES`, `STEP_BACK`, `STUCK_CAP`, `WAY_CAP`; check 1d reads all nine. The page checks (`StuckPage`) fail, not skip, without `node` (v22.23.3 here) | `Stuck.test_the_readme_states_every_number_of_the_rule_and_the_search`; rows 1d |
| 4 | The re-fly mode is `again`. A re-fly judged better is written to `best.json` and kept as an idea record (`again`: the re-flown idea's number, `tokens` 0, `better` true), then `unstuck` is told | `test_an_attempt_flown_again_that_is_better_becomes_the_best_and_ends_the_spell`; row 2b |
| 5 | Only `died` and `stood` (order N not done) refuse; `ended` (the level was not left) and `finished` never do | rows 5 (three) |
| 6 | A route asking for a longer search than the idea it repeats is flown | row 6 |
| 7 | 4c kept (two prompts at most 1,500 characters longer, for `back` and for `around`), and the block alone at most 600 with 400 wall ideas | rows 4c and 7 |
| 8 | Met: 5 answers stay at the wall, none dropped by the broken run (it flies none of them) | below, "DoD 5" |
| 9 | **Partly met:** each run started from freshly seeded results in a clone of its own, with search off. One full run on the change; the guard stopped two others ("not run"), and a fourth did not start. Their shared first idea is identical in all three | below |
| 11 | Met: the record names what gave the result and its band; the broken replay was seen to fail | below |
| 10 | The stand-in answers only calls with `--json-schema`, with 0 tokens; every other call exit 1 and no output; it counts `thoughts`, `ideas` and `refused` in `STAND_IN_COUNTS`. It names no switch variable and does not touch `XDG_CACHE_HOME` | `StandInModelProgram`; rows 10; in the replays its counts are above, and its refused calls are the guard's two stops |
| 12 | Heavy: the replay runs only, one at a time. Each test show was stopped with `show stop` (`LAB_NAME=agent-percent-lab-ap52`, port 8152), then `docker ps --all --filter name=agent-percent-lab-ap52 --quiet` printed nothing. The public lab's id and start time read the same before and after every run (`9f4905d145d3`, 2026-12-22T14:40:13Z). The test show's own image tag was removed at the end | below |
| 13 | `replay_fixture.py` reads only the file it is given, read-only, no link followed, no wait on a pipe, regular files only; `fixture` keeps only `number`, `end`, `result`, `route`, `reached`, `left`, `better`, `died`, `tokens`, `idea`, and the best is the route of the last `better` idea up to the range, never the show's `best.json`; `seed` refuses a fixture of another shape and refuses to write over earlier results. the fixture was made once (below) | `ReplayFixture`; rows 13 and 9 |
| 14 | For the deploy record, not this build | - |
| 15 | Met, as above | above |
| 16 | `around` asks with `lab.USED` (imported: `from lab import USED`) first, every group (from the level's switch list) only when there is no way | `test_around_asks_with_the_labs_groups_first`; rows 16 (two) |
| 17 | "Further along" is the judge's order and more than `WALL_RADIUS` away; a far stop in the fall-back band or at 99999 does not end the spell | `test_a_place_far_away_in_a_higher_band_is_not_further_along`; row 17 |
| 18 | Met before the build (`06`, `07`, `08`) | - |
| 19 | Every broken version is in `seen_to_fail_stuck.py`, an exact replacement asserted to occur once, run with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1` in a copy; the stand-in model and lab of the tests count their answers and the tests assert the counts (`thoughts`, `tries`, `looks`) | below |
| 20 | `run` is one above the largest in the history; the test's clock steps back to the same second between two runs | row 20 |
| 21 | The README states the reason for the list of known deaths | README, "No repeats" |
| 22 | The line and the ring are on the live screen under `#goals`, written with `textContent` only | `StuckPage`; rows 2c |

### The broken versions (seen to fail)

`python3 -B services/runner/seen_to_fail_stuck.py`: `unchanged copy: pass (OK)`, then **45 of 45 broken versions fail
for their own reason**, each by a failed assertion of the named test (no error):

| Row | Broken version | Test that failed, and how |
|---|---|---|
| 1a | `STUCK_IDEAS = 11` | `test_ten_ideas_at_one_place_are_stuck`: unexpectedly None |
| 1a | the rule counts given-up ideas | `test_given_up_ideas_count_neither_way`: a wall where none is |
| 1b | the place test dropped, the count alone | `test_nine_ideas_or_ten_far_apart_are_not_stuck`: a wall where none is |
| 1c | only a better attempt ends the spell | `test_a_better_attempt_more_keys_or_a_new_place_further_along_end_the_spell` |
| 17 | further along by distance alone | `test_a_place_far_away_in_a_higher_band_is_not_further_along`: unexpectedly None : 53341 |
| 1d | the README says `STUCK_IDEAS = 8` | `test_the_readme_states_every_number...`: ['8'] != ['10'] |
| 1d | the README says `REFLIES = 2` | same test: ['2'] != ['3'] |
| 2a | the rotation never moves on | `test_the_modes_go_again_back_around...`: modes differ |
| 2a | `again` flies nothing before its thought | same test: the log of orders differs |
| 2a | `back` takes the model's `replace_from` | `test_back_replaces_the_best_from_ten_orders_before_the_wall`: 115 != 98 |
| 2b | `best.json` not written after a better re-fly | `test_an_attempt_flown_again_that_is_better...`: the kept route differs |
| 2c | the story's `stuck` event without its place | `test_the_story_says_where_it_is_stuck_and_what_it_tries` |
| 2c | the line written with `innerHTML` | `StuckPage.test_the_line_says_where_it_is_stuck_and_goes_when_it_is_out`: text '' |
| 2c | the line not hidden on `unstuck` | same test: hidden False |
| 2c | a `stuck` event without text shown | `StuckPage.test_a_stuck_event_without_text_or_with_markup_shows_no_markup` |
| 2c | the line shown at first (no `hidden`) | `StuckPage.test_the_line_is_under_the_goals_and_hidden_at_first` |
| 16 | every group asked first | `test_around_asks_with_the_labs_groups_first`: [[3, 17, 32, 40], [3, 17, 32, 34]] != [[3, 17, 32, 34]] |
| 16 | a copy of `USED` that differs | same test: [3, 17, 34] is not [3, 17, 32, 34] |
| 3a | whole routes compared | `test_a_route_with_the_same_orders_up_to_a_death_is_refused`: None != (1, 'died') |
| 3a | the prefix one order too long | same test |
| 3c | the prefix one order too short | `test_a_route_that_differs_at_or_before_the_stop_is_flown`: (1, 'died') is not None |
| 3a | a refused route flown | `test_a_repeat_is_not_flown_and_the_model_is_asked_again`: 2 != 3 |
| 3b | the third repeat flown | `test_three_repeats_give_the_idea_up...`: ('done', 70) != ('abandoned', 70) |
| 3d | the check after the flight removed | `test_an_end_already_seen_in_the_spell_ends_the_mode_at_once`: 0 != 1 |
| 5 | a route that ran out of orders refused | `test_a_route_that_ran_out_of_orders_or_finished_is_never_refused`: ... : ended |
| 5 | a route that finished refused | same test: ... : finished |
| 5 | a route that stood not refused | `test_a_route_that_stood_at_an_order_is_refused` |
| 6 | the search ignored | `test_a_longer_search_than_the_one_that_died_is_flown` |
| 4a | the sum over the whole history | `test_each_run_has_a_number_and_its_rest_carries_its_own_tokens`: tokens 90 != 30 |
| 20 | a run is its start time | same test: [1000, 1000, 1000] != [1, 1, 2] |
| 4b | the rotation reset at every run | `test_a_new_run_goes_on_where_the_last_one_stopped`: ('again', 0, 2) != ('around', 2, 2) |
| 4c | the STUCK block made of the wall ideas' texts | `test_a_stuck_ideas_prompts_grow_by_at_most_1500_characters`: 5188 > 1500 |
| 7 | the cap of the STUCK block removed | `test_the_stuck_block_keeps_its_cap_with_many_ideas_at_the_wall`: 2109 > 600 |
| files | `lines()` without the regular-file test | `StuckFiles.test_a_history_that_is_not_a_regular_file_is_no_history`: pipe: the reading waited |
| files | an end without a place is a stop | `StuckFiles.test_an_end_that_cannot_be_read_is_no_stop` |
| 13 | a link followed | `ReplayFixture.test_live_counts_a_file_that_cannot_be_read_as_missing`: link to a file |
| 13 | not only a regular file | same test: pipe |
| 13 | a pipe waited for | same test: pipe: the reading waited |
| 15 | attempts before the deploy counted | `ReplayFixture.test_live_counts_only_attempts_since_the_deploy` |
| 15 | withdrawn attempts counted | same test |
| 13 | every field of an idea copied | `ReplayFixture.test_the_fixture_keeps_only_its_fields_and_the_best_before_it` |
| 9 | a seed over earlier results | `ReplayFixture.test_seed_makes_fresh_results_from_the_fixture_only`: 0 != 1 |
| 13 | a fixture of another shape repaired | `ReplayFixture.test_seed_refuses_a_fixture_of_another_shape`: 0 != 1 |
| 10 | the stand-in answers the guard | `StandInModelProgram...`: (0, '{"usage": {}}') != (1, '') |
| 10 | the stand-in does not count | same test: the counts differ |

Two broken versions of the plan's table are worded differently here: 3c's "prefix one order too long" refuses less, so
the check that it fails is 3a's; 3c fails on "one order too short" (both rows are in). The plan's "rotation driven by the
model's base" is three rows: the rotation never moving on, `again` flying nothing, and `back` taking the model's
`replace_from`.

### The files the agent reads, and their bad shapes

`StuckFiles` feeds `lines()` (`ideas.jsonl`, `story.jsonl`) a folder, a pipe, a link to nowhere and undecodable bytes,
in a child process under a 10 s limit: no history, never a crash or a wait. `Agent.run` gets `best.json` as a folder, a
pipe, a link to nowhere, undecodable bytes, `route` a number, `route` a list and a list: the first route each time. The
lab's answers (`out/<n>.json`) as a folder, a pipe, a link to nowhere, undecodable bytes, a list, a flight without its
fields, a look whose `found` is not text: an answer with an error each time. `Agent.wait` now stops waiting when the
answer exists as a link (`os.path.lexists`), so a link to nowhere is an error and not a wait. The stop parser gets the
old wording, a text that does not parse, a result that is not text, an idea not done, an end without a place, a place
that is not a pair, `left` None, a text or a bool, and `number` a bool: no stop or no score, and the rule still holds.

### Tests run (finish skill step 1: every tracked `test_*.py` that names a changed file by base name)

The search by base name (`agent.py`, `index.html`, `README.md`, `test_show.py`, `replay_fixture.py`, `claude`,
`stand_in`) named all 15 tracked test files. Each was run with `python3 -B`:

| File | Result |
|---|---|
| `services/runner/test_show.py` | 345 tests, OK, none skipped (`node` v22.23.3 present) |
| `tools/tests/test_board.py` | 42 tests, OK |
| `tools/tests/test_check_private.py` | 84 tests, OK |
| `tools/tests/test_devstate.py` | 74 tests, OK |
| `tools/tests/test_show_checkout_hook.py` | 10 tests, OK |
| `tools/tests/test_usage_guard.py` | 16 tests, OK |
| `tools/tests/test_check_ci_tests.py` | 51 tests, OK |
| `infra/monitor/test_monitor.py` | 73 tests, OK |
| `infra/prod-server/test_board_lag.py` | 41 tests, OK |
| `infra/prod-server/test_checks.py` | 58 tests, OK |
| `infra/prod-server/test_cv_live.py` | 35 tests, OK |
| `infra/prod-server/test_deploy.py` | 136 tests, OK |
| `infra/prod-server/test_deploy_live.py` | exit 0, nothing run (no opt-in variable) |
| `infra/prod-server/test_readme_commands.py` | 8 tests, OK |
| `infra/prod-server/test_show_checkout.py` | 24 tests, OK |

`infra/prod-server/test_deploy_live.py` was run without `AGENT_PERCENT_LIVE`, so it did nothing, as its header says: with
it, it starts test units and a container, which is heavy work outside this build's slot.

One existing test changed: `Ideas.test_the_lesson_goes_to_the_idea_that_was_tried` flew, as its second idea, a route
whose first order is the first order of an idea that died at order 1. The new refusal rightly refuses that route, so its
stand-in attempt now ends "the level was not left" (which never refuses) instead of dying at order 1; what it checks,
the lesson, is unchanged.

## DoD 5, the replay (heavy)

### The fixture (marked: reads another checkout)

Run once, alone, at 2026-12-22T15:36Z:
`python3 -B services/runner/replay_fixture.py fixture ~/show/agent-percent/services/runner/results/ideas.jsonl 60 119`
Output: `ideas 60 to 119: 60 written, 0 unreadable lines skipped; the best is idea 40; fields: number, end, result, route,
reached, left, better, died, tokens, idea`. Only that file was opened, read-only. `best.json` is `{"route": ...}` of idea
40, the last better one; the show's own `best.json` was not read. `python3 tools/check_private.py files`: exit 0.

Ideas 60 to 119 stand for runs 4 to 7. The story's `start` events were not read, so this range is an inference. The plan
counted 119 ideas, in runs of 15, so the last four runs are ideas 60 to 119. None of the 60 is better. The rule finds a
wall in them: 2 keys, order 133, since idea 75, 11 ideas there. This is not the plan's place at order 109. The best
(idea 40) still dies at order 109.

### The stand-in's answers (condition 8)

`python3 -B services/runner/replay_fixture.py answers` gave 5 answers, from ideas 62, 63, 78, 93 and 94. 13 fixture ideas
ended at the wall. 8 of them (81 to 85, 97, 99, 100) are not one change of the best route of at most 40 orders, and the
stand-in cannot reproduce them, so they are left out. The broken run dropped none: it flew none of the five, because
each reproduces a recorded death and is refused as a repeat. 5 is exactly the minimum of condition 8.

### The runs

Each run used a fresh clone at `6daa60e` and `replay_fixture.py seed`. Each used `LAB_NAME=agent-percent-lab-ap52
AGENT_PERCENT_PORT=8152 sh ./show start`, then `show think 15` with the stand-in first on `PATH`, `STAND_IN_ANSWERS` and
`STAND_IN_COUNTS` only in that command's environment, both detached with pid files. Then `show stop` and the checks of
condition 12. No command named a switch of the guard. The stand-in used 0 model tokens.

| Run | Code | Guard | Result |
|---|---|---|---|
| off1 | rotation off (`--rotation-off`) | no refused call; `rest` `done` | 15 ideas (120 to 134), all given up as repeats of ideas 62, 63, 78, 93, 94; no attempt flown, no better attempt, no new place, tokens 0. **The broken replay fails DoD 5** (condition 11) |
| on1 | the change | **stopped** at the first thought: 1 refused call, `rest` `tokens` | not run. Before the stop: `stuck` (mode `again`), the re-fly of idea 100 judged better, then `unstuck` |
| on2 | the change | no refused call; `rest` `done`; 58 thoughts | **pass:** see below |
| on3 | the change | **stopped** at the first thought: 1 refused call | not run. Idea 120 is the same as in on1 and on2 |
| on4 | the change | - | did not start: the lab refused the first film ("the film is refused (exit)"); `show start` gave up and removed what it had started |

**on2, what gave the result** (condition 11):

- `stuck` was told at the first idea, "near the blue key, on the way to the yellow key", 11 ideas, mode `again`. `again`
  flew idea 100 again, the furthest by keys and stop order.
- Idea 120 (`again`: 100, tokens 0) died at order 134, 103 units from the wall, with `left` 3538. That is in the `USED`
  band (up to 49999), against the best's 6024, so it is **a new best**. It is a re-measured earlier attempt, not a new
  idea: under the old measure idea 100 was not better. `best.json` was written, and `unstuck` followed.
- Idea 121, a stand-in answer applied to the new best, died at order 115, 831 units from the wall, with `left` 5303.
  That is **a new place of death**, not better.
- Ideas 122 to 135 were given up as repeats.
- The `rest` event: `ideas` 16, `better` 1, `tokens` 0, `stuck` 0, `modes` []. No idea of the run was made while stuck,
  because the spell ended before the first thought.

Within one run of 15 ideas the agent therefore reached a new best, by a re-measure, at its first idea. The broken version
with the rotation off did not.

**Condition 9, two equal runs:** not met in full. on1 and on3 were stopped by the guard at the first thought, after the
re-fly, and count as "not run" (condition 10). Their idea 120 is the same as on2's: again 100, order 134, `left` 3538,
better. That shows the part they share repeats exactly, but it is not a second full run. The stops were not in a row, so
the decider's "twice in a row" is not met; still, two of three runs on the change were stopped. Why: the guard's shared
cache is refreshed only by a session's tool call once it is older than five minutes. Tool calls every few seconds during
on3 did not prevent the stop, so whoever runs the replay cannot keep the cache fresh by the means condition 10 names. The
tester's two runs on the change (05, "Conditions for the tester") are where condition 9 can still be met. This goes back to
the decider if the tester's runs are stopped as well.

## Decisions and open points

- **Open:** condition 9's second full run on the change (above). The usage guard stopped two of four replay starts, and
  the cache that the replay relies on is not kept fresh by the runner's own tool calls. This is for the decider, under
  "What would make me revisit".
- The fixture range 60 to 119 is inferred from the plan's count of ideas, not from the story's `start` events.
- Only 5 stand-in answers stay at the wall, the minimum of condition 8. The others are not one change of the best route.
- `again`'s re-flies are chosen from the whole history (the finished ideas with the most keys and the highest stop
  order, not flown again in this spell), not only from the spell, so that an attempt that got far before the wall, as
  idea 57 did, comes back.
- A re-fly that is not better is told as a story event `again` and is not an idea; only a better one is kept as an idea.
- `back`'s depth rounds are bounded by the order during which the best took its last key (from its `times`).
- `around`'s "every group" is the list of groups named in the level's switch list (`level.json`), since the agent has no
  other list of the level's groups.

## Workflow observations

- The brief and the plan disagreed on reads outside the worktree, which cost one stop and a correction.
- Condition 10's "a tool call at least every 4 minutes" does not keep the guard's cache fresh for a process that asks
  the guard by itself. The cache is refreshed only when a session's tool call finds it older than five minutes, so there
  is always a window. Two of four replay starts were stopped in that window.
