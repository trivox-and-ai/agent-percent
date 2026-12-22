---
ticket: AP-69
stage: review
role: reviewer
result: merge
commit: 3ae24e80f4026b4a819548c299f0f0c4f9e4ea6f
model: sonnet
tokens_in:
tokens_out: total 43705
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Every Definition-of-Done item is proven by a run I repeated on this commit. No blocking finding. The live board itself is AP-63's to show, as the ticket says.

## Definition of Done

1. Full pages of the longest descriptions (open, closed, one branch): `BoardStatusSize` tests pass; `seen_to_fail.py` shows the script of 2455557 failing all three. Proven.
2. A larger answer is still refused: the limit and no-end tests pass; their broken versions are caught. Proven.
3. Wrong column for old branches, and more old branches than a run may ask about beside a new one: `BoardStatusMemory` (19 tests) pass; the broken versions (order by name, memory unread, branch outside the page taken as none) are caught. Proven.
4. A fixed word `large` apart from `api`: `test_too_large_has_a_word_of_its_own...` passes, two broken versions caught. Proven.
5. Calls an hour: `HEAD_CALLS = 1`, three calls a run, 36 an hour as before; the decision file says the numbers of the 2026-12-18 decision do not change; the test `test_no_run_asks_more_than_three_times` is caught when the limit is removed. Proven.
6. Run by hand against the real repository with its own state folder: I ran it myself. Proven.

## Evidence

- Tests, two parts side by side on this commit: `BoardStatusMemory` + `BoardStatusInputs` 19 tests OK (65 s); the other eight BoardStatus classes 33 tests OK (65 s).
- `python3 -B runs/AP-69/seen_to_fail.py 1/2` and `2/2` side by side: 26 and 26 broken versions, 0 not caught, both exit 0 (52 in all, as the build record says).
- The merge of main into the branch changed `test_show.py` and `ways.py`; the BoardStatus tests above were run after it, so the build run is not the only evidence.
- By hand: the clone has no origin, so the job answered `unreadable (origin)` and wrote a failed file (nothing else). I added the public origin to my clone and ran it with a new state folder beside the clone and `AGENT_PERCENT_BOARD_STATE`: `board status: read 11 branches`, exit 0. The folder was mode 700; `columns.json`, `known.json` and `lock` mode 600. Columns: AP-46, AP-57, AP-69 in-review; `known.json` held four branches. Three GitHub requests at most; the live state folder was not touched.
- "What would make me revisit" of `04-plan-decision.md`: no line came true. `large`/`limit` has not been seen live (the fix is not deployed); GitHub's `updated_at` behaviour is not contradicted by anything I ran; at most three ticket branches are pushed now.
- Not tried: the page of the live site, GitHub's real 65,536-character limit (taken from the decision, stated there as not measured).

## Findings

- Note: `admin/requests/2026-12-21-automatic-clean-up.md`, `board/backlog/*` renames and comments, `STATUS.md` and `board/README.md` are the pm's re-ranking from `01-pm.md`, not the code fix; they are bookkeeping that no DoD item needs but they are documented in the run record and harmless.
- Note: the hand-run proof needs an `origin` remote in the clone; a checker with a bare clone gets `unreadable (origin)`. Not a defect of the job.
- Note: the deadline is looked at before each wait, so a run can end about 9 s late (build record names it; the unit stops at 150 s).
