---
ticket: AP-41
stage: compliance
role: compliance
result: clear
commit: 990539c3a3d475fc33b35030e149607f13a4f3b5
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 33926
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. Round 3 changes only how the cutover and its rollback are run (through the show's own checkout). It adds no new place where personal data, a credential or outside data is written, sent or shown, and no licence, terms or money.

## What was done

Read the ticket, the first look (`02-compliance-plan.md`), the second look of round 2 (`09-compliance.md`), and the changes since it: `show-checkout`, `services/runner/guard`, the hook, the unit file, the infra README and the tests. Did not open `show.env`, `credentials/` or any environment file.

## Evidence

- `tools/check_private.py commits base..HEAD`: no finding; it warned that the private list is missing or empty, so names and streets were NOT checked. A search of the added lines for email addresses, phone numbers, home paths and secret words found only the throw-away test identity (an example.org address) in fixtures and the word "token" in prose and counts.
- `show-checkout` clones over https with no credential and refuses an address carrying `@`; GIT_* variables are dropped; refusals name paths from `~`. No secret in any argument, no echo of the environment. The README tells the operator never to print `~/show.env`.
- The cutover writes a page-status log to a temporary file: HTTP codes and times only. The proofs go into AP-42's deploy record as paths and counts, not unit or environment content.
- The first look's conditions still hold: no environment content in README or records, throw-away repositories in tests, no token in the clone URL.
- Licences, money: nothing added.

## Decisions and open points

Notes, none blocking:
- The branch still carries the sibling branch's merge (CV and ntfy decisions, board tickets, README link); not AP-41's.
- The private list is still missing, so no name can be found; covered by `admin/requests/2026-12-14-private-list.md`.
- The guard is advisory against the same Unix user; the real wall is AP-23.

## Workflow observations

None.
