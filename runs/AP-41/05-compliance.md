---
ticket: AP-41
stage: compliance
role: compliance
result: clear
commit: 0941e623fc5c6996fba344e90ba624e03ea5db9d
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 32416
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. The change moves the show to its own clone of main and guards its start; it writes, sends or shows no personal data, credential or outside data in any new place. No licence, terms or money are involved.

## What was done

Read the ticket, the first look (`02-compliance-plan.md`), the diff `base...HEAD`, the guard, `show-checkout`, the unit file, the hook, the READMEs and the build record. Did not open `show.env`, `credentials/` or any environment file.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: no finding, but it warned that the private list is missing or empty, so names, streets and the like were NOT checked. A manual search of the AP-41 files for emails, phone numbers, addresses and home paths found none.
- Unit file: only `%h` paths and `EnvironmentFile=%h/show.env`; no value. `show-checkout`: clones over https and refuses a repository address carrying `@`, so no token in the URL; no secret in arguments; never prints the environment file. Refusals name paths from `~`, not the user.
- Hook `show_checkout.py` only reads the tool path and a git config; it logs nothing.
- Guard and `show`: the test-show exception needs both a non-public port and a non-public lab name, so it cannot take the public page or remove the public lab. `stop` leaves the public lab alone from a development checkout.
- Conditions from the first look: README and build record say never to `cat` the environment file and show only paths and measured downtime; fixtures use throw-away repositories. Done.
- Results are copied, not moved, and nothing published is deleted; the old folder stays (same data twice on one disk, a separate decision).
- Licences, money: nothing added.

## Decisions and open points

Notes, none blocking:
- The branch carries a merge of `agent/board-lab-screens` (CV decisions, board tickets, a `RULES.md` exception for the CV contact details). That is the maintainer's decision of admin session 2026-12-15, recorded in `docs/decisions/`; the decision files hold no email or phone values and say the phone number is not shown. It is not part of AP-41 and rides along into main; the reviewer should know.
- The private list is still missing; until the maintainer fills it, the scan cannot find names. Already covered by `admin/requests/2026-12-14-private-list.md`.
- The guard is advisory against the same Unix user; the real wall is AP-23.

## Workflow observations

Merging an unmerged sibling branch into a ticket branch mixes two tickets' changes in one pull request and widens the second look.
