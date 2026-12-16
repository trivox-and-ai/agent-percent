---
ticket: AP-44
stage: build
role: developer
result: done
commit:
model: sonnet
tokens_out: total 88748
started: 2026-12-16
ended: 2026-12-16
---

## Summary

`changed_since` now drops a path that git finds equal to the merge-base of `HEAD` and `refs/remotes/origin/main`. The
five conditions of the decider are met; each refusal subtest (a) to (h) has its own broken version, seen to fail.
Full suite: 88 tests OK; `board.py --self-test` 31 OK; `validate` and `check_private.py files` clean.

## What was done

Commits: `c28afc9` (code and tests), `d7c5ba5` (test fixture fix, see below), `c747f84` (documents).

**Code** (`tools/board.py`): `main_commit()` runs `git merge-base HEAD refs/remotes/origin/main` and returns the hash
or `None` (no fallback, no fetch). `from_main(names, untracked)` returns the names that are in M
(`git ls-tree -r --name-only -z M --`), not in `git diff --name-only --no-renames -z M --` (M against the working
tree) and not untracked. Any git error returns the empty set. `changed_since` subtracts it. `promised` is untouched.
No `hash-object`, no per-path read; paths reach git only after `--`.

**Conditions.** 1: only `origin/main`; the test with a local `main` ahead of `origin/main` refuses. 2: git's
comparison as written. 3: subtests (f) mode, (g) symlink, (h) `git rm --cached` of a file listed in the `.gitignore`
that M already holds (so the `.gitignore` itself is unchanged and only the index case is tested). 4: below. 5: below.

**Tests** (`tools/tests/test_board.py`, throw-away repositories on a branch `main`; `refs/remotes/origin/main` is set
with `update-ref`; the update is a real `git merge`; no absolute path or private value in a fixture):
`test_ready_ignores_a_file_that_came_unchanged_from_main`; `test_ready_still_refuses_what_main_does_not_hold`
(subtests a to h, each asserting the exact `AP-1: <file> changed after` or the Definition-of-Done message);
`test_ready_counts_every_change_without_a_checked_main` (no ref; ref with no common commit; a local main commit that
is not on `origin/main`); `test_an_uncommitted_edit_is_not_ignored` (`move done` with a working file that differs
from M while HEAD equals M).

**Documents.** `board/README.md` has a paragraph "What `ready` and `move done` compare" with the three statements of
condition 5 (the comparison; mode, deletion, symlink and index covered; the residual with the revisit clause named).
`.claude/skills/finish/SKILL.md` step 6 carries the sentence on updates from `main`. `STATUS.md` `last_updated`
bumped, `CHANGELOG.md` one line. Grep of `ready` over `docs/`, `tools/README.md` and `services/*/README.md` found
no other statement to change.

## Evidence

**Red on today's code** (board.py stashed, new tests run): `Ran 4 tests ... FAILED (failures=5)`. Failing:
`test_ready_ignores_a_file_that_came_unchanged_from_main`: `1 != 0 : refused: AP-1: tool.py changed after 02-compliance.md`;
and subtests (b), (d), (e), (h) of the refusal test, which on that code report a different reason (the update's
`tool.py` is listed too). Subtests (a), (c), (f), (g), the no-main test and the uncommitted test pass on today's code,
as they must for a gate that refuses everything; their failure is shown by the broken versions below. (Case (d) was
later changed, see below; the red run is from the first fixture.)

**One broken version per refusal.** Each was applied by hand as a temporary edit of `tools/board.py`, the test run,
and the file reverted with `git checkout -- tools/board.py`; nothing of it is committed. Command for each:
`python3 -m unittest tools.tests.test_board.BoardTest.<test>`.

| Subtest | Broken version | Result |
|---|---|---|
| (a) edited, differs from main | drop every path that is in M and still exists in the tree (content ignored) | `FAIL ... (case='a')`, `AssertionError: 0 != 1 : the command was not refused` (also (b), (f), (g), (h) fail) |
| (b) edited again after the merge | the same version | `FAIL ... (case='b')`, same assertion |
| (c) deleted on branch, present on main | also drop paths in M that are missing in the tree | `FAIL ... (case='c')`, same assertion (only (c)) |
| (d) absent on both sides | also drop paths not in M that are missing in the tree (the "exists in M" condition removed for deletions) | `FAIL ... (case='d')`, same assertion (only (d)) |
| (e) Definition of Done edited | `check_records` skips `promised` when `main_commit()` finds M | `FAIL ... (case='e')`, same assertion (only (e)) |
| (f) executable bit only | drop a path in M whose `git hash-object` equals `git rev-parse M:<path>` | `FAIL ... (case='f')`, same assertion |
| (g) symlink to equal content | the same hash version | `FAIL ... (case='g')`, same assertion |
| (h) `git rm --cached`, ignored copy equal | the same hash version | `FAIL ... (case='h')`, same assertion |

Other broken versions: `"refs/remotes/origin/main"` replaced by `"main"` fails all three cases of the no-main test
(the local-main case among them); `main_commit` returning `HEAD` when there is no ref fails "no ref" and "no common
commit"; `git diff M HEAD --` in place of the working tree fails the uncommitted test.

Final runs on `c747f84`:

```
python3 tools/board.py --self-test          Ran 31 tests ... OK
python3 -m unittest discover -s tools/tests Ran 88 tests ... OK   (nice, 146 s)
python3 tools/board.py validate             board is valid: 43 tickets
python3 tools/check_private.py files        no refusal (only the standing empty-private-list warning)
```

## Decisions and open points

- Case (d) in the first fixture used a file that `main` also held, which made it the same case as (c); the broken
  version for (d) passed. Found when the mutants were run, fixed in `d7c5ba5` (the ticket creates `fresh.py` itself and
  deletes it), then (c) and (d) each failed on their own version only.
- (h) uses the `.gitignore` of M (a file listed there, added with `git add -f`), not a `.gitignore` edit by the ticket,
  so that only the index case differs; a `.gitignore` edit would be refused for its own change.
- The broken versions are not kept as files (the raw failing output holds absolute paths, so it is summarised here and
  `check_private.py` would refuse it); the harness is the scratchpad script, not committed.
- The two bare 4-line mutants for no-main are not tied to a subtest letter; they cover condition 1.
- Not done, as instructed: tick, move, push. Tokens not reported by the harness for this run.

## Workflow observations

- A test "seen to fail on today's code" proves little for a refusal: four of eight subtests were green on the old code.
  Only a broken version per case shows them; the plan decision's condition 4 was right.
- The evidence hook refuses raw test output (home paths); records have to carry the summarised lines.
- A full `unittest discover` takes 146 s and exceeds the tool's 120 s foreground limit; run it in the background.
