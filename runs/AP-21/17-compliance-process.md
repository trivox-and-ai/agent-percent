---
ticket: AP-21
stage: compliance
role: compliance
result: clear
commit: 0121558bcd1b8508aa8184a376495b8767038948
model: sonnet
tokens_out: total 22476
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The change (retro proposals 1 to 5) carries no private data, no new licence or money, and loosens no rule, guard or gate.
Two of the five tighten what an agent may start.

## What was done

Read `git diff base...HEAD` (6 files) and ran `python3 tools/check_private.py commits base..HEAD`: exit 0, with the tool's warning that the
private list is empty on this clone, so names and streets were not matched; I read the diff for them by eye and found none.

## Evidence

- RULES.md section 6 and finish skill: the heavy slot must be named by whoever starts an agent; it goes to one agent at a time. The rule
  limits browsers, containers and shows. It tightens the 2026-12-16 decision (heavy jobs one at a time); it does not change it.
- Reviewer may get the slot after the test record: still one heavy job at a time, so within the decision.
- pm.md: items only a person can check go into a ticket of their own, blocked on a request. This keeps the board
  tool's close check intact and routes through the escalation path; no gate is loosened.
- AP-31 ticket: one more checkable item and a comment; names roles and run files only.
- Two browser scripts: they now refuse to run without a page server on a loopback port (exit 2) and, for the layout script, with a
  non-empty screenshot folder. Both address 127.0.0.1 only, send nothing out, write nothing new except the screenshots as before.
  The error text prints the port and folder path given, no secret.

## Decisions and open points

Loosening: none. Licences, platform terms, money: nothing added.
Note: the empty private list on this clone means the pattern check is weaker here; not made worse by this change.

## Workflow observations

None.
