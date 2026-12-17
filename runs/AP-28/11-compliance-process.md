---
ticket: AP-28
stage: compliance
role: compliance
result: clear
commit: 3a82df4d7b88f214d049649194bcb0d783cf5024
model: sonnet
tokens_out: total 22260
started:
ended:
---

## Summary

Clear. The change adds no data, no outside call and no new place where anything is written or shown. It tightens
two things (the tester's heavy-list rule, a board check) and loosens nothing.

## What was done

Read `git diff base...HEAD` (four files), the retro proposals 1 and 2, and the decision file the tester text cites.
Ran `python3 tools/check_private.py commits base..HEAD`: it found nothing but warned that the private list is
missing or empty, so names and the like were not checked (known, has an open request). Read the diff by eye for a
person, a path, an address or a secret: none. Ran the board test suite: 39 tests, OK.

## Evidence

- `.claude/agents/tester.md`: adds a duty to run heavy-list cases only when the caller says the slot is free, and
  to run one suite at a time. This restricts the tester; the decision file it names exists.
- `tools/board.py`: a loop over `runs/<KEY>/*.md` that refuses `move` when a record names another ticket. It prints
  the key and file name in the refusal, nothing else; no new write, log or send. A record with no `ticket:` line is
  passed over, which matches the old behaviour; an unreadable one is refused by `Document` as before.
- `tools/tests/test_board.py`: new test covering mismatch, damaged record and missing line, using the tool's own
  temporary board.
- `runs/AP-28/01-pm.md`: `ticket: AP-49` set to `AP-28`, a metadata fix; the record text is unchanged.
- No licence, platform term or money involved; nothing added from outside.

## Decisions and open points

Loosening: none. The tester text adds a limit; the board check adds a refusal and removes none. The `ticket:`-less
pass-through is not a gate that existed before, so nothing is relaxed.

Note: the compliance check on proposal 2 trusts `ticket:` as written; a record could omit the line to skip it. Not
worse than before, no action.

## Workflow observations

The private list is still missing, so the pattern check cannot see names; the by-eye reading covered that.
