---
ticket: AP-21
stage: compliance
role: compliance
result: clear
commit: e212920e5da1175bcc1d566535d5d01fa326d654
model: sonnet
tokens_out: total 48015
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The change is static text and CSS on one page, tests, six screenshots and records. Nothing private, no new
request, cookie, storage, image, asset or service, no money. The four conditions of the first look are met.

## What was done

Read the ticket, `05-compliance-plan.md`, `06-plan-decision.md`, `13-build.md` and `git diff base...HEAD`. Looked at all
six screenshots. Ran `python3 tools/check_private.py commits base..HEAD`: no finding, but it warns that the private list
is missing on this server, so names and streets were not checked by it. I read the diff for them by eye and found none.
Commit authors are the project's noreply address.

## Evidence

Conditions of the first look:
1. People tests: moved to AP-50 (blocked by a request); no record of a watcher exists in this diff. Met, nothing to
   publish.
2. Screenshots: six, of the page alone, no browser frame, title, path, tab or private address. `/cv` shows only the
   two public links and the licence footer, no email. The `/lab` shots show ticket keys and titles that are already the
   public board. Met.
3. Fixture picture: the live shots show a black canvas, "waiting for the first attempt"; no game footage. The generated
   fixture is written to an ignored folder and removed; `index.html` gets no image. Met.
4. Ticket comment: quotes the maintainer's notes as already written, names no person. Met.

Other places data goes: the new scripts talk only to `127.0.0.1` (loopback page server and local Chrome devtools); no
home path, token, address or argument secret in them. The page statement says "its author" with no name and no "Doom".
Only the footer's existing Freedoom licence link is external. Board and STATUS edits are text about tickets; one new
bug ticket (AP-53) and comments hold no personal data.

## Decisions and open points

Notes, not blocks:
- The private list is missing on this server, so the pattern check cannot see names. Already a known condition.
- The build record names `agent-percent-show` unit and the port 8018 of the local show: service names and a loopback
  port, not private values.
- `lab-390.png` shows the Lab list running off the window; a layout fault the build reported for its own ticket.

## Workflow observations

None.
