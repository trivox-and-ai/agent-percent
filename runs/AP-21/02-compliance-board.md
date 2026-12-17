---
ticket: AP-21
stage: compliance
role: compliance
result: clear
commit: b0636939d6fead4481c2a1809afcac6bdc1c889b
model: sonnet
tokens_out: total 23641
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The change is text only: the rewritten AP-21 ticket, the product review record, an admin request and its session note, and STATUS.md. Nothing private and nothing without a licence is added, and no money is spent.

## What was done

Read the full diff of base...HEAD (6 files) and ran the private-value scan.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: no finding. It warned that the maintainer's private list is empty, so names and streets are not checked. This is a known open item (`admin/requests/2026-12-14-private-list.md`), not made worse here.
- The ticket quotes the maintainer's notes on the page. These are product feedback with no personal data.
- The DoD keeps the CV rule: no phone number, the email address only on the CV screen as an image from server configuration, no new images, cookies or trackers.
- The new request asks the maintainer to decide on loosening a guard, as the rules require. Nothing is loosened by this change.
- No new place where data is written, sent or shown. No licence, platform terms or spending are touched.

## Decisions and open points

Note: the planned page change (the statement and the stranger's two-minute test) will need its own look at plan and build. The stranger's remarks must be recorded without names.

## Workflow observations

None.
