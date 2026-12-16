---
ticket: AP-44
stage: review
role: reviewer
result: merge
commit: 7f0c69b393b04ee8cbc3695f2a46281ffcfd8eea
model: sonnet
tokens_out: total 30148
started: 2026-12-16
ended: 2026-12-16
---

## Summary

All four Definition-of-Done items are proven; the change is small, matches the maintainer's decision and loosens the gate only as that decision says. No blocking finding.

## What was done

Definition of Done:
1. Files equal to main are ignored; a test merges a checked change and was seen to fail on today's code: `test_ready_ignores_a_file_that_came_unchanged_from_main` run by me against the base `tools/board.py`: FAILED; on the branch: passes.
2. Other changes still refuse (edit, differing from main, deletion, absent both sides, Definition-of-Done change, mode, symlink, index): subtests a to h in `test_ready_still_refuses_what_main_does_not_hold`; the build record lists a broken version per subtest. Not rerun by me (see Evidence).
3. No `origin/main` or no common commit: `test_ready_counts_every_change_without_a_checked_main` (three cases), code returns an empty set on any git error.
4. `board/README.md` paragraph and `.claude/skills/finish/SKILL.md` step 6 sentence are present and match the code.

## Evidence

- `python3 -m unittest tools.tests.test_board.BoardTest` (nice) on 7f0c69b: 31 tests OK. `board.py validate`: valid, 43 tickets.
- Base code with the new ready test: failure, as the item requires.
- Read the diff of `tools/board.py`: only `origin/main` is used, no fetch, paths pass to git after `--`, working tree compared with `git diff M --`, untracked files excluded. I found no bypass beyond the residual the README and the decision already name (ticket resets its own file to main's version).
- Private-data scan: the private list is empty on this machine, so names were not checked by the tool; I read the diff and saw no secrets, paths or personal data.
- Not rerun by me: the per-subtest broken versions; I rely on the build record for them.

## Decisions and open points

The loosening is backed by `docs/decisions/2026-12-16-ready-ignores-files-from-main.md` and the admin session record.

Findings (notes, not blocking):
- note, `runs/AP-44/04-build.md`: says STATUS.md `last_updated` was bumped, but STATUS.md is not in the diff (its date already reads 2026-12-16); wording only.
- note, `tools/board.py` `from_main`: trusts `refs/remotes/origin/main` as locally present, which an agent could move with `git update-ref`; the README says the tool does not fetch, and the decision covers the gate; no normal work does this.

## Workflow observations

Full test suite is slow (about 130 s for this class on a shared machine).
