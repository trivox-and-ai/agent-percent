---
ticket: AP-51
stage: close
role: coordinator
result: cancelled
commit: e5feb03be1943e8171dcaab5633855c845deb725
model: opus
tokens_out:
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Cancelled on the maintainer's word in the admin dialogue of 2026-12-22. Asked: "Should I cancel AP-51 ("The board on
main shows the tickets in work"), which AP-61 and AP-63 already cover?" The maintainer: "Yes and yes (the answers)",
the second yes answering this question (the first answers `admin/requests/2026-12-22-worker-script-ipv6-ranges.md`).

## Why

The pm's comment of 2026-12-22 on the ticket: the problem is solved in another form. AP-61 makes the live board show
each open ticket in the column of its own pushed branch, and AP-63 times a pushed move to the live board's row and fails
above 900 seconds; it was seen at 325 seconds. Items 1 and 2 are met by those two tickets; nothing was built here.

## What moved

Item 3 asked that `board/README.md` and `docs/workflow.md` say where a ticket's column is true. `board/README.md` already
said it under `export`; this branch adds the sentence to `docs/workflow.md`, under the stage table. That sentence gets
its own compliance, review and test before the merge.
