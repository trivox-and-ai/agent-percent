---
ticket: AP-18
stage: compliance
role: compliance
result: clear
commit: 59af298f35a30dc19c74acdc6d35424802258905
model:
tokens_out: total 25880
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. Since the look at 2070487 only records, three agent and skill texts, the board ticket and the run-record template changed; no service code, no new data path.
The private-value check ran with an empty private list, so names were checked by reading only.

## What was done

- `python3 tools/check_private.py commits base..HEAD`: no finding; warning that the private list is missing or empty.
- Read the diff 2070487..HEAD: `reviewer.md`, `tester.md`, `finish/SKILL.md`, the ticket's checkboxes, the template, records 16 to 19 and the retro.
- Searched the new records for home paths, addresses, mail-like text, hosts, secrets: only the local address and test hostnames built as attacks; no person, no key.

## Evidence

- `git diff --stat 2070487..HEAD -- services tools runs/AP-18/evidence`: empty, so nothing that sends, writes or shows data was added.
- The agent texts tighten (unproven evidence is rerun, an unrun item fails the test, processes stopped by number). The finish text lets a tester run one instance of its own; it stays local, no outside call, and the text says to wait for AP-36 before sharing names.
- The template loses an empty field; no data.
- Tester records 18 and 19: tables of cases and counts; the one open item (a real browser) is stated as not run, not claimed.
- No new dependency, licence, platform term or money. The first looks' asks (07, 12, 16) are not reversed.

## Decisions and open points

- Note, as before: the maintainer should fill the private list (`tools/check_private.py install`) so names can be checked by pattern.
- Note: the finish text allows a tester to stop and restart the shared service; this is a process matter for the reviewer, not private data.

## Workflow observations

- The empty private list keeps weakening the pattern check; it is worth an admin request if none exists.
