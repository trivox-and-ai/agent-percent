---
ticket: AP-62
stage: review
role: reviewer
result: change
commit: 95c0f98bf4ff1d02f5c730975d952594b0bb0612
model: sonnet
tokens_out: total 38224
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Change, one blocking finding. All six Definition-of-Done items hold and were re-run on this commit. The new CI guard (`tools/check_ci_tests.py`) can be got around by a shell construct inside a multi-line `run:` block, and neither its file nor a decision names that limit.

## What was done

Read the ticket, the diff against `base` (13 files outside `runs/`), the build, compliance, review and test records, then re-ran the code. CI run 50310341030 on this commit: success. The earlier checks (08, 09, 10) name 886d670; commit 8f79001 changed `tools/devstate.py` and its test after them, so I ran those again myself.

## Evidence

Definition of Done:

1. `test_devstate.py` passes, and failed on main with `['close'] != []`: I ran it on this commit, 74 tests OK. The failure on main is quoted in 07-build.md and was seen again in 10-test.md (case 7). Proven.
2. Every `stage:` and `role:` of a committed record is accepted, and a test covers both: `test_every_record_names_its_stage_and_role` passes; the mutation script drops `coordinator` and a role-less record and each is caught. Proven.
3. The template, the workflow path and `STAGES` name the same stages, `close` included: the diff shows `close` and `decision` in the template; `seen_to_fail_ci_tests.py` ran 45 mutations, 0 not caught, among them `close` taken out of the template. Proven.
4. CI runs `test_devstate.py`: `ci.yml` has the step; the pull request's CI log (10-test.md) and run 50310341030 are green. Proven.
5. A CI step fails on an unaccounted test file: on a clone I ran `check_ci_tests.py` with `test_devstate.py` commented out of the workflow (rc 1, names the file), with a new empty `tools/tests/test_new_empty.py` (rc 1, names it), with a deep `x/sub/test_deep.py` (rc 1), and with the list entry's reason emptied (rc 1, "not of the shape"). On the real tree: `13 run, 1 listed`, rc 0. Proven.
6. CI green, and the build record lists every file and its step: run 50310341030 success; 07-build.md carries the table (the checker's `--table` gives 14 rows, matching tracked files per 10-test.md). Proven.

Re-run on this commit: `test_devstate.py` 74 OK, `test_check_ci_tests.py` 38 OK, `check_ci_tests.py` rc 0, `seen_to_fail_ci_tests.py` 45 mutations 0 not caught, `board.py validate` valid (62 tickets), `board.py --self-test` OK.

Trying to break it (step 3), on a clone of this commit:

- `run: "# python3 -B tools/tests/test_devstate.py"`: caught, rc 1.
- Same line in a multi-line block under `if false; then ... fi`: not caught, rc 0 ("13 run, 1 listed"). This is the finding below.
- `ci-not-run.txt` entry with no reason: caught, and the file it frees is reported as unaccounted.
- I made one slip: my first scratch directory failed to be created, so the first untracked-file and comment cases ran in my own clone. I restored the clone (`git checkout`, `git rm --cached`, removal of the scratch files); nothing outside the clone was touched and nothing was committed.

The one list entry (`infra/prod-server/test_deploy_live.py`) matches the ticket's expected entry.

## Findings

1. **Blocking.** `tools/check_ci_tests.py` (docstring lines 1-28, the line matcher `DIRECT`): a test line inside a multi-line `run: |` block counts as run even when a shell construct keeps it from running, for example `if false; then` around it, `exit 0` or `set +e` before it. I saw it pass with `rc=0`. The guard already rejects `if:`, `shell:`, `continue-on-error:`, `|| true` and `;` so as not to leave a red step unseen, so this is the same class of hole. The docstring's "Not in scope" list does not name it, and no decision in `docs/decisions/` allows it (the tester's note in 10-test.md names the limit, but a record is not the guard's own file). Fix: either refuse a test line that sits in a multi-line block with any other command line (the builder's choice), or name the limit in the docstring and in `tools/README.md`. Whichever is chosen, add a mutation to `seen_to_fail_ci_tests.py` and run the checks again on the new commit.
2. Note: the commit 8f79001 (retro proposals) changed `tools/devstate.py` and its test after compliance, review and test had named 886d670. I re-ran the affected tests here and they pass, but `board.py ready` will want compliance and test on the final commit; they need to be repeated for whatever commit follows the fix for finding 1.
3. Note: `docs/workflow.md` gains `planner` and `coordinator` role rows. They are needed by the roles-table test, so they are in scope.

Changed files none of the items needs: none found. `.claude/skills/finish/SKILL.md` and `STATUS.md` carry the close mark and the status line, which follow from item 2 and the repository's own convention.
