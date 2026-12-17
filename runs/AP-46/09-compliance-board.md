---
ticket: AP-46
stage: compliance
role: compliance
result: clear
commit: e71bbb886b28ea3a5384822363aa71b196ab8431
model: sonnet
tokens_out: total 34131
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The change is board text, two admin requests and run records; nothing private, nothing without a licence, no money.
No rule, guard or gate is loosened: the items moved out of AP-46 are moved word for word into open tickets with their own
Definition of Done, and the one real loosening (F4) is held as a request to the maintainer and is not applied.

## What was done

Read the diff `base...HEAD` (43 files; the board renames are only re-ranking), AP-56, AP-57, the AP-46, AP-55 and AP-23
changes, both new requests, the pm record and the plan's compliance and decision records. Ran the private-value check.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: no finding; it warned that the maintainer's private list is missing
  or empty, so names and streets were not checked by it.
- Pattern search of the added lines for home paths, mail addresses, token words, phone numbers and IP addresses: the only
  hits are loopback addresses and a `~/.local/state/...` path in the plan's commands, and the plan's own grep patterns
  that look for addresses and secrets. No private value.
- No new place where data is written, sent or shown beyond what the plan's first look cleared (`06-compliance-plan.md`).
- AP-57 deletes only rebuildable data of the project's user and states that published content is never deleted; if the
  margin needs that, a request goes to the maintainer (RULES section 4). No spending, no licence.
- Loosening: AP-46's F2 restart clause, F6, F7 and F8 are each present word for word in AP-56 or AP-23 (checked against
  the decision's section of exact texts), unticked, with owners. AP-46 keeps F4 as worded and `move done` refuses while
  it is unticked. The F4 wording change is in `admin/requests/2026-12-17-ap46-f4-cutover-outage.md`, status open, not applied.
- The server-restart request asks for a maintainer action only; it names no private value.

## Decisions and open points

- Notes, not blocks. The third admin request in the diff (a check the tester may not run goes to the decider) is already
  in the base history and is not part of this change as far as the file list shows; it is open and not applied.
- AP-46's `blocked_by` is empty while the F4 request is open. The pm gives the reason (the board tool refuses every move of a
  blocked ticket) and sets the block at `in-review`. Weaker than a block, but the close is guarded by the tool. Make sure the
  pm does set it.
- AP-56's F6 and F2 items depend on a maintainer restart; this is covered by its `blocked_by`.
- The private list is empty on this machine, so names and streets rest on my reading alone.

## Workflow observations

The board tool refusing moves of blocked tickets forces a block to be set late; worth a retro note.
