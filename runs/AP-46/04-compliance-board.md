---
ticket: AP-46
stage: compliance
role: compliance
result: clear
commit: e59b8a098452e4513372cee716d771cd21d39533
model: sonnet
tokens_in:
tokens_out: total 30291
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Text-only change: re-ranking, the rolling-release decision with its admin session, the workflow line, rewritten tickets and run records. Nothing private, nothing new written, sent or shown, no licence or money. Clear. One rule is loosened in effect, by the maintainer's own decision, and is recorded.

## What was done

Read `git diff base...HEAD` (47 files), the decision file, the admin session record, the workflow change, the epic change, and the added text of AP-35, AP-12, AP-16 and AP-37. Ran `python3 tools/check_private.py commits base..HEAD`.

## Evidence

- `check_private.py commits base..HEAD`: exit 0, but it warns that the private list is missing or empty, so names, streets and the like were NOT checked by the tool. This is a standing condition, not made worse here.
- By hand over added lines: no home path, address, host name, phone, email, URL with a credential, token or secret. The word "token" appears only in token-count fields and in check records.
- Quotes of the maintainer in the session record and decision are product feedback, with no personal data.
- No new place where data is written, sent or shown: no code, no workflow, no hook, no tool changed (`.claude/`, `tools/`, `.github/` untouched).
- No new dependency, asset, service or spend. The rolling release uses the deploy of AP-24 that already exists; AP-46 installs it, and any cost or account for that is its own ticket's concern.
- Rule check, "does any of it loosen a rule, guard or gate": no hook, guard or `RULES.md` line changed. In effect the decision of 2026-12-17 (maintainer, named session record) drops the idea of a release held back until a full regression passes. The test-levels decision of 2026-12-14 still says "only the commit that passed the full regression is released". The maintainer decided this in the admin session, so it is not an agent loosening. The conflict is not hidden: AP-35 is rewritten to decide where the full regression runs, STATUS.md line 55 records the deferral, and AP-12 says nothing holds a deploy back until AP-35 decides. The deploy already ran after each merge (AP-24), with health check and rollback. AP-16 "stops releases" is read as stopping the deploy timer, which only tightens.

## Decisions and open points

- Result clear. No change is required.
- Note: the test-levels decision of 2026-12-14 is contradicted until AP-35 supersedes it; the deferral is recorded, so this is acceptable, but AP-35 should not wait long, since every merge now reaches viewers with only the pull-request level of tests.
- Note: the private list is missing on this machine, so names are not machine-checked; the maintainer fills it with `tools/check_private.py install`.

## Workflow observations

- The tool's warning about the empty list is easy to miss; a check that runs without its list could count as clear. The retro may consider making it fail in `commits` mode.
