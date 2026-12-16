---
ticket: AP-43
stage: review
role: reviewer
result: merge
commit: 51f4bdc3d18356bbb28a1919018120ffc26b0486
model: sonnet
tokens_out: total 35006
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Merge. The change (`git diff base...HEAD`, three commits) has three parts: the finish skill's two rule changes
(CI before checks; a deferred proof moves into a ticket's Definition of Done), a new guard in `tools/board.py`
(an empty `model:` or `tokens_out:` in the latest compliance, review or test record is refused by `move done` and
`ready`), and AP-27's deploy record. Nothing loosens a gate: all three tighten. No blocking finding.

## Definition of Done (judged against the three proposals; the AP-43 retro file is not in this clone)

| Proposal | Proof |
|---|---|
| 1. Checks wait for CI (`SKILL.md` step 1) | Text present; a red CI is a failed build, no check starts on a commit CI has not passed. A rule in prose, no code to run. |
| 2. Empty model or tokens refused | `board.py` lines 246-248; `README.md` table updated; `finish/SKILL.md` drops the "when model is empty" clause. Tests run: both new tests pass; the full suite (90 tests, 105 s) passes. |
| 3. Deferred proof moves into a ticket whose work runs it | Text present in `SKILL.md`, first paragraph. A rule in prose. |
| AP-27 deploy record | Read in full; internally consistent (3 down samples of 118, 07:54:09 to 07:54:11, matches "3 to 5 s"; update.exit 0; hashes equal before and after). Nothing private: paths are `~`, the public name is not printed. I could not check the claims against the live server. |

## Evidence

- Full tools suite, `nice`, in the clone: 90 tests OK.
- Mutation: in a copy, replaced the guard condition by `if False:`. The two new tests then fail (7 subtest failures). The check was seen to fail.
- Latest-only: `test_ready_looks_only_at_the_latest_record_of_a_stage` passes; an older empty record does not block.
- `check_private.py commits base..HEAD`: no finding (the private list is missing, as on every run; covered by an existing request).
- `grep` of `runs/`: older records with empty `model:` exist (AP-41, AP-42). They matter only if such a record is the latest of its stage for a ticket still to be closed.
- Not read: the AP-43 retro and its run records (no `runs/AP-43` in the clone), so the "three proposals" were taken from the commit messages and the changed text.

## Findings

- note, `tools/board.py` 246-248: the guard hits any open ticket whose latest record has an empty model or token field, for example this record until the caller fills it in. That is intended; the finish skill tells the caller to fill both.
- note, `runs/AP-27/13-deploy.md`: the deploy figures cannot be re-run from here; they rest on the record.
- note, the commit 51f4bdc message names only proposal 2; proposals 1 and 3 are in 139aaca. Fine.
