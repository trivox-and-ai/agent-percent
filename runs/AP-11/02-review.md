---
ticket: AP-11
stage: review
role: reviewer
result: merge
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 59078
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Reviewed commit 70744bc on `agent/AP-11-review-and-retro` against `main`. Every Definition-of-Done item is proven,
except the last, which can only be proven by this review and the retro that follow.
No blocking findings; two notes.

## What was done

Read the ticket, the full diff `main...HEAD` and the build record. Ran the test suite and `board.py validate`
myself. Checked the gate logic by reading `check_records` and its test; searched the tracked files for leftover
pointers to a decision log, private paths and personal data.

## Evidence

Definition of Done:

1. One file per decision, `STATUS.md` holds none: proven. `docs/decisions/` holds 9 dated files (the 8 old log
   entries plus the new one); `git diff` of `STATUS.md` shows the whole "Decision log" section removed and replaced
   by a one-line pointer.
2. No document points at a decision log in `STATUS.md`: proven. `git grep -niE "decision log"` finds only the
   ticket's own text; `CLAUDE.md` (3 places) and `README.md` were updated to `docs/decisions/`.
3. Reviewer agent with fresh context records a verdict: proven by `.claude/agents/reviewer.md` (fresh context,
   verdict `merge | change | park`, record form) and by this record.
4. Supervisor agent writes the retro, each proposal ends settled: proven in definition by
   `.claude/agents/supervisor.md` and `.claude/skills/finish/SKILL.md` step 4 (applied, ticketed, sent to the
   maintainer, or dropped with a reason). The retro itself does not exist yet; it runs after this review.
5. Always-on rules tell a session to run both after a build: proven, `RULES.md` section 3 gained the line.
6. `board.py move <KEY> done` refuses without a `merge` review or a retro, test seen to fail first: proven.
   `runs/AP-11/evidence/gate-test-before.txt` shows the new test failing ("the command was not refused"). I ran
   `python3 -m unittest discover -s tools/tests`: 17 tests, OK. The test also covers a later `change` verdict
   after a `merge`, and a later `merge` after a `change`.
7. This ticket has itself passed the review and the retro: review supplied here; the retro is still to come. Not
   a finding, since it is the last step of the flow.

Other checks: `python3 tools/board.py validate` reports "board is valid: 11 tickets". No secrets, absolute home
paths, e-mail addresses or personal data found in the new files, `admin/sessions/` or `runs/AP-11/`. The review
and retro were not run on `credentials/`.

## Findings

Blocking: none.

Notes:

- note, `.claude/skills/finish/SKILL.md` step 2 and the ticket's last item: the skill says to tick only items the
  review proves, yet `move done` requires every item ticked, including "has itself passed the review and the retro",
  which can only be ticked after the retro. The order works (tick it after the retro, then close), but the skill
  does not say so. Seen by reading step 2 against step 5 and `board.py` line ~189.
- note, `tools/board.py` `check_records`: the gate accepts any file named `NN-review.md` with `result: merge`, so it
  cannot tell that a different agent wrote it. The build record already states this limit. Seen by reading the
  function; not tested further.

## Decisions and open points

Verdict `merge`. The retro should look at the two notes above.

## Workflow observations

The reviewer prompt asks for `git diff main...HEAD` while the build is committed but not yet moved to `in-review`
in the same commit as review; here the ticket was already in `board/in-review/`, so the flow matched the skill.
