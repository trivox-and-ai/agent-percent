---
ticket: AP-34
stage: compliance
role: compliance
result: clear
commit: 2bf37a40107a0fd9901fa83475b29928e12e0542
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 27852
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The change adds a guard and tests and carries no token, no personal data and nothing that needs a licence. No money.
Clear.

## What was done

Read the ticket, the first look (`03-compliance-plan.md`) and `git diff base...HEAD` with the records. Ran
`python3 tools/check_private.py commits base..HEAD`. Searched the added lines for token prefixes, login-file keys,
home paths, addresses and mail addresses.

## Evidence

- `check_private.py commits base..HEAD`: exit 0. It warned that the private list is empty here, so names and streets
  were not checked by the tool; I checked the added lines by hand and found none.
- The only token-like text is the name of a token prefix in prose and a key name used as a search word in a test
  command. Neither is a value.
- The tests spell the home path in two pieces, so no user name is written; they feed the hook text only and never open
  the token file.
- The denial message names the cause and the safe command (`gh auth status`) and repeats nothing from the call.
- The first look asked to confirm that tests and records hold no real token or login name: confirmed. The `hosts.yml`
  name match was accepted there and stays so.
- New places for data: none. `tools/board.py` now reads file names (not contents) from local and remote-tracking
  branches through `git ls-tree`; the numbers are not logged or sent. The ticket counter, the finish skill text and the
  new item in AP-16 hold no private data.

## Decisions and open points

Notes, not blocks:

- The hook's docstring says what it does not stop; the open gap of printing a token variable with `env` or `printenv` is
  now an item of AP-16, which covers it.
- The private list is empty on this machine, so the name check of the tool is weak here; the maintainer fills it with
  `tools/check_private.py install`.

## Workflow observations

None for compliance.
