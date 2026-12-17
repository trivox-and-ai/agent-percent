---
ticket: AP-33
stage: compliance
role: compliance
result: clear
commit: b7714952cf9b449f8ae4c918c8cf5681b25014ed
model: sonnet
tokens_out: total 22980
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Round 4, after the merge of `main`. Nothing private and nothing without a licence gets out. The merged text of `infra/prod-server/README.md` names only the setting, never its value. Clear.

## What was done

- `git diff base...HEAD` read as a whole. `python3 tools/check_private.py commits base..HEAD`: exit 0, but it warned that the private list is missing or empty, so names and streets were not checked by it (see notes).
- `git diff 2282a81 HEAD` shows changes in `infra/prod-server/` (deploy script and its tests) that come from `main`, not from this ticket: they are absent from `git diff base...HEAD`, so they are not this change. `services/web/` is unchanged since the last clear round, so the CV code, page and routes are what the earlier rounds checked.
- `infra/prod-server/README.md`: the only addition against `base` is one paragraph, the optional `AGENT_PERCENT_CV` setting (a folder outside every clone), with the statement that its value is never written down. No path, address or value.
- `services/web/README.md`: one sentence on `/cv/text`, `/cv/email.png` and `python3 live/cv.py check`. No value.
- Own search of `runs/AP-33`, `cv.py`, and the README for address-like and phone-like strings: only dates and the build record's refusal samples (obviously made-up number forms, not repeated here). No address as text.
- Screenshots `cv-1366.png`, `cv-390.png`: checked in the previous round (made-up person, employer and address; the address as a picture, as the decision allows). Unchanged by the merge.
- Licences and money: nothing added since round 3; no dependency, font, service or spend.

## Evidence

Search and diff commands above; the set of changed files outside `board/` and `runs/` is the same as in `07-compliance.md`, plus the README paragraph.

## Findings

Blocking: none.

Notes:
1. The checker's private list is not installed in this clone, so its name and street patterns did not run. The earlier rounds' manual reading and the searches above found nothing; the maintainer may run `tools/check_private.py install` on the real clone.

## Decisions and open points

None.

## Workflow observations

The merge brought many unrelated run records into the diff against `base`; only the README conflicted, and the merge kept both sides.
