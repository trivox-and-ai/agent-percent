---
ticket: AP-41
stage: compliance
role: compliance
result: clear
commit: 0f0a84bc2572235cbd098fd1ebfd989832fb4186
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 35285
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. The change guards the start of the public show and moves it to its own clone of main. It adds no new place where personal data, a credential or outside data is written, sent or shown. No licence, terms or money are added.

## What was done

Read the ticket, the first look (`02-compliance-plan.md`), the earlier second look (`05-compliance.md`) and `git diff base...HEAD`: guard, `show`, `serve.py`, `show-checkout`, the unit file, the hook, CI, the READMEs, and the merged-in decisions and requests. Did not open `show.env`, `credentials/` or any environment file.

## Evidence

- `tools/check_private.py commits base..HEAD`: no finding, but it warned that the private list is missing or empty, so names, streets and the like were NOT checked. A search of the added lines for email addresses, phone numbers and home paths found only the throw-away test identity (an example.org address) in the test fixtures.
- Unit file: `%h` paths and a reference to the environment file, no value. `show-checkout`: clones over https with no credential and refuses an address carrying `@`. No secret in any argument, no echo of the environment. Refusals name paths from `~`.
- The hook only reads the tool path and a git config and logs nothing. The guard's test-show exception needs both a non-public port and a non-public lab name; `serve.py` reads the port as strictly as the guard.
- The first look's conditions are met: no environment content in the READMEs or records, fixtures use throw-away repositories.
- Merged-in material from the other branch: the CV decisions and the ntfy decision hold no email, phone or topic name; the phone number is stated as not shown; the RULES.md and CLAUDE.md exceptions match those decisions. The README now carries the live page's public address (the VPN service's address, with a random network part), published by the maintainer's decision `2026-12-15-the-readme-links-the-live-page.md`, which records what was checked first.
- Licences, money: nothing added. ntfy.sh is only decided here, with no code, account or cost in this change.

## Decisions and open points

Notes, none blocking:
- The branch carries the other branch's merge (CV and ntfy decisions, many board tickets, RULES.md and CLAUDE.md exceptions, the README link). Not AP-41's; it rides into main. The reviewer should know.
- The private list is still missing, so no name can be found; covered by `admin/requests/2026-12-14-private-list.md`.
- The guard is advisory against the same Unix user; the real wall is AP-23.

## Workflow observations

Merging a sibling ticket's branch into a ticket branch widens the second look and the pull request.
