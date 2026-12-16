---
ticket: none (admin session 2026-12-16-pm-before-pick)
stage: compliance
role: compliance
result: clear
commit: 0b3b562bb218db5fc35190aba7fb0cf7b9e2fe60
model: claude-sonnet-5-5
tokens_out: total 22852
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. Text-only change to a rule, a workflow paragraph, an agent description, a skill step and session records. No data, credential, licence or money is touched.

## What was done

Read `git diff base...HEAD` in full (seven files, including the earlier compliance and review records) and ran the private-value check over `base..HEAD`. Grepped the added lines for addresses, home paths, tokens and numbers.

## Evidence

- `python3 tools/check_private.py commits base..HEAD` exited 0, with a warning that the private list is missing or empty, so names and streets were not checked. Read by hand: no person, address, token or log in the diff.
- The pm works on a clone of `main` and reads board files, requests and run records, all already public. Its record goes into `runs/<KEY>/`, which is already published. No new place where data is written, sent or shown.
- Nothing with a licence or platform terms is added; nothing spends money.
- The change adds a step and loosens no rule, guard or gate; no admin request is needed.

## Decisions and open points

- Note: the maintainer fills the private list (`tools/check_private.py install`), so the name check can run.
- Note: the reviewer's wiring points (foreman path without a merge, pm record path) are process matters for the reviewer, not compliance.

## Workflow observations

An extra opus pm run before each pick costs tokens; the change limits it by skipping the run when nothing changed.
