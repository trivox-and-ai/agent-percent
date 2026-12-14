---
ticket: AP-13
stage: review
role: reviewer
result: merge
commit: 523bb7317bd2c1cde430742083f8f36f45f87c14
model:
tokens_in:
tokens_out: total 29735
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Reviewed commit 523bb7317bd2c1cde430742083f8f36f45f87c14. Every Definition-of-Done item is proven; no blocking finding.

## What was done

Definition-of-Done items:

1. Tester agent with fresh context: `.claude/agents/tester.md` (writes own cases first, runs them in copies, records pass or fail, does not read the review). Proven by reading; the existing `03-test.md` is a real record by it.
2. `finish` skill runs reviewer and tester, merges without asking when both agree and CI is green: `.claude/skills/finish/SKILL.md` steps 2 and 6 (`--match-head-commit`, no `--admin`), backed by `docs/decisions/2026-12-14-merge-without-asking.md` and the matching `RULES.md` line. By reading.
3. `move <KEY> done` refuses without latest review `merge` and latest test `pass`: `check_records` in `tools/board.py`; test `test_move_to_done_refuses_without_a_passed_review_and_a_retro`. Ran the suite: 23 tests pass.
4. Refuses when non-records changed after the checked commit: `changed_since`; tests `test_move_to_done_refuses_code_that_changed_after_a_check`, `test_only_documents_and_evidence_count_as_records`, `test_move_to_done_refuses_a_check_without_a_real_commit`.
5. `ready <KEY>` repeats the checks: `Board.ready` (done column, clean tree, `check_records`); test `test_ready_needs_a_closed_ticket_and_a_clean_tree`.
6. Each refusal has a test seen to fail first: `runs/AP-13/evidence/tests-before.txt` and `records-test-before.txt` show failures; `tests-after.txt` shows a pass.
7. What still goes to the maintainer: written in the merge-without-asking decision (RULES.md section 4 items, a loosening pull request, a park, three rounds without agreement) and in the skill.

## Evidence

- `python3 -m unittest discover -s tools/tests`: 23 tests, OK.
- `python3 tools/board.py validate`: board is valid, 13 tickets.
- `python3 tools/board.py move AP-13 done` on the clone: refused because the Definition-of-Done boxes are unticked (expected before closing).
- Read the record-pattern test: it covers names such as `STATUS.md.py`, `CHANGELOG.md/x.md`, `runs/AP-1/run.py`, `board/hook.sh`, `.claude/rules/RULES.md`; all refused. Commit values `--output=x`, 40 zeros and `HEAD` are refused. A non-UTF-8 record gives a one-line refusal.
- Searched `runs/AP-13`, `.claude`, `docs/decisions`, `README.md` and the new admin request for private paths and addresses: none found.
- The merge rule change in `RULES.md` has a maintainer decision in `docs/decisions/`, so it is not a loosening without a decision.

## Decisions and open points

Findings:

- Note, `tools/board.py` RECORDS: `docs/decisions/*.md` and `admin/**.md` count as records, so they can change after a review without a new check. A decision file could in principle loosen a rule after the check; this is the stated design but is worth a thought in the retro.
- Note, `.claude/skills/finish/SKILL.md` and `tester.md` are verified only by reading; no command can prove them.

No blocking findings.

## Workflow observations

The earlier records (`02-review.md`, `03-test.md`) name an older commit; the fix commits needed new checks, which is what this record gives.
