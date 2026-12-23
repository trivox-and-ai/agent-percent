---
ticket: AP-77
stage: build
role: developer
result: done
commit: 03b565bdc600e7ec54df94b331d8bcbef12ced97
model: opus
tokens_out: total 99252 (the continuing builder; the interrupted one is not counted)
started: 2026-12-22
ended: 2026-12-23
---

## Summary

The amended build of `runs/AP-77/04-decision.md`, condition 3, and the fifth item: the test page unit gets the test
exporter's markers folder, the live suite keeps the test exporter's timer on and requires `results_check` `ok` on its show
and page deploys. All 21 AP-77 broken versions fail; every offline test file naming a changed file passes after one
documentation fix. The live deploy suite and the install still need the heavy slot.

## What was done

**The interruption.** A first builder of this amended build lost its connection after three commits: the merge of
`main` (320e9e7, which brings AP-82: `dev-state.json` lives in the exporter's markers folder), the removal of a stale
board copy of AP-82 (705ab65), and the code (03b565b). It wrote no build record, and its test results were lost. This
session read the diff `8b8f49a..HEAD` against the amended ticket, ran every check again and wrote this record.

**Code (03b565b), as condition 3 asks:**

- `infra/prod-server/deploy`, `render()`: the unit whose text runs `services/web/live/serve.py` gets
  `Environment=AGENT_PERCENT_DEV_STATE=<test deploy state>/dev` in test settings only, the same line the exporter's unit
  gets. A live render returns before any extra line, so a live page unit names no folder and both take the default. The
  change stays in `deploy`, so its group stays `nothing`. No listing or second route was added to the page (compliance
  note 1).
- `infra/prod-server/test_deploy_live.py`: step 3b no longer stops the test exporter's timer; it checks the file beside
  the test markers, and a new `exporter_on(step)` checks that the timer is active and that nothing named `dev-state` is
  under the test checkout's results. Steps 5 and 6 assert `results_check` `ok` on the show and page deploy records, then
  call `exporter_on`. The suite's earlier output was not needed: the plain `ok` form is kept.
- `infra/prod-server/test_deploy.py`: the item 3 render test now excludes the page unit too; new tests for item 5
  (render of page and exporter, test and live halves), for step 3b, and for steps 5 and 6 with each `results_check` word;
  `OWN_CHANGE` holds this record.
- `infra/prod-server/seen_to_fail_deploy.py`: nine new broken versions (below) and one `NOT_MUTATED` row for the live
  `results_check ok` that only the heavy run sees.

**Documentation, this session.** `infra/prod-server/README.md` still said that a test install gives the exporter's unit
alone the markers folder; it now names the page's unit too (a4b15c2). `tools/tests/test_devstate.py` then failed on a
sentence the merge had left, naming `dev-state.json` and the show's results together; the sentence was split (c119a9b).
The other three documents of item 4 already drop the results path (AP-82 on `main`).

**Compliance notes of `06-compliance-plan.md`.** The page reads only the fixed file name; the page unit's line appears in
test renders only, with its live half seen to fail; nothing here writes or reads a drop-in, and no output prints a
drop-in value. No unit was installed, no drop-in written.

## Evidence

**Seen to fail.** `nice -n 10 python3 -B infra/prod-server/seen_to_fail_deploy.py AP-77` (load at start 3.00 1.92
1.62): unchanged copy, 11 tests OK; `21 mutations, 0 not caught`. The rows of the amended build:

| Broken version | Test that failed |
|---|---|
| AP-77 item 5: the page unit has no test markers line | `Devstate.test_a_test_render_gives_the_page_and_the_exporter_the_same_markers_folder_and_a_live_page_none` |
| AP-77 item 5: the page unit has a markers line in a live render | the same test (live half) |
| AP-77 item 2: a change to the page added to this change's own paths | `Devstate.test_this_changes_own_paths_restart_nothing_and_a_changed_exporter_unit_restarts_the_show` |
| AP-77 item 5: step 3b stops the test exporter's timer | `Devstate.test_the_live_suites_step_3b_keeps_the_test_exporter_on_and_finds_its_file_beside_its_markers` |
| AP-77 item 5: step 3b looks for the file in the test results | the same test |
| AP-77 item 5: the exporter's files under the test results not looked for | the same test |
| AP-77 item 5: the show deploy's results check not required ok | `Devstate.test_the_live_suites_show_and_page_deploys_require_results_check_ok_with_the_exporter_on` |
| AP-77 item 5: the page deploy's results check not required ok | the same test |
| AP-77 item 5: the exporter's timer not looked at in step 6 | the same test |

The twelve rows of the first build (items 1 to 3, `03-build.md`) failed again in the same run; item 2's row now adds the
timer to a list that ends with this record.

**Tests naming a changed file** (`git grep -l -F -e <base name> -- '*test_*.py'` over `git diff --name-only
origin/main...HEAD`), one at a time, `nice -n 10 python3 -B`, `test_deploy_live.py` not run:

| File | Load at start (1, 5, 15 min) | Result |
|---|---|---|
| `infra/prod-server/test_readme_commands.py` | 3.66 2.23 1.74 | 8 tests OK |
| `infra/prod-server/test_checks.py` | 3.44 2.21 1.74 | 58 tests OK |
| `infra/prod-server/test_cv_live.py` | 3.35 2.25 1.76 | 35 tests OK |
| `infra/monitor/test_monitor.py` | 3.10 2.27 1.77 | 73 tests OK |
| `infra/worker/test_pool.py` | 4.00 2.49 1.85 | 178 tests OK, 448 s |
| `tools/tests/test_board.py` | 3.39 3.56 2.65 | 42 tests OK |
| `tools/tests/test_check_ci_tests.py` | 3.09 3.48 2.67 | 51 tests OK |
| `tools/tests/test_check_private.py` | 3.37 3.53 2.69 | 159 tests OK |
| `tools/tests/test_devstate.py` | 3.62 3.67 2.88 | **FAILED (failures=1)**, see below |
| `infra/prod-server/test_deploy.py` | 3.87 3.73 2.92 | 152 tests OK, 772 s |
| `services/runner/test_show.py` | 4.06 4.19 3.77 | 352 tests OK |

The failure: `FiveDocuments.test_the_five_documents_name_the_markers_folder` (subtest `infra/prod-server/README.md`),
`AssertionError: True is not false : a sentence names the file and the results`. A real fault of the branch's README
(the merge's wording), not of load; fixed in c119a9b. After the fix: `tools/tests/test_devstate.py` (load 3.88 4.09
3.82) 92 tests OK; `infra/prod-server/test_readme_commands.py` (load 4.03 4.10 3.82) 8 tests OK;
`test_deploy.NoPush`, the class of `test_deploy.py` that reads this README (load 3.72 4.02 3.80), 1 test OK. One
invocation of mine named that test under a wrong class and stopped with an import error before any test ran; it is not
a test failure.

- `python3 tools/board.py validate`: `board is valid: 81 tickets`.
- `python3 tools/check_private.py files`: exit 0, with its warning that the private list is empty, so names are not
  checked by it. This record names no server path, user or host.

## Decisions and open points

- **Needs the heavy slot (the coordinator's, not done here):** `test_deploy_live.py` (H1), which shows the test
  exporter ran once with result `success`, its timer on through steps 5 and 6, both `results_check ok` lines, and its
  clean-up of both test units and their drop-in folder; and the live install, the poll after the merge that installs and
  switches on the timer (H0). The live `results_check ok` assertion was seen to fail offline only, as the decision
  allows; it was not seen to fail live.
- `origin/main` has moved on by process and board commits since 320e9e7; the finish skill merges it before the push.
- The live drop-in must never hold `AGENT_PERCENT_DEV_STATE` (decision condition 6); nothing here writes it.

## Workflow observations

- A lost connection between the code commit and the build record left a commit no record vouched for; every check had
  to be run again (about 35 minutes of tests on this machine). A builder that writes a short record right after its
  code commit, filled in as checks finish, would lose less.
- A merge resolution can break a documentation test of another ticket (here AP-82's sentence rule); the full search for
  tests by base name caught it, the plan's own list would not have.

## After the build (coordinator)

Main merged in before the push (883d0c3): it brings process text, records and board files only, none of them a file this
ticket changes, so the builder's pre-push run stands. `test_deploy_live.py` (H1) and the live install (H0) need the heavy
slot and are given to the tester between two think runs.

## Round 2 (coordinator)

Review 10 said `change`: the reviewer's clone was made before the test record 09 (with the live suite H1) was
committed, so it saw no H1 evidence. That kind of fault: a check that needs another check's record got a clone without
it. Members of the kind tried: compliance needs none, and the tester's clone needs only the build. The fix is the order:
commit every record before the next clone. Changes: README sentence that `deploy install` switches a stopped timer on
again (review note 2), `blocked_by: AP-82` cleared (note 5). The unit comment (note 3) is left, because a change to a
`.service` file restarts the show. It is not yet in STATUS.md (compliance 11, note 1): the coordinator adds it to
the stale-comment item on the next process branch after this merge, so that no change to a non-record file follows
the checks.

Pre-push run again, one file at a time at `nice -n 10`, beside a think run; all passed.

| File | Load | Tests | Result |
|---|---|---|---|
| `infra/prod-server/test_readme_commands.py` | 3.02 | 8 | OK |
| `tools/tests/test_devstate.py` | 3.02 | 92 | OK |
| `tools/tests/test_board.py` | 3.40 | 42 | OK |
| `tools/tests/test_check_private.py` | 4.36 | 159 | OK |
| `infra/prod-server/test_cv_live.py` | 3.13 | 35 | OK |
| `services/runner/test_show.py` | 3.21 | 352 | OK |
| `infra/worker/test_pool.py` | 3.60 | 178 | OK |
| `infra/prod-server/test_deploy.py` | 4.44 | 152 | OK |
