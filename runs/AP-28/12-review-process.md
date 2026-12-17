---
ticket: AP-28
stage: review
role: reviewer
result: merge
commit: 3a82df4d7b88f214d049649194bcb0d783cf5024
model: sonnet
tokens_out: total 26613
started:
ended:
---

## Summary

Review of the process change from the AP-28 retro (proposals 1 and 2). Both applied changes match the retro's text,
the new check refuses and accepts as it should, and its test fails without it. No blocking finding; one note.

## What was done

Items (the retro's two proposals, no ticket DoD for this change):

- Proposal 1, tester.md step 3: the retro's sentences are present after "work nowhere else.", word for word (the
  paragraph is only re-wrapped). Proven by reading the diff against the retro table.
- Proposal 2, `check_records` refuses a record whose `ticket:` differs from the key, with a test: proven below.
- `runs/AP-28/01-pm.md` set to `ticket: AP-28`: seen in the diff, one line.

## Evidence

- `python3 -m unittest tools.tests.test_board`: 39 tests, OK (103 s).
- Test seen to fail: with `tools/board.py` restored from `base`, the new test fails ("0 != 1 : the command was not
  refused"); restored afterwards.
- Every record of every `runs/*/` folder read through `Document` with a scratch script: no read error, no mismatch
  (with the fix applied to 01-pm.md; on base only that one record mismatched, as the retro says).
- The test covers: mismatched ticket refused with the file named; a record with no frontmatter refused; a record with
  no `ticket:` line accepted. Quoted or odd values are compared as written, so a mismatch is refused, not skipped.
- Read RULES.md, docs/workflow.md and the finish skill for contradiction: none found.

## Decisions and open points

None blocking.

## Findings

- note, `.claude/agents/tester.md` step 3 and `.claude/skills/finish/SKILL.md` line 47: the skill tells the caller the
  tester "may run one test show", and the tester now needs the caller's word that the heavy slot is free. The skill
  does not tell the caller to check the slot first, so the two are consistent but the caller's duty is implied.
  Worth one clause at the next skill edit.
- note, `check_records` reads every `*.md` in the folder, including ones written after a stage; this is intended.

## Workflow observations

The new check uses `Document` on every record, so a damaged unrelated record now blocks closing; acceptable.
