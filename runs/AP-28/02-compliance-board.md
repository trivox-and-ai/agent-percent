---
ticket: AP-28
stage: compliance
role: compliance
result: clear
commit: 895f81a1ef97f2869ae274d8a0648d7bde0b373d
model: sonnet
tokens_out: total 26227
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The change is documents and board files only: the maintainer's decision, the forge request, AP-49, the pm record and ticket comments. Nothing private is written, and no licence or money is decided by an agent.

## What was done

Read `git diff base...HEAD` (13 files) and `runs/AP-28/01-pm.md`. Ran `python3 tools/check_private.py commits base..HEAD`: no findings, but it warned that the maintainer's private list is missing or empty, so names and streets were not checked. I also searched the added lines for addresses, e-mail forms, key material, tokens and links: none.

## Evidence

- The forge request names no address, user or key. It says the key and address go to the server's `credentials/` or private configuration only, and that only "done" is written in the repository. That is the right place.
- AP-49 requires the forge's address, user and key to be read only from private places, a fixed unreachable line without the address, and no project credential on the forge. These are design asks for its own compliance-plan look.
- The forge request is filed as a human action (money, account, credential) and AP-49 is `blocked_by` it. The `admin/requests/` answer field is left empty, as it should be.
- The decision file loosens the limit "one ticket in build at a time". It cites the maintainer's answer in the admin session, so this is not an agent loosening a gate.
- The session record quotes the maintainer's own words. They contain no personal data.
- No licence or platform terms are added. The forge's cost is left to the maintainer, with a named ceiling to be set by them.

## Decisions and open points

Notes, not blocks:
- The private list is empty on this clone, so the name check did not run. Not made worse by this change.
- The background agent that runs `show think 15` while the maintainer is connected is a model spend on the live show. The maintainer asked for it, and the runs are short and one at a time. Whether its output (the page's thoughts) is moderated before it is shown is for the AP-25 and AP-28 looks.
- AP-49 will move the code of a commit and evidence files to another machine: check this in its plan look (what the forge receives, and that logs coming back carry no address).

## Workflow observations

The private-list warning shows on every look from a fresh clone. The retro may want the tool to say where the list is read from.
