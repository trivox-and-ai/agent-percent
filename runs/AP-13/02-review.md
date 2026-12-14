---
ticket: AP-13
stage: review
role: reviewer
result: merge
commit: 753c1018d7173838efaf63b3fa5145939d6a2846
model:
tokens_in:
tokens_out: total 31184
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Reviewed commit 753c1018d7173838efaf63b3fa5145939d6a2846. Every Definition-of-Done item is proven and no finding is blocking.
Two notes.

## What was done

Read the ticket, the diff against `origin/main`, the build record, `tools/board.py`, its tests, the tester and reviewer
agents, the `finish` skill and the decision record. Ran the tests and tried to break the tool.

## Evidence

Definition of Done:

| Item | Proof |
|---|---|
| Tester agent, fresh context, own cases, pass or fail | `.claude/agents/tester.md`: told not to read reviews, to write cases before running, to record `pass` or `fail` with `commit:` (by reading) |
| `finish` runs reviewer and tester, merges when both agree and CI is green | `.claude/skills/finish/SKILL.md` steps 2 and 6, `--match-head-commit`, no `--admin` (by reading) |
| `move done` refuses unless latest review is `merge` and latest test is `pass` | `check_records` in `tools/board.py`; test `test_move_to_done_refuses_without_a_passed_review_and_a_retro`; I ran it |
| Refuses when non-record files changed after the checked commit | `changed_since`; test `test_move_to_done_refuses_code_that_changed_after_a_check` covers review and test |
| `ready` repeats the checks on the committed branch | `Board.ready`; test `test_ready_needs_a_closed_ticket_and_a_clean_tree` |
| Each refusal has a test seen to fail first | `runs/AP-13/evidence/tests-before.txt` shows 7 failures on the old code, including `ready` exiting 2; `tests-after.txt` shows 22 pass |
| What still goes to the maintainer is written down | `docs/decisions/2026-12-14-merge-without-asking.md` |

What I tried:

- `python3 -m unittest discover -s tools/tests`: 22 tests, OK.
- Throwaway repository with a review and a test record that have no `commit:` line: `move AP-1 done` is refused with
  "names no known commit". No crash.
- The tests cover a non-hash commit (`--output=x`), an unknown hash, `HEAD`, a record that is not UTF-8, a stale
  review and a stale test, and code slipped in after the close.
- Searched the added files for private paths and personal data: none. The decision record names roles only.
- Checked that docs match the code: `board/README.md`, `docs/workflow.md`, `CLAUDE.md`, `STATUS.md`, the run-record
  template and the admin session note all say the same. The admin session names the rule change.

## Decisions and open points

Findings:

- note, `tools/board.py` line 22: `RECORDS` lets anything under `board/`, `runs/`, `admin/` and `docs/decisions/`
  change after a check, so an executable file placed there would not be noticed. This is low risk, since those
  folders hold text, but it is a gap in "only records changed".
- note, `board/in-review/001-AP-13.md`: no Definition-of-Done box is ticked yet. The `finish` skill ticks them after
  review and test, so this is expected.

## Workflow observations

The tool cannot prove that different agents wrote the review and the test. The build record already says so.
