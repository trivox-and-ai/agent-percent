---
ticket: AP-27
stage: compliance
role: compliance
result: clear
commit: cc3635afd2b421bcd1dba9b13ddcb24aa336acc4
model: sonnet
tokens_out: total 33734
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. Since 2953601 (cleared in 06-compliance.md) only the review record, the test record and ten screenshots were added; no code or page changed.
The screenshots show a test picture ("FRAME A/B"), made-up story lines and two public links; nothing private.

## What was done

- Listed the diff 2953601..cc3635a: only `runs/AP-27/` files (07-review, 08-test, ten PNGs, plus 06-compliance).
- Read `08-test.md` in full: no absolute path, address, token or personal value; it names only local test ports and the clone's own results folder.
- Opened each of the ten screenshots: `rest-lab`, `rest-cv`, `cv-1366`, `live-1366`, `live-after-return-1366`, `live-base-1366`, `live-build-1366`, `phone-live`, `phone-lab`, `phone-cv`.
- Ran `tools/check_private.py commits base..HEAD`: no finding (it warned that the private list is missing or empty, so names and streets are not checked by it; I checked the pictures and text by eye).

## Evidence

- Lab and CV screens: a heading and a plain "being built" text; the CV screen has only the GitHub and LinkedIn links. No email, phone, photo or name is drawn.
- Live screens: a red or blue test frame, an invented story ("Run to the blue key first", "Try the east corridor", "Late idea"), a map, the Freedoom notice with licence link. No viewer chat, no real game footage, no terminal, no browser frame, no desktop, no address bar or tab titles.
- Phone shots: same content, no extra window content.
- The test left nothing running and did not touch the show service or port 8018, so nothing new was written or sent anywhere. The new files are the evidence the ticket intends to publish.
- Licence and money: nothing added; the Freedoom notice stays on the live screen as ADR-003 asks.

## Decisions and open points

- The conditions of 03-compliance-plan and the cleared 06-compliance stand; the test's break-and-fail cases (email, phone, image, mailto, third link) show the CV guards fail when they should.
- Note: the private-values list is empty on this machine, so the pattern check is blind to names; the by-eye check found none.
- Note (not a block): the test record's commit line is 2953601, which equals the code at cc3635a.

## Workflow observations

- None.
