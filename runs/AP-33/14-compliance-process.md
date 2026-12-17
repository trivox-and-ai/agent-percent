---
ticket: AP-33
stage: compliance
role: compliance
result: clear
commit: 9842fb77df317f91d91f20eef6c99fd37cb44728
model: sonnet
tokens_out: total 24015
started:
ended:
---

## Summary

Process change on the branch `agent/process-ap33-retro`: three wording edits in `.claude/skills/finish/SKILL.md`. Nothing private, no licence or money, no new place where data is written or shown.
None of it loosens a rule, guard or gate; all three tighten.

## What was done

- Read `git diff base...HEAD`: one file, 8 insertions, 4 deletions, the same text as retro proposals 1 to 3 of `runs/AP-33/retro.md`. The second commit is a merge of `origin/main`.
- Ran `python3 tools/check_private.py commits base..HEAD`: exit 0. It warns that the private list is missing, so names and streets are not checked (known; the maintainer has an open request). The patterns found nothing.
- Read the added text for a person, a secret or an address: none. It names only commands (`gh pr checks <number> --watch`, `board.py validate`), roles and paths.

## Evidence

- Proposal 1: CI is waited for with `gh pr checks --watch`, exit code as the gate, and the build record names the run. Stricter than before.
- Proposal 2: merge `origin/main` and run `board.py validate` before each push. This is not "merge another unmerged branch into a ticket branch" (the rule just above forbids that, and `main` is not one). It adds a check.
- Proposal 3: the plan's checks must be runnable by the tester, and a command that a hook refuses is not one. The decider checks its conditions against the hooks. The hooks themselves are unchanged (the diff touches no file in `.claude/hooks/`). Stricter.
- The `gh` command carries no secret in its arguments.

## Decisions and open points

- Loosening: none. No guard, hook, gate or rule is removed or relaxed, so no admin request is needed.
- Note: step 2 still says the three checks run on one commit; this change does not alter the heavy-slot ordering. Not a block.

## Workflow observations

The private list is still missing, so this scan could not check names. Already covered by an open request.
