---
ticket: AP-45
stage: compliance
role: compliance
result: clear
commit: 222c449466d05ad92b1fa7277e3c5f67f8634f56
model: sonnet
tokens_out: total 22695
started:
ended:
---

## Summary

Clear. Two files change by eight added lines and three removed, all wording of process rules. No data, credential, licence or money is involved.
No rule, guard or gate is loosened; each change adds a duty or narrows a permission.

## What was done

Read `git diff base...HEAD` (`.claude/agents/tester.md`, `.claude/skills/finish/SKILL.md`), the retro proposals 1 and 2 in `runs/AP-45/retro.md`,
and `docs/decisions/2026-12-16-one-heavy-build-light-beside.md` (exists). Ran `python3 tools/check_private.py commits base..HEAD`.

## Evidence

- `check_private.py commits base..HEAD`: no finding. It warned that the private list is missing or empty, so names and the like were not checked by pattern. I read the diff by eye: no person, address, token or private address.
- Diff matches proposals 1 and 2 of the retro word for word. The third change (the caller says whether the heavy slot is free; the test show only when it is) is the AP-28 review note.
- No new place where data is written, sent or shown. No new dependency, service or spend. The test show remains limited to its own lab name and port, never the live one.

Loosening check, one row per change:

| Change | Direction |
|---|---|
| Tester must run the decider's conditions that name it, or say why not | adds a duty: tightens |
| Broken versions applied by a committed script, exact-text, asserted once, listed with the failing test | adds a duty: tightens |
| Test show allowed only when the heavy slot is free, and the caller must say so | narrows an existing permission: tightens |

The tester's "or say in the record why not" is a recorded exception, not a skip of a gate; it matches the existing form of the decider's conditions (condition 10 of AP-45).

## Decisions and open points

- Notes only: the clause "the caller tells the tester whether the slot is free" depends on the caller knowing the slot's state; the decision file is the source, so nothing to change here. 
- The retro said the change would be applied "with its own compliance and review"; this record is the compliance part.

## Workflow observations

The private-list warning means name checks did not run on this machine; the diff has no names, so it did not matter here.
