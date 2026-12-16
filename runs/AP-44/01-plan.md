---
ticket: AP-44
stage: plan
role: developer
result: done
commit:
model: sonnet
tokens_out: total 58194
started: 2026-12-16
ended: 2026-12-16
---

## Summary

`check_records` stops counting a changed path when the working file is byte-equal to the same path at the `main` commit
the branch last merged. Everything else refuses as before; no `main` to compare with means no change in behaviour.
One function and its tests in `tools/`, plus two documents. Nothing goes to the maintainer.

## What was done

(Plan only; no code written.)

**Which main.** `Board.main_commit()`, no network, no fetch:

1. the ref `origin/main` if it exists, else the local `main`, else none;
2. `git merge-base HEAD <ref>`, which is the commit of `main` the branch last merged (or branched from);
3. if there is no ref, no common commit, or git fails: `None`, and `changed_since` returns every change as today.
   The ref may be stale (it moves only on a fetch); a stale ref is an older merge-base, so fewer files qualify and the
   tool errs toward refusing.

**When a path is ignored.** `changed_since` keeps its list of paths that differ between the checked commit and the
working tree. A path is dropped from it only when, at the merge-base commit M, the path exists and its blob id
(`git rev-parse M:<path>`) equals `git hash-object <working file>`. The working file is compared, not HEAD, so an
uncommitted edit that differs still refuses (`move done` runs before the commit; `ready` needs a clean tree anyway).
A path absent on both sides (not in M, not in the tree) is not dropped: the ticket's own deletion after a check cannot
be told from one that came from `main`, and a refused round costs less than a missed change. A path deleted on the
branch but present on `main` differs, so it stays. Executable bit and symlinks: the mode is compared with the blob
(`ls-tree`), so a mode change stays.

**What still refuses.** A file the ticket changes after its checks that is not equal to M; a file deleted on the branch
but present on M; a file absent on both; a file modified in a way that differs from M; a Definition-of-Done change
(`promised`, untouched, still compares the ticket text at the checked commit); all of it when M cannot be found.

**What the gate allows, what it does not stop, what covers that.** It allows a path whose content is exactly what
`main` already holds. It does not stop a file that `main` carries but whose checks `main` itself skipped, or a ticket
that edits a file to equal `main` for a path the ticket's own checks never read. `main` only receives work through a
pull request with CI green and the same compliance, review and test (RULES 3 and 5), so equal-to-`main` content has been
checked once; the decision's revisit clause (`docs/decisions/2026-12-16-ready-ignores-files-from-main.md`) names the
case where that fails. The check is a pure narrowing of what is ignored: the list of ignored paths is the one rule
above, nothing else is allow-listed.

**Tests** (`tools/tests/test_board.py`, `BoardTest`, throw-away repository: `new`, `reviewed`, `commit`; a `main`
branch is made with `git branch -M main` after the first commit, the ticket branch from it; the merge is a real
`git merge`). Each test builds the checked state, then changes things, then runs `move AP-1 done` or `ready`:

1. `test_ready_ignores_a_file_that_came_unchanged_from_main`: ticket branch is checked at commit C; `main` gets a new
   commit changing `tool.py`; the branch merges `main` (new HEAD). `ready` agrees. Seen to fail on today's code (it
   refuses `tool.py changed after ...`); run before the build.
2. `test_ready_still_refuses_what_main_does_not_hold`, subtests: (a) a file the ticket edits after its checks,
   unlike `main`; (b) a file that differs from `main` after a merge (ticket edited it again); (c) a file the ticket
   deleted but `main` still has; (d) a file absent on both sides; (e) the Definition of Done edited after the checks
   while a file from `main` was merged. Each is seen to pass on a deliberately broken version that ignores too much:
   with `main_commit` stubbed to return HEAD, (a) to (d) are ignored and the test fails (the mutation is applied by hand
   once, the result is put in the test record, then reverted).
3. `test_ready_counts_every_change_without_a_main`: no `main` ref (repository on `trunk`), and a repository with a
   `main` that shares no commit with the ticket branch (orphan); both refuse as today. Seen to fail on a version that
   falls back to HEAD or raises when no ref exists.
4. `test_ready_trusts_the_ref_origin_main_when_it_exists`: a bare clone as `origin`; the local `main` is behind; the
   comparison uses `origin/main`. Seen to fail on a version that reads only the local `main`.
5. `test_an_uncommitted_edit_is_not_ignored`: `move done` with a working file that differs from M though HEAD equals M
   still refuses. Seen to fail on a version that compares the HEAD blob.

The existing `test_move_to_done_refuses_code_that_changed_after_a_check` and `test_only_documents_and_evidence_count_as_records`
must still pass unmodified (they have no `main`, or one equal to nothing).

**Documentation.** `board/README.md`: one paragraph under `ready`/`move done` saying what is compared (the checked
commit against the working tree, minus paths equal to the `main` commit last merged, found from `origin/main`, else
`main`, without the network). `.claude/skills/finish/SKILL.md` step 6: an update from `main` needs no new round when
only files equal to `main` changed; any other change needs it. `STATUS.md` and `CHANGELOG.md`: one line each, bump
`last_updated`. Grep `ready` across `docs/`, `board/`, `services/*/README.md` for other statements to update.

## Evidence

Read: AP-44, the decision of 2026-12-16, the admin session, `tools/board.py` (`changed_since`, `promised`, `ready`,
`check_records`), the test helpers, the finish skill. `git branch -a` shows `origin/main` and local `main` both exist
here. No measured thresholds: the pass rests on equality of blob ids, not on a figure.

## Decisions and open points

- The decision and its loosening are the maintainer's, already recorded; nothing for `admin/requests/`.
- Absent-on-both counts as a change (conservative). The DoD item does not name that case; the reviewer may ask for
  the opposite, which would be a one-line change.

## Workflow observations

The ticket text says "`main` commit the branch last merged"; this plan reads that as `git merge-base`, so a branch
never updated from `main` compares with the commit it started from.
