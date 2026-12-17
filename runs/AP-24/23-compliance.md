---
ticket: AP-24
stage: compliance
role: compliance
result: clear
commit: 7b25d255eb3fb2dadf4fe6664ed61faa32ad1200
model: claude-sonnet-5-5
tokens_out: total 27328
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. Fourth look, on the round 4 change. Since my record 18 (commit b7942b8) the diff is records, two board tickets and
test-only changes; no new place where data is written, sent or shown. No licence, platform-terms or money doubt.

## What was done

Read the ticket, records 06 and 18, and `git diff b7942b8 HEAD` (AP-24 and AP-49 tickets, build record 11, records 19 to 22).
Ran `python3 tools/check_private.py commits base..HEAD`: exit 0, with a warning that the private list is missing in this
clone, so the tool did not check names. A grep of the whole added diff for home paths, addresses, e-mail shapes, key
shapes and secret words found only test stand-in values built from split strings (fake host, home, address, login and
token used to prove they never reach output) and the loopback address.

- The move of the `deploy install` real-manager clause to AP-49 is a wording move in two ticket files; nothing private.
- The conditions of 06 (snapshot folder mode 700 and removed on every exit, settings file mode 600 with no echo on failure,
  no host or URL in the probe log or stand-in) still hold; code is unchanged since record 18 apart from tests.

## Evidence

- `git diff --stat b7942b8 HEAD`: 8 files, none under `infra/` or `services/`.
- `check_private.py commits base..HEAD`: exit 0 (list missing, warning above).

## Decisions and open points

Notes, not blocks:
- The private list is missing here; the CI `private` job should cover names.
- `.damaged` files stay in the deploy's state folder, unpublished, until a person looks.
- `/deploys` stays public with fixed fields only.

## Workflow observations

The first look's limits table covered output, not damaged input; rounds 1 to 3 each found one more input shape.
