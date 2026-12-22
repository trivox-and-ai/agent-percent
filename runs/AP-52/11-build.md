---
ticket: AP-52
stage: build
role: developer
result: done
commit: c8f34e071ffbcfef02f557dbd103b006490f0234
model: opus
tokens_out: total 171572
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The light changes of `10-plan-decision.md` are built: every file the replay script and the stand-in read is fed the bad
shapes (condition 23), the stand-in counts the guard's question apart from other refused calls (condition 24), and the
fixture is named "ideas 60 to 119" (condition 25). 67 of 67 broken versions fail for their own reason. `agent/agent.py`
is unchanged, so on2 stays the reference. Condition 9 goes to the tester (10, ruling 1).

## What was done

Read `.claude/rules/RULES.md`, `CLAUDE.md`, `.claude/skills/finish/SKILL.md`, the ticket, and `runs/AP-52/05-plan-decision.md`,
`08-plan-decision.md`, `09-build.md` and `10-plan-decision.md`. Light work only: no replay, no container, no show, and
no read outside this worktree.

Files changed:

- `services/runner/replay_fixture.py`:
  - `whole()`: an idea needs a `number` (an int, not a bool), an `end` (text) and a `route` (text). `fixture` skips
    any other idea and says how many it skipped. `shape()` asks for the same, so `seed`, `answers` and `report` refuse
    a fixture with such an idea.
  - `load_fixture()` replaces `fixture_ideas()`. `best.json` that is not JSON counts as missing instead of crashing.
    `answers` and `report` print what is wrong and exit 1; there is no traceback.
  - `orders_of()` gives None for a route that cannot be read. `answers` leaves such an idea out, and stops with a message
    when the best route cannot be read.
  - `report`:
    - skips a results idea without an int `number` or a text `end` (the decider's `KeyError: 'number'`) and says so;
    - runs on a fixture with no wall, says so, and tells no distance or new place;
    - says which of `ideas.jsonl`, `story.jsonl` and `stand-in-counts.json` cannot be read, and the counts if they are
      of another shape.
- `services/runner/stand_in/claude`:
  - Both its files are read with the script's reader: no link followed, no wait on a pipe, regular files only, and
    bytes decoded with replacement. The counts are written with `O_NOFOLLOW | O_NONBLOCK`, and only into a regular file.
  - A line or a count of another shape is skipped.
  - A thought it cannot answer, because there are no answers, gets exit 1 and counts as `unanswered`.
  - Each of these is said on stderr.
  - `refused` is now two counts. `refused_guard` is a call whose arguments equal `usage_guard.PROBE[1:]`, imported from
    `.claude/hooks/usage_guard.py`. `refused_other` is any other call, and so is a `--json-schema` that is not JSON. If
    the hook cannot be imported, every refusal is `refused_other` and the stand-in says so. Both still get exit 1 and no
    output (condition 10). The text names neither switch variable, and a test checks this against `usage_guard.SWITCHES`.
- `services/runner/test_show.py`:
  - new class `ReplayShapes` (five tests);
  - two new tests in `StandInModelProgram`;
  - the existing stand-in test now expects `refused_other` 3;
  - the two `seed` tests' ideas now carry `end`.
- `services/runner/seen_to_fail_stuck.py`:
  - 22 new broken versions;
  - "10 the stand-in answers the guard" and "13 a fixture of another shape repaired" follow the moved text.

`agent/agent.py` is **not** changed. `git diff --stat` of the build commit lists only the four files above. Under
ruling 1, the tester's two full runs must therefore equal each other and on2.

## Evidence

### Condition 23: the bad shapes, per mode and file

Each case runs in a child process under a 10 s limit. It must exit without a traceback and say what was missing or skipped.

| Mode | File | Shapes fed | Test |
|---|---|---|---|
| `live` | the story it is given | folder, pipe, link to nowhere, link to a file, bytes (earlier); a list line, a line that is not JSON, `at` a text or a list, `reached`, `left`, `id`, `better`, `time` of other types (new) | `ReplayFixture.test_live_counts_a_file_that_cannot_be_read_as_missing`, `ReplayShapes.test_live_skips_lines_and_fields_of_another_shape` |
| `fixture` | the ideas it is given | folder, pipe, link (earlier); bytes, a list line, ideas without `number`, `end` or `route`, `number` a text, `end` a number, `route` a number (new) | `ReplayFixture.test_the_fixture_is_not_written_from_a_file_that_cannot_be_read`, `ReplayShapes.test_fixture_skips_ideas_of_another_shape_and_says_so` |
| `seed`, `answers`, `report` | fixture `ideas.jsonl` | folder, pipe, link, bytes, a list, and the six idea shapes above | `ReplayShapes.test_seed_answers_and_report_count_a_fixture_of_another_shape_as_missing` |
| `seed`, `answers`, `report` | fixture `best.json` | folder, pipe, link, bytes, a list, broken JSON, `route` a number | same test |
| `answers`, `report` | the fixture | no wall; a best route and an idea route that cannot be read | `ReplayShapes.test_answers_and_report_on_a_fixture_with_no_wall_or_a_route_that_cannot_be_read` |
| `report` | results `ideas.jsonl` | the decider's `{"run": 1, "left": 5}`, no `number`, `number` a text, no `end`, `end` a number, a list line, bytes, folder, pipe, link | `ReplayShapes.test_report_skips_results_of_another_shape_and_says_so` |
| `report` | results `story.jsonl`, `stand-in-counts.json` | a list, a line that is not JSON, a `rest` with fields of other types, bytes, folder, pipe, link | same test |
| stand-in | `STAND_IN_ANSWERS` | folder, pipe, link, bytes, a list, lines that are not objects, empty; a good line among bad ones | `StandInModelProgram.test_answers_and_counts_that_cannot_be_read_count_as_missing_and_never_wait` |
| stand-in | `STAND_IN_COUNTS` | folder, pipe, link (read and written), bytes, a list, broken JSON, counts of other types | same test |

### Condition 24

`StandInModelProgram.test_the_guards_question_is_counted_apart_from_any_other_refused_call`:

- the guard's question (`usage_guard.PROBE[1:]`, imported by the test as well) gives exit 1, no output and
  `{"refused_guard": 1}`;
- three other calls each count as `refused_other`: the probe without its last argument, `-p "Reply with: ok"`, and a
  `--json-schema` that is not JSON;
- the stand-in's text holds neither name of `usage_guard.SWITCHES`.

`test_it_answers_thoughts_in_turn_and_refuses_every_other_call` checks the calls without `--json-schema`. They give
`{"ideas": 3, "thoughts": 4, "refused_other": 3}`.

### The broken versions (seen to fail)

`python3 -B services/runner/seen_to_fail_stuck.py` printed `unchanged copy: pass (OK)`, then **67 of 67 broken versions
fail for their own reason**. The 45 rows of `09-build.md` fail as before. The new rows:

| Cond. | Broken version | Test that failed, and how |
|---|---|---|
| 24 | every refusal counted as the guard's | `test_the_guards_question_is_counted_apart...`: {'refused_guard': 4} != {'refused_guard': 1, 'refused_other': 3} |
| 24 | the probe compared to a copy that differs (`--model sonnet`) | same test: {'refused_other': 1} != {'refused_guard': 1} |
| 23 | `live`: bytes decoded strictly | `ReplayShapes.test_live_skips_lines...`: Traceback, `UnicodeDecodeError` |
| 23 | `live`: a line that is not an object kept | same test: Traceback, `AttributeError` |
| 23 | `live`: a line that is not JSON read | same test: Traceback, `JSONDecodeError` |
| 23 | `live`: a time of another type compared | same test: Traceback, `TypeError` |
| 23 | `fixture`: an idea of another shape kept | `test_fixture_skips_ideas_of_another_shape_and_says_so`: Traceback, `KeyError` |
| 23 | `seed`: an idea without `number`, `end` or `route` seeded | `test_seed_answers_and_report_count...`: 0 != 1 |
| 23 | `seed`, `answers`, `report`: `best.json` that is not JSON read | same test: Traceback, `JSONDecodeError` |
| 23 | `answers`: no wall | `test_answers_and_report_on_a_fixture_with_no_wall...`: Traceback, `TypeError` |
| 23 | `answers`: a route that cannot be read | same test: Traceback, `ValueError` |
| 23 | `report`: no wall | same test: Traceback, `TypeError` |
| 23 | `report`: an idea without `number` read (the decider's crash) | `test_report_skips_results_of_another_shape_and_says_so`: Traceback, `KeyError: 'number'` |
| 23 | `report`: counts that are not JSON read | same test: Traceback, `JSONDecodeError` |
| 23 | stand-in: the answers opened with a plain `open` | `test_answers_and_counts_that_cannot_be_read...`: Traceback, `IsADirectoryError` |
| 23 | stand-in: a pipe waited for (no `O_NONBLOCK` on reading) | same test: answers 'pipe': the reading waited |
| 23 | stand-in: bytes decoded strictly | same test: Traceback, `UnicodeDecodeError` |
| 23 | stand-in: an answer that is not an object given | same test: (0, '{"structured_output": [1], ...') != (1, '') |
| 23 | stand-in: counts of another shape used | same test: Traceback, `AttributeError` |
| 23 | stand-in: a count of another type added to | same test: Traceback, `TypeError` |
| 23 | stand-in: the counts written through a link | same test: 'the counts cannot be written' not found : link |
| 23 | stand-in: the counts written into a pipe, waiting | same test: counts 'pipe': the reading waited |

Two checks of the stand-in's reader have no broken version of their own. These are the regular-file test and
`O_NOFOLLOW` on reading. Without either, a folder fails `os.read` with an `OSError` and a link to nowhere fails to open,
and both are already caught, so the reading still counts as missing. They stay as a second guard, and the same checks
in `replay_fixture.read` have broken versions (rows 13 of 09).

### Failures on the way, mine to fix

- First run of the new and changed tests: three failures.
  - `ReplayFixture.test_seed_makes_fresh_results_from_the_fixture_only`: `AssertionError: 1 != 0`. Its idea had no
    `end`, which `shape()` now requires. I added `end` to the ideas of both `seed` tests.
  - `StandInModelProgram.test_answers_and_counts_that_cannot_be_read_count_as_missing_and_never_wait`:
    `AssertionError: 'stand-in: ' not found in '' : `. An empty answers file was not said. The stand-in now says "the
    answers hold no answer".
  - `ReplayShapes.test_answers_and_report_on_a_fixture_with_no_wall_or_a_route_that_cannot_be_read`:
    `AssertionError: 1 != 0 : the best route cannot be read; no answers are written`. The test's best route had no
    orders. It now uses a route with one order.
- First run of `seen_to_fail_stuck.py`: **66 of 67**. `23 answers: no wall` was NOT CAUGHT:
  `Tuples differ: (1, 'the best route cannot be read; no answers are written') != (1, 'the fixtur...`. The no-wall
  test's best route could not be read, so the broken version stopped on the route and never reached the wall. The test
  now gives a readable best route, and the second run gave 67 of 67.

### Tests run (finish skill step 1: every tracked `test_*.py` that names a changed file by base name)

The search used the base names of every file the branch changes against `main`, run with `grep -F` over `git ls-files
'*test_*.py'`: `agent.py`, `index.html`, `README.md`, `replay_fixture.py`, `seen_to_fail_stuck.py`, `test_show.py`,
`ideas.jsonl`, `answers.jsonl`, `best.json`, `stand_in`, `10-plan-decision.md`, `001-AP-52.md` and `09-build.md`.
`claude`, the stand-in's own name, was searched as a whole word not after a `.`, so that `.claude/` paths do not count.
Each test was run with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`, one at a time:

| File | Result |
|---|---|
| `services/runner/test_show.py` | 352 tests, OK |
| `infra/prod-server/test_deploy.py` | 136 tests, OK |
| `infra/prod-server/test_readme_commands.py` | 8 tests, OK |
| `infra/prod-server/test_show_checkout.py` | 24 tests, OK |
| `infra/prod-server/test_board_lag.py` | 41 tests, OK |
| `infra/prod-server/test_cv_live.py` | 35 tests, OK |
| `infra/prod-server/test_checks.py` | 58 tests, OK |
| `infra/monitor/test_monitor.py` | 73 tests, OK |
| `tools/tests/test_devstate.py` | 74 tests, OK |
| `tools/tests/test_board.py` | 42 tests, OK |
| `tools/tests/test_check_private.py` | 84 tests, OK |
| `tools/tests/test_usage_guard.py` | 16 tests, OK |

**One more change, after this run.** AP-67 merged to `main` while the tests ran, and it widened the pre-commit privacy
check to IPv6 addresses in their shortest form. The example address in `Prompt` (line 486 of `test_show.py`) is now
written in two joined pieces, as on `main`. That is the only line changed, and `test_show.py Prompt` was run again: 7
tests, OK. The check and the hook are unchanged, and `main` was not merged in.

`infra/prod-server/test_deploy_live.py` names `agent.py`, but it was **not run**: it starts a test show, which needs the
heavy slot, and this build does not hold it.

### Records carried over from 09, corrected or completed (condition 26)

- **on1 stopped at its second thought, not its first.** The stand-in answered one thought and refused the next call
  (`{"thoughts": 1, "refused": 1}`). The story shows one `question`, then `rest` `tokens` 389 s after `show start`
  (10, Evidence). `09-build.md` said "at the first thought"; that is wrong for on1. on3 stopped at its first thought (0
  answered, 325 s after `show start`). At the time of those runs the stand-in had a single `refused` count. Under
  condition 24 a refusal of the guard's question alone would read `refused_guard`. Which kind on1's and on3's refusals
  were cannot be told from those counts.
- **Condition 8, worded right.** 09 said the broken run "dropped none". In fact the selection run (off1) flew none of the
  five answers: each repeats a recorded death and was refused, so the merged measure never judged them on the old best.
  On the change they are refused on the old best in the same way, and they fly only on a new best, which only the
  rotation makes (10, ruling 4).
- **on4: the film was refused (`exit`); the environment is suspected.** `show start` filmed the seeded best, the same
  input as in the four other starts, and the diff touches nothing under `services/runner/lab/` or `show`. The film's
  exit status was not read: the test lab's log lies outside this worktree, which this build may not read. The tester
  reports a second film refusal with its exit status, what else ran on the machine and a repeat start (10, ruling 3).

### Condition 25: the fixture's name

The fixture is **ideas 60 to 119, a recorded stuck history of the same shape as the three runs of 2026-12-17** (DoD 5's
second form). Its shape:

- 60 ideas with no better attempt;
- a wall the rule finds (2 keys, order 133, 11 ideas since idea 75);
- the best, idea 40, still dying at order 109.

It is not "runs 4 to 7". I searched the worktree for "4 to 7" and "runs 4". No code, test name, README or docstring calls
the fixture so. The only hits are records that are not rewritten (`01-plan.md`, `02-compliance-plan.md`, `09-build.md`,
`10-plan-decision.md`) and the pm's comment of 2026-12-17 on the ticket. That comment is about the live runs of that day,
not about the fixture, and stays as written.

### Privacy

`python3 tools/check_private.py files` in this worktree exited 0 and refused nothing. It warned that the private list is
missing in this clone, so names were not checked. This record names no person.

## Decisions and open points

- **Condition 9 moves to the tester** (`10-plan-decision.md`, ruling 1). Two full runs on the change, in the heavy slot,
  from a fresh seed, at most four starts. `agent/agent.py` did not change, so they must also equal on2: idea 120
  `again` 100, `left` 3538, better; idea 121 at order 115, 831 units from the wall, `left` 5303; ideas 122 to 135 given
  up; `rest` `ideas` 16, `better` 1, `tokens` 0.
- In a replay, a stop whose only refusals are `refused_guard` is "not run". Any `refused_other` is `fail`.
  `unanswered` is new: a thought the stand-in could not answer because its answers were missing. It points to the setup,
  not to the agent, and it is reported.
- `report` exits 0 on results of another shape and says what it skipped. It exits 1 only when the fixture itself is not
  of its shape, because then nothing can be compared.

## Workflow observations

- `10-plan-decision.md` was committed while this build was being briefed: the worktree showed it as modified at the
  first look, and clean a moment later. A builder that had read it in that window could have read a draft.
- A broken version can pass because its test stops on another check first: here the route check came before the wall
  check. `seen_to_fail_stuck.py` caught it because it requires each broken version's own words.

## After the build (coordinator, finish step 1)

The branch was replayed onto `main` as `agent/AP-52-stuck-agent`, without the old merge 5c9d27b (AP-67's retro,
proposal 3). Every file it changes is the same as on `agent/AP-52-stuck-search`, and `check_private.py commits
origin/main..HEAD` exits 0. Then every tracked `test_*.py` whose text names a changed file's base name ran alone, one at
a time, with each file's full output kept:

| File | Tests | Result |
|---|---|---|
| `infra/monitor/test_monitor.py` | 73 | OK |
| `infra/prod-server/test_board_lag.py` | 41 | OK |
| `infra/prod-server/test_checks.py` | 58 | OK |
| `infra/prod-server/test_cv_live.py` | 35 | OK |
| `infra/prod-server/test_deploy.py` | 136 | OK (628 s) |
| `infra/prod-server/test_readme_commands.py` | 8 | OK |
| `infra/prod-server/test_show_checkout.py` | 24 | OK |
| `infra/worker/test_pool.py` | 178 | OK (385 s) |
| `services/runner/test_show.py` | 352 | OK |
| `tools/tests/test_board.py` | 42 | OK |
| `tools/tests/test_check_private.py` | 118 | OK |
| `tools/tests/test_devstate.py` | 74 | OK |
| `tools/tests/test_show_checkout_hook.py` | 10 | OK |
| `tools/tests/test_usage_guard.py` | 16 | OK |
| `infra/prod-server/test_deploy_live.py` | live run, heavy slot held | 1 check failed: "no leftover" |

The live suite's one failure is not this ticket's. It failed on "leftovers: 2 unit files, 2 loaded units, 0 containers,
0 images of the test lab, 2 labelled images, 0 files in the folder: 6 in all". The units are the test copy of the
board-status service and timer: the deploy installs them since AP-61 and AP-68, and the suite's clean-up list does not
name them. The labelled images are the live lab's own `latest` and `previous`, which carry the label the suite counts.
AP-52 changes neither the suite nor the deploy, and every other check passed, among them "the live show's unit and lab
are unchanged". It is filed as AP-74, in its own commit on this branch. The coordinator removed the two test units by
hand (`agent-percent-t24-*` only); the live show and the live board-status timer stayed active.
