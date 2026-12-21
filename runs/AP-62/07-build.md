---
ticket: AP-62
stage: build
role: developer
result: done
commit:
model: opus
tokens_out: total 184472
started: 2026-12-18
ended: 2026-12-18
---

## Summary

The dev state knows the close stage and the `coordinator` role, its steps follow the real order (test, retro, close,
deploy), and the template, the Roles table and `devstate.py` are compared by tests. CI runs `test_devstate.py`, and a
new checker, `tools/check_ci_tests.py`, fails CI when a tracked `test_*.py` is neither run on an exact line of `ci.yml`
nor listed with a reason in `.github/ci-not-run.txt`. Built under the 13 conditions of `06-plan-decision.md`, which win
over the plan. Light: no browser, container or show; `devstate.py begin` ran only against the tests' own state folders.

## What was built

- `tools/devstate.py`: `close` in `STAGES` and `WORKFLOW["Close"]`, `coordinator` in `ROLES` with its fixed
  `ROLE_WORDS` sentence. `STEPS`: test `pass` → retro, retro `written` → close, close `merged` → deploy, deploy
  `live and healthy` → done and `rolled back` → build; test keeps `fail` → build.
- `docs/templates/run-record.md`: the stage comment names `decision` and `close`. It has no role comment, so none was
  added.
- `docs/workflow.md`: Roles table rows for `planner` and `coordinator`; `last_updated` bumped.
- `.claude/skills/finish/SKILL.md` step 5: `devstate.py begin <KEY> close coordinator` before the move to done, `end
  <KEY> close` after it, a refused mark noted and the close goes on.
- `tools/tests/test_devstate.py`, 6 new tests (67 → 73): stages and roles of every record read from the frontmatter
  only; every record with frontmatter names both, except `runs/AP-18/reference-episode.md`; every (stage, role) pair of
  the records is accepted by `begin` in a temporary state folder; template = workflow mapping = `STAGES`; Roles table =
  `ROLES`; the expected chain from `test`. A failing value is printed only as a plain word, else `(not a plain word)`.
- `tools/check_ci_tests.py` (standard library), `.github/ci-not-run.txt` (header states that adding an entry loosens a
  gate and needs the admin dialogue; one entry, `infra/prod-server/test_deploy_live.py`, the plan's reason).
- `tools/tests/test_check_ci_tests.py`, 38 tests on throwaway Git repositories (`git init`, `git add`, no commit) and
  on this repository.
- `.github/workflows/ci.yml`, job `board`, three steps after the CV step: `python3 -B tools/tests/test_devstate.py`,
  `python3 -B tools/tests/test_check_ci_tests.py`, `python3 tools/check_ci_tests.py`. No `env:`, no secret.
- `tools/tests/seen_to_fail_ci_tests.py`: the 43 broken versions below.
- Propagated: `tools/README.md` (the checker, its not-run list, the seen-to-fail script), `STATUS.md` (AP-62 built).
  Grep of `close`, `coordinator`, the stage list and `devstate` across `STATUS.md`, `docs/`, `board/`, the service
  READMEs and `services/`: no other copy of the stage or role words (the other hits are record file names).

## The conditions, one by one

1. **`STEPS` follows the real order.** Done as written, with the close line's exact words. Test
   `test_after_the_test_come_the_retro_the_close_and_the_deploy` asserts `["test", "retro", "close", "deploy",
   "done"]`; seen to fail on the plan's order and on the order at dd58438 (rows 39 and 40). `STAGES` is in the same
   real order.
2. **`coordinator` propagated.** `ROLE_WORDS["coordinator"]` = "Runs the finish skill's close and merge; never writes
   a verdict."; Roles table rows for `coordinator` and `planner`; test `test_the_roles_table_of_the_workflow_names_every_role`,
   seen to fail with either row dropped (rows 41, 42; the planner row is how dd58438 was); finish skill step 5 marks
   the close; `last_updated` bumped in `docs/workflow.md` (the skill and the template have no frontmatter date).
3. **The record tests miss no record.** Frontmatter only; `test_every_record_names_its_stage_and_role` with the one-file
   list, which must still exist; seen to fail with `role:` taken out of `runs/AP-54/14-close.md` (row 43). Values
   printed as the plan says.
4. **A run proof is a whole line in an exact form.** `DIRECT` and `DISCOVER` are matched with `fullmatch` after taking
   off `- `, `run:`, `|` and spaces; the self-test commands by equality. Also refused, beyond the condition: a line that
   continues the one before (trailing backslash) and a folded `run: >` block, whose lines YAML joins into one command.
   All 13 run lines of the real workflow have these forms (the table below).
5. **Keys that hide a red step.** `continue-on-error:`, `if:`, `shell:` at any indent give exit 1 and a fixed sentence;
   the shell `if` of the `private` job does not count (test `test_a_shell_if_inside_a_script_is_not_a_key`). Rows 23 to 25.
6. **Self-test pairing from the tool's source.** `tools/board.py` must contain `"-p", "test_board.py"`, and
   `tools/check_private.py` `"-p", "test_check_private.py"`; both do. Row 10.
7. **The guard's rows.** The 43 rows below, applied by `tools/tests/seen_to_fail_ci_tests.py`, each an exact-text
   replacement asserted to occur once, tests run with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`.
8. **Every file the checker reads is fed bad input.** For `ci.yml` and the list: bytes that do not decode, another shape
   (a list line without `: `, a workflow with NUL bytes, a workflow with no `jobs:`), a folder, a named pipe, a link to
   nowhere and a link to a real file, a missing file (deny). A folder that is not a repository gives "git could not
   list the tracked files". Each is exit 1 and one fixed sentence, no traceback, no wait (files opened with
   `O_NONBLOCK | O_NOFOLLOW`, `S_ISREG` checked). Rows 28 to 34. The fixture never commits, so no Git identity is
   needed.
9. **The not-run list.** Exact tracked paths only (patterns, folders, untracked and non-test files refused); the header
   states ruling 4; the one entry is `infra/prod-server/test_deploy_live.py` with the plan's reason, checked against
   the file's docstring.
10. **(T)** For the tester, in a fresh and a `--depth 1` clone. My own run of the three commands, from this worktree,
    is under Evidence: all pass.
11. **(T)** For the tester; CI is read on the pull request. No change was pinned or skipped for CI's Python.
12. **The table and the counts.** 14 test files on the branch (13 at dd58438 plus `test_check_ci_tests.py`);
    `--table` prints 14 rows, and `ThisRepository.test_the_table_is_exactly_the_tracked_test_files` asserts they are
    exactly the `test_*.py` of `git ls-files`. The checker's docstring names the `seen_to_fail*.py` scripts as out of
    scope with ruling 5. Note for the pm below.
13. **(T)** For the tester. The same four fooling lines and the two plan checks are also unit cases here
    (`test_each_disqualifier_on_the_run_line`, `test_each_key_that_can_hide_a_red_step`, `test_a_glob_discover_pattern`,
    `test_an_untracked_test_file_is_not_counted_a_tracked_one_is`), but the tester's own run on `ci.yml` copies is
    still owed.

## Every test file and the CI step that runs it

From `python3 tools/check_ci_tests.py --table` on the build commit; step numbers count the job's steps from 1,
`actions/checkout` included.

| Test file | Job, step: how |
|---|---|
| `infra/monitor/test_monitor.py` | board, 5 "Resource monitor tests": `python3 infra/monitor/test_monitor.py` |
| `infra/prod-server/test_checks.py` | board, 7 "The show's reusable checks ...": direct |
| `infra/prod-server/test_cv_live.py` | board, 8 "The live CV screen's setting ...": direct |
| `infra/prod-server/test_deploy.py` | deploy, 2 "The deploy, with stubs ...": direct |
| `infra/prod-server/test_deploy_live.py` | not run: listed in `.github/ci-not-run.txt` |
| `infra/prod-server/test_readme_commands.py` | board, 7 "The show's reusable checks ...": direct |
| `infra/prod-server/test_show_checkout.py` | board, 6 "Show checkout tests ...": direct |
| `services/runner/test_show.py` | board, 4 "Show tests": direct |
| `tools/tests/test_board.py` | board, 2 "Board tool tests": `python3 tools/board.py --self-test` |
| `tools/tests/test_check_ci_tests.py` | board, 10 "The test-file checker's own tests (AP-62)": `python3 -B` |
| `tools/tests/test_check_private.py` | private, 2 "Tests of the scan and its hooks": `python3 tools/check_private.py --self-test` |
| `tools/tests/test_devstate.py` | board, 9 "The dev state the Lab reads ... (AP-25, AP-62)": `python3 -B` |
| `tools/tests/test_show_checkout_hook.py` | board, 6 "Show checkout tests ...": `unittest discover -s tools/tests -p test_show_checkout_hook.py` |
| `tools/tests/test_usage_guard.py` | board, 3 "Usage guard tests": `unittest discover -s tools/tests -p test_usage_guard.py` |

The checker itself runs as board step 11, before "The board is valid".

## Broken versions, each seen to fail

`PYTHONDONTWRITEBYTECODE=1 python3 -B tools/tests/seen_to_fail_ci_tests.py` on the build commit: "unchanged copy: 32
tests, OK", then every row `FAILS`, "43 mutations, 0 not caught". The test that failed is the one named.

| # | Broken version | Test that failed |
|---|---|---|
| 1 | the "neither run nor listed" problem dropped | `Refuses.test_an_unrun_test_file` |
| 2 | the "not a tracked file" check off | `test_a_listed_file_that_does_not_exist` |
| 3 | files taken from the folder as well as from Git | `test_a_listed_file_that_is_not_tracked` |
| 4 | "listed and also run" check off | `test_a_listed_file_that_the_workflow_also_runs` |
| 5 | `path:` with no reason accepted (split on `:`, empty reason allowed) | `test_an_entry_with_no_reason` |
| 6 | `REASON_LEAST` 5 | `test_an_entry_with_a_short_reason` |
| 7 | a list entry with a glob matched as a pattern | `test_an_entry_with_a_glob_character` |
| 8 | a list entry that is a folder covers what is under it | `test_an_entry_that_is_a_folder` |
| 9 | a self-test file counted without its command in the workflow | `test_a_self_test_command_missing_from_the_workflow` |
| 10 | the tool's own source not read (condition 6) | `test_a_self_test_whose_tool_no_longer_names_the_file` |
| 11 | a glob `-p` matched as the runner would | `test_a_glob_discover_pattern` |
| 12 | substring search, comment lines not skipped | `test_a_path_only_in_a_comment_line` |
| 13 | substring search, `name:` lines not skipped | `test_a_path_only_in_a_name_line` |
| 14 | `echo ` taken off before matching | `test_each_disqualifier_on_the_run_line` |
| 15 | ` \|\| true` taken off | same |
| 16 | text after `;` dropped | same |
| 17 | a trailing `&` dropped | same |
| 18 | text after ` #` dropped | same |
| 19 | a longer path that starts with the test's path counts (`…/test_a.py.bak`) | same |
| 20 | a longer path that ends with it counts (`x/tools/…`, `./tools/…`) | same |
| 21 | a line continued from the one before counts | `test_a_line_that_continues_the_one_before` |
| 22 | a folded `run: >` block not refused | `test_a_folded_run_block` |
| 23 | `continue-on-error` not refused | `test_each_key_that_can_hide_a_red_step` |
| 24 | `if` not refused | same |
| 25 | `shell` not refused | same |
| 26 | the workflow line printed with the key's sentence (compliance) | same (the made-up value was printed) |
| 27 | the list line's reason printed (compliance) | `test_an_entry_listed_twice` (the made-up value was printed) |
| 28 | bytes that do not decode read with replacements | `BadInput.test_bytes_that_do_not_decode` |
| 29 | control characters accepted | `test_content_of_another_shape` |
| 30 | a workflow without `jobs:` accepted | `test_content_of_another_shape` |
| 31 | `S_ISREG` check off | `test_a_folder`, `test_a_named_pipe` |
| 32 | links followed (`O_NOFOLLOW` off) | `test_a_link_to_nowhere_and_a_link_at_all` |
| 33 | a missing file read as empty | `test_a_missing_file_means_deny` |
| 34 | Git failing read as no files | `test_a_folder_that_is_not_a_repository` |
| 35 | `close` out of `STAGES` | `test_every_stage_of_the_run_records_is_accepted`, `…_pair_…_is_marked_by_begin` |
| 36 | `coordinator` out of `ROLES` | `test_every_role_of_the_run_records_is_accepted`, `…_pair_…_is_marked_by_begin` |
| 37 | `close` out of the template | `test_the_template_the_workflow_and_devstate_name_the_same_stages` |
| 38 | `decision` out of the template (as at dd58438) | same |
| 39 | the plan's `STEPS` order (deploy, close, retro) | `test_after_the_test_come_the_retro_the_close_and_the_deploy` |
| 40 | the `STEPS` order of dd58438 (deploy, retro) | same |
| 41 | the `coordinator` row of the Roles table dropped | `test_the_roles_table_of_the_workflow_names_every_role` |
| 42 | the `planner` row dropped (as at dd58438) | same |
| 43 | `role:` taken out of `runs/AP-54/14-close.md` | `test_every_record_names_its_stage_and_role` |

The numbering of the table is the script's order; row 28 is the first of condition 8.

## Evidence

- **Red on the unchanged code** (the branch before this build, the code of 0a5e255/dd58438):
  `PYTHONDONTWRITEBYTECODE=1 python3 -B tools/tests/test_devstate.py` →
  `FAIL: test_every_stage_of_the_run_records_is_accepted`, `AssertionError: Lists differ: ['close'] != []`,
  `Ran 67 tests in 32.300s`, `FAILED (failures=1)`.
- **Green on the build commit**, each run alone:

| Command | Result |
|---|---|
| `python3 -B tools/tests/test_devstate.py` | 73 tests, OK, 40 s |
| `python3 -B tools/tests/test_check_ci_tests.py` | 38 tests, OK, 17 s |
| `python3 -B services/runner/test_show.py` | 199 tests, OK, 63 s |
| `python3 -B infra/prod-server/test_checks.py` | 58 tests, OK, 28 s |
| `python3 -B infra/prod-server/test_deploy.py` | 109 tests, OK, 720 s (run beside the discover below) |
| `python3 -B -m unittest discover -s tools/tests` | 207 tests, OK, 129 s, run alone. A first run beside the deploy suite failed one timing test of the private scan (`5.015 not less than 5`), which passed alone in 1.2 s: load, not this change |
| `python3 tools/board.py validate` | `board is valid: 62 tickets` |
| `python3 tools/check_private.py files` | exit 0 (the usual warning that the private list is not on this clone) |
| `python3 tools/check_ci_tests.py` on the real `ci.yml` | `every test file is run or listed: 13 run, 1 listed` |
| `env -i PATH=/usr/bin:/bin python3 -B tools/tests/test_devstate.py` | 73 tests, OK, 71 s |
| `env -i PATH=/usr/bin:/bin python3 -B tools/tests/test_check_ci_tests.py` | 38 tests, OK, 25 s |
| `env -i PATH=/usr/bin:/bin python3 tools/check_ci_tests.py` | `every test file is run or listed: 13 run, 1 listed` |

- The board job's time in CI is not known before the pull request; the three new steps take about 40 s, 17 s and under
  1 s here, against the job's 1 min 59 s in run 50264802808 and its 5 minutes.

## For the pm (condition 12)

Eight committed `seen_to_fail*.py` scripts (the seven the decider counted plus this ticket's
`tools/tests/seen_to_fail_ci_tests.py`) prove that tests can fail, and CI runs none of them, so they rot when the code
moves. The checker leaves them out on purpose (ruling 5). Please add an item to AP-36 (the regression suite), or open a
ticket, deciding where they run; some need a browser, so it is a heavy decision with a cost.

## Decisions and open points

- `STAGES` lists the stages in the order they really happen (retro, close, deploy), not the table's numbering.
- Beyond condition 4: a backslash continuation and a folded `run: >` block are refused, both found while writing the
  forms; each has a row.
- The checker has no `--self-test` (unlike the other tools, `tools/README.md` says so): CI runs its test by name, which
  the checker itself then requires.
- Not covered, as the plan says: a step that never executes for another reason, a test function never collected, test
  code not named `test_*.py`, and whether the listed live test is ever run by hand.

## Workflow observations

- A previous build attempt stopped before writing anything; this one started from the branch as it was.
- Writing the broken versions found two holes the plan and the decision did not name (continuation lines, folded
  blocks): writing the broken versions before the guard's forms are final is where such holes show.

## Retro fixes

Retro proposal 2 (`runs/AP-62/retro.md`): the page showed `rejected` for the decider's `sent-back`.

- **The fault:** `STEPS["plan-decision"]` and `STEPS["decision"]` in `tools/devstate.py` used `("plan", "rejected")`; now
  `("plan", "sent back")`, the template's `sent-back` as the page words it.
- **The kind:** a word the page shows for a record's result that is not in the result vocabulary of
  `docs/templates/run-record.md`. The new test `test_a_verdict_the_page_shows_is_a_result_value_of_the_template`
  (`tools/tests/test_devstate.py`) checks every verdict of `STEPS` for the stages whose results the template lists
  (compliance and compliance-plan, review, test, plan-decision, decision), spaces read as hyphens.
- **Other members, checked:** compliance-plan and compliance `clear`, `block`: match. Review `merge`, `change`, `park`:
  match. Test `pass`, `fail`: match. The decider's `approved`: matches. The decider's `parked` at `plan-decision` is not a
  template value; the test names it as the one exception, for the pm to settle (add `parked` to the template or drop the
  step). The stages the template groups as "others" (`done | fail | blocked | skipped`) have page verdicts of their own
  (`accepted`, `written`, `built`, `merged`, `live and healthy`, `rolled back`, `decided`, ...) that no result value
  matches; they describe the step, not the record, and are not tested.
- **Seen to fail:** two entries ("retro 2: ...") in `tools/tests/seen_to_fail_ci_tests.py`, one per decider row, each
  putting `rejected` back with the replaced text asserted to occur exactly once; both fail the new test (run with
  `python3 -B`, PYTHONDONTWRITEBYTECODE=1: "2 mutations, 0 not caught").
- **Run alone:** `test_devstate.py` 74 tests OK; `test_check_ci_tests.py` 38 OK; `tools/check_ci_tests.py` 13 run, 1
  listed; `board.py validate` valid (62 tickets); `check_private.py files` exit 0.

## Round 2 fix

Review 12 (finding 1, `change`) and test 13 (`fail`, rows B1 to B10) on 95c0f98 found the same kind as test 10's two
notes in round 1: this is its second failure, so the design changed (finish skill, step 2), and no case was added to the
old one.

- **What all failures have in common:** the checker read the workflow as lines of text and counted a line of the right
  form wherever it stood, while whether that line runs, and whether its failure turns the run red, depends on what is
  around it: the shell (`exit 0`, `false`, `set +e`, a function or alias named `python3`, a heredoc, a quoted string,
  `if false`), YAML (an `env:` value, a plain value continued on the next line), the job (`needs:`, an earlier step that
  writes `$GITHUB_PATH` or checks out another commit) and the workflow (`on:`). A list of what is bad around a line is
  never complete: every disqualifier added in round 1 was one more case of a deny-list.
- **The design change: an allow-list of one known-good shape** (`tools/check_ci_tests.py`, docstring and
  `tools/README.md`). A test counts only when its command is the whole `run:` value of its own step, a plain scalar on
  one line of an exact form; in a job whose keys are only `runs-on: ubuntu-...`, `timeout-minutes: N` and `steps:`,
  whose every step is a bare `actions/checkout@v4` or such a one-line `python3` run; in a workflow whose top-level keys
  are only `name`, `on`, `permissions`, `jobs` and whose `on:` is exactly a bare `pull_request:` and `push:` to
  `branches: [main]` (a bare `workflow_dispatch:` may be added). Any multi-line `run: |` or `run: >` block that names a
  test fails with a fixed sentence, as does a job that names a test but is not of the shape (the sentence says which:
  a `needs:`, another key, a line that is not a step key, a step of another shape). The plan decision's condition 5
  (`continue-on-error:`, `if:`, `shell:` anywhere fail outright) is kept.
- **`needs:` decided: none, not even on a test job.** A job that needs another is skipped when that one fails or is
  skipped; on a red run that is harmless, but allowing it would make the guard check each needed job's shape and
  trigger as well, a second shape for an order `ci.yml` does not use.
- **Not in scope, named in the docstring:** what the repository's own code does when a counted step runs it (a tool
  run before a test could change the tree; it is reviewed like any code), and whether GitHub requires the job's check.
- **`ci.yml` reshaped:** every test command is its own one-line step (the two `run: |` blocks of the `board` job split
  into four steps), and `python3 tools/check_private.py --self-test` moved from the `private` job to the `board` job,
  because the `private` job's checkout has `with:` (`fetch-depth`, `ref`) and a multi-line step, so it is not of the
  counted shape. The self-test makes its own repositories and needs neither. The `private` job keeps the two scans.
  Job time: the self-test took 47 s here under load; in CI the whole `private` job took 28 s (run 50310341030), so the
  `board` job grows from about 2 min to about 2.5 min, against its 5-minute limit.
- **Members tried** (`tools/tests/test_check_ci_tests.py`, class `RefusesWhatCannotRun` and two new `Refuses` cases;
  50 tests): B1 `exit 0`; B2 `set +e`; B3 `false`; B4 heredoc; B5 a multi-line `echo "..."` and `: <<'X'`; B6 `if false;
  then ... fi` on one and on two lines, which is also the review's case; B7 the line as an `env:` value; B8 seven
  trigger sets (only `workflow_dispatch`, only push, only pull request, push to another branch, a `paths:` filter, the
  flow form `[pull_request, push]`, no `on:`); B9 `needs: private`; B10 `python3() { :; }` and `alias python3=true`; a
  plain value continued on the next line (`|| true` below it); a step before the test that writes `$GITHUB_PATH`, runs
  `python3 -c` or runs `date`, and a checkout `with: ref:`. B11 of test 13 (a test line followed by `true`) is no longer
  counted either, being in a block: refused, on purpose.

Seen to fail: `PYTHONDONTWRITEBYTECODE=1 python3 -B tools/tests/seen_to_fail_ci_tests.py`: "unchanged copy: 45 tests,
OK", "61 mutations, 0 not caught". New rows, each failing the test named:

| Broken version | Test that failed |
|---|---|
| round-1 checker (95c0f98, swapped in whole), one row per case: B1 to B10, the continued plain value, the step before | the case's own test in `RefusesWhatCannotRun` or `Refuses` (12 rows) |
| a multi-line block that names a test not refused | `test_a_line_that_continues_the_one_before`, `test_b1_exit_0_before_the_line` |
| a folded `run: >` block not read as a block | `test_a_folded_run_block` |
| a line deeper than a step key skipped | `test_a_plain_run_value_continued_on_the_next_line` |
| only the test's own step checked, not the steps before | `test_a_step_before_the_test_that_can_change_what_runs` |
| `needs:` allowed | `test_b9_needs_on_the_job` |
| the triggers not checked | `test_b8_triggers_without_pull_request_or_push_to_main` |

The round-1 rows for comments, `name:` lines, the run-line disqualifiers, glob discovers and the self-test command were
re-anchored on the new code; the round-1 rows for backslash continuation and the folded-block refusal became the
multi-line and folded rows above. The script now reads the round-1 checker with `git show 95c0f98:...`, so it needs the
history (not a `--depth 1` clone).

Run alone on the fix: `test_devstate.py` 74 OK; `test_check_ci_tests.py` 50 OK; `check_ci_tests.py` "13 run, 1 listed",
and `--table` 14 rows (board steps 2 to 13, deploy step 2, one listed); the rest below.
`python3 -B -m unittest discover -s tools/tests` 220 tests OK (136 s, alone); `board.py validate` valid (62 tickets);
`check_private.py files` exit 0 (the usual warning that the private list is not on this clone).
