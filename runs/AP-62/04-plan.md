---
ticket: AP-62
stage: plan
role: planner
result: done
commit: 0a5e25588eda93a95ab00e3aa17c64480c425b08
model: sonnet
tokens_in:
tokens_out: total 75750
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Two faults, one rule each. **(1) One vocabulary of stages and roles, kept in three places (`tools/devstate.py`,
`docs/workflow.md`, `docs/templates/run-record.md`) and compared by tests.** `close` becomes a stage and `coordinator`
a role; the template names every stage. **(2) CI accounts for every committed `test_*.py`.** A small checker,
`tools/check_ci_tests.py`, lists the files Git tracks and fails on any that the workflow neither runs nor names, with a
reason, in one committed list of files CI does not run. The checker is itself tested, and its step prints file names only.

Read for this plan: the ticket, `runs/AP-62/01-pm.md` to `03`, `runs/AP-53/01-plan.md` (shape), `docs/workflow.md` (the
path and the plan stage), `.github/workflows/ci.yml`, `tools/devstate.py` (`STAGES`, `ROLES`, `WORKFLOW`, `DECIDED`,
`STEPS`), `tools/tests/test_devstate.py` (the stage test and the workflow-table test), the template, the head of
`infra/prod-server/test_deploy_live.py`, and the `--self-test` of `board.py` and `check_private.py`. No code is changed
by this plan and nothing heavy is started.

## Decisions

1. **`coordinator` becomes an accepted role.** Reason: the close stage (row 13 of `docs/workflow.md`, `/ticket move
   <KEY> done`) is run by the coordinating session, which is neither an agent file nor the `foreman`. AP-54's record is
   truthful (`role: coordinator`), so the vocabulary is what is wrong. Refusing the value would mean rewriting a
   committed record (never done) or a role that lies, and the Lab could not name the one stage only that session runs.
   It is added to `ROLES` only. `ROLES` is a closed list of words the page may show, and it stays closed. This is not
   a loosening of a guard: nothing that is refused today and unsafe becomes accepted; the value is a plain word.
2. **The vocabulary stays closed, as the code has it.** Each list is a tuple tested with `in`; an unknown value is still
   refused and still shown as `(hidden)`.
   - `STAGES` (15): the 14 today plus `close`. `decision` (the decider's half of the Plan row, `DECIDED`) stays, and the
     template now names it.
   - `ROLES` (12): the 11 today plus `coordinator`. The roles in the records under `runs/` are `compliance`,
     `coordinator`, `decider`, `developer`, `planner`, `pm`, `reviewer`, `supervisor`, `tester`: all accepted after the fix.
   - Nothing opens to free text, and nothing accepted today is refused. No value must stay refused for the records.
3. **CI uses an allow-list, never a deny-list.** A test file passes only if it is positively found: named in a run line
   of the workflow, run through a named `--self-test`, or listed with a reason. A file the checker has never seen
   fails. `infra/prod-server/test_deploy_live.py` is the one entry of the not-run list.

## The change, per Definition of Done item

### DoD 1: `test_devstate.py` passes on the branch and failed on 20f3ea2 with `['close'] != []`

- **Change.** `tools/devstate.py`: add `"close"` to `STAGES` (between `deploy` and `retro`, the path's order) and
  `"coordinator"` to `ROLES`. Map `WORKFLOW["Close"]` to `"close"` (it is `None` now); the table test needs every stage
  mapped once. Add a `STEPS["close"]` line (moves the ticket to done once it is live; next step `retro`, verdict
  `closed`) and change `deploy`'s steps to `("close", "live and healthy")` and `("build", "rolled back")`, expected
  step `close`. Nothing else in the file changes.
- **Check (the tester, in its own clone).**
  1. On the base commit: `python3 -B tools/tests/test_devstate.py` fails with `['close'] != []` (67 tests, 1 failure).
     Seen to fail.
  2. On the branch the same command passes.
  3. `begin` with `close` and `coordinator` is accepted, shown by the test of item 2 through the test's own fake
     state folder, never by the live command (it would write the real private state).

### DoD 2: every `stage:` and `role:` of a committed record is accepted; roles are tested too

- **Change.** In `tools/tests/test_devstate.py`, next to the stage test, add
  `test_every_role_of_the_run_records_is_accepted` (glob `runs/*/*.md`, read the `role:` line of the frontmatter,
  `assertTrue(roles)`, `assertEqual(sorted(roles - set(devstate.ROLES)), [])`). Both tests read only the frontmatter
  block (between the first two `---` lines), so a `stage:` or `role:` line in a record's body cannot count. A pair
  test: every `(stage, role)` seen in the records passes the same check `begin` makes, through the existing harness.
  The test prints only unknown values that are plain words; any other is reported as `(not a plain word)`.
- **Check.** With `coordinator` taken out of `ROLES` in a scratch copy, the new role test fails with
  `['coordinator'] != []`; with the fix it passes. The tester also puts a scratch record with `role: nobody` in a
  temporary copy of `runs/` and sees the test fail, then removes it.

### DoD 3: the template names every stage; a test compares the three lists

- **Change.** `docs/templates/run-record.md`, the `stage:` comment, in the path's order with `close` and `decision`:
  `product-review | architecture | design | test-intent | plan | compliance-plan | plan-decision | decision | build |
  compliance | review | test | deploy | close | retro`. A `role:` comment is added the same way only if the template has
  one (the build checks). New test `test_template_workflow_and_devstate_name_the_same_stages` in `test_devstate.py`:
  the template's stage set, the set of `devstate.WORKFLOW` values plus `devstate.DECIDED` keys (the existing table
  test already ties `WORKFLOW` to the rows of `docs/workflow.md`), and `set(devstate.STAGES)` must be equal, both ways.
- **Check.** Seen to fail twice: on the base template (`['close', 'decision']`) and with `close` deleted from the
  template in a scratch copy. Passes on the branch.

### DoD 4: CI runs `tools/tests/test_devstate.py` on every pull request and push to `main`

- **Change.** `.github/workflows/ci.yml`, job `board`, a new step after "The live CV screen's setting": run
  `python3 -B tools/tests/test_devstate.py`. The workflow already triggers on `pull_request` and on `push` to `main`.
  About 25 s here, so the job stays inside its 5 minutes (AP-12); the build record gives the step's time in CI.
- **Check.** Before the merge, the tester reads the workflow and runs the step's exact command from a fresh clone with a
  clean environment (`env -i` with only `PATH` and an empty temporary home folder), to catch a test that passes only on
  this server (`/proc`, the user's Git settings, state folders). After the pull request is open, the CI log shows the
  step passing. If CI lacks something the test needs, that failure is the finding: the test makes its own world, it is
  never skipped.

### DoD 5: a CI step fails on a `test_*.py` that is neither run nor listed

- **Change.** A new `tools/check_ci_tests.py` (standard library only) and a list `.github/ci-not-run.txt`.
  - **Files that exist:** `git ls-files -z`, every path whose last segment matches `test_*.py`, anywhere. Git, not the
    file system, so an ignored scratch file is not counted and a committed one cannot be missed.
  - **What the workflow runs:** the text of `.github/workflows/ci.yml` without comment lines and `name:` lines. A file
    counts as run only on one of three proofs, each a plain substring test: (a) its repository-relative path appears
    (`python3 infra/prod-server/test_checks.py`); (b) its directory and its exact file name both appear on one
    `discover -s <dir> -p <name>` line; (c) it is in a fixed table of self-tested files, each paired with the command
    that runs it, and that command appears in the workflow: `tools/tests/test_board.py` with
    `tools/board.py --self-test`, `tools/tests/test_check_private.py` with `tools/check_private.py --self-test`.
    A bare name elsewhere, or a glob pattern such as `-p "test_*.py"`, is not a proof, so a wildcard cannot hide a
    file; it needs the file named.
  - **The not-run list** `.github/ci-not-run.txt`: one `path: reason` per line, `#` lines ignored, a reason of at least
    20 characters. Its one entry: `infra/prod-server/test_deploy_live.py: needs the real user service manager and the
    real container daemon, does nothing without AGENT_PERCENT_LIVE=t24, runs by hand for about half an hour` (the
    file's own docstring says the same).
  - **It fails, one line each,** on: a test file neither run nor listed; a listed file that does not exist; a listed
    file that the workflow also runs (the list must not rot); an entry without a reason or with a short one; a
    self-tested file whose command is missing from the workflow; an unreadable list or workflow. Otherwise exit 0 and
    one line: `every test file is run or listed: N run, M listed`.
  - **`tools/tests/test_check_ci_tests.py`** builds a throwaway Git repository in a temporary folder (test files, a
    workflow, a list) and drives the tool on it: each failure kind, the three proofs, a wildcard that must not count,
    and a pass. The workflow names it as a direct run line, so the checker also covers its own test.
  - **The CI step**, job `board`, before "The board is valid": `python3 tools/check_ci_tests.py`.
- **Check (the tester, in its own clone; each seen to fail, then restored).**
  1. Delete the `test_devstate.py` step from `ci.yml` in the working copy: the checker exits 1 and names
     `tools/tests/test_devstate.py`. Restore: exit 0.
  2. In a scratch clone, add and `git add` an empty `tools/tests/test_zzz_new.py`: exit 1, it is named. List it with a
     reason: exit 0. Nothing is pushed.
  3. Each other failure kind, by `python3 -B tools/tests/test_check_ci_tests.py`; the tester also sees that test fail
     against a checker with one of its checks removed (the tester picks which).
  4. On the branch, the real repository: exit 0, and the counts match the table below.
  5. The CI run on the pull request shows the one-line result (the build record quotes it).

### DoD 6: CI is green, and the build record names every `test_*.py` and the CI step that runs it

- **Change.** The build record carries a table of every committed `test_*.py` (18 on 0a5e255 plus the new
  `tools/tests/test_check_ci_tests.py`): the file, and the CI step that runs it or its list entry. The checker has a
  `--table` option that prints `path<TAB>how` and nothing else, so the table comes from the tool and cannot drift.
- **Check.** The reviewer compares the table with `git ls-files` and the workflow; the tester reads CI on the pull
  request: green.

How each file is run on 0a5e255 (the checker must reproduce this): `tools/board.py --self-test` runs
`tools/tests/test_board.py`; `tools/check_private.py --self-test` runs `tools/tests/test_check_private.py`;
`discover -p` runs `test_usage_guard.py` and `test_show_checkout_hook.py`; direct lines run
`services/runner/test_show.py`, `infra/monitor/test_monitor.py`, `infra/prod-server/test_show_checkout.py`,
`test_checks.py`, `test_readme_commands.py`, `test_cv_live.py` and `test_deploy.py`; the new step runs
`tools/tests/test_devstate.py`; `test_deploy_live.py` is listed.

## The new CI step prints file names only (compliance's note)

- `check_ci_tests.py` reads three things: the Git file list, `ci.yml` and the list file. It never reads
  `os.environ`, never runs a command with a secret in it, and never prints a workflow line, only repository-relative
  paths of test files and its own fixed sentences. A failure prints `<path>: <fixed words>`, never an exception's text
  (it catches `OSError` and prints the file name and a fixed word).
- The workflow step has no `env:` and no secret.
- The unit test matches every failure's output against a pattern of paths and fixed words, and puts a made-up value in the
  environment (`AP62_CANARY`) to see that it appears in no output. The tester sees this test fail against a version
  that prints the workflow line.
- The build record quotes failing output only from these fixed sentences and from the one assertion line of the red
  `test_devstate.py` (trimmed, so no path of the reader's home folder is included).

## Order of the build

1. Red first: add the role test, the template test and the checker's tests, and record each failing on the base.
2. Fix `devstate.py` and the template: green.
3. Write the checker and the list; add both steps to `ci.yml`.
4. Run every test file of the table once (all light: no browser, container or show), `board.py validate` and
   `check_private.py`. Commit with explicit paths.

## Risks and limits

- **`test_devstate.py` may pass here and fail in CI** (it reads `/proc`, runs Git, uses user paths). Mitigation: the
  clean-environment run above. If CI alone fails, the test builds its own world; no skip is added.
- **Substring matching is a convention, not a YAML parser.** It can be fooled by a path inside a `run:` line that never
  executes (an `echo`, an `if: false`). Accepted: the workflow is reviewed code in the same pull request, so the checker
  guards against forgetting, not against sabotage. Comment and `name:` lines are excluded so a mention cannot count.
- **Not covered:** a step skipped by an `if:` (none has one), a test function that is never collected, tests outside
  `test_*.py` names (the convention is the only way the checker finds tests; it is written in the checker's
  docstring), and whether the one listed file is ever run by hand. AP-36 (the regression suite) owns where the full
  regression runs.
- **`close` changes the Lab's expected step after `deploy`** (now `close`, then `retro`). A test or page text that
  assumed `deploy` then `retro` is found by the full run of `test_devstate.py` and by a grep of `services/` and `docs/`;
  the build propagates it (RULES 7) or records what it deferred in `STATUS.md`.
- **CI failing is not shown on `main`.** The failures are seen in the tester's clone, where nothing is pushed.
- Light work only: the slowest command is the 25 s test; the job stays well inside 5 minutes.

## Workflow observations

- The stage and role lists lived in three places with one test comparing two of them; this ticket adds the third. The
  `/run` skill's stage map, when it exists, should join the same test.
- A ticket that adds a test file should add it to the workflow in the same change; after this ticket the CI step makes
  the omission fail where it is made.
