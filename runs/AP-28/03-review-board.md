---
ticket: AP-28
stage: review
role: reviewer
result: merge
commit: 895f81a1ef97f2869ae274d8a0648d7bde0b373d
model: sonnet
tokens_out: total 37365
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Review of the pick of AP-28 as light work beside AP-24 and of the maintainer's decision and the forge request that
travel with it. Only documents and tickets change; no code. AP-28's own Definition of Done is not built by this change
and is not judged here. No blocking finding.

## Definition of Done (of this change)

| Item | Proof |
|---|---|
| Maintainer's "yes" to heavy and light builds is a decision in `docs/decisions/` | `docs/decisions/2026-12-16-one-heavy-build-light-beside.md`, names the session; request marked answered; `docs/workflow.md` and STATUS follow it. The words match the maintainer's message quoted to this review. |
| Short runs while connected, none when away | `docs/workflow.md` lines 73-76 and the session record; the away rule only tightens. |
| Forge request is a human action, no private values | `admin/requests/2026-12-16-forge-build-pc.md`: money, account, credential; no address, key or user in it; answer left empty. |
| AP-49 is a checkable ticket blocked by the request | `board/backlog/033-AP-49.md`, nine checkable items; `python3 tools/board.py validate` gives `board is valid: 49 tickets`. |
| AP-28 picked, AP-45 blocked_by AP-24, comments on AP-25 and AP-4 | Diff read; the reasons agree with `runs/AP-28/01-pm.md`; AP-27 is done so AP-28 is unblocked. |

## Evidence

- `tools/board.py validate`: valid, 49 tickets.
- `tools/check_private.py files`: rc 0 (warns the private list is empty, the known open request).
- Grep for the old rule "one ticket in build at a time" outside `runs/`: only decision and session text that quote it.
- Grep for address, key or token text in the forge request and AP-49: none.
- The full test suite and `test_board` did not finish in my time limit. The diff touches no code, so this does not hold the ticket.

## Findings

- **note** `admin/requests/2026-12-16-heavy-and-light-builds.md` line 6: `blocks:` still says the line starts no third build, though the request is answered. Stale wording.
- **note** `docs/architecture.md` line 28 still says one computer; AP-49 lists architecture.md in its propagation item, so the deferral is recorded there.
- **note** The request says the shared disk was 87 % full; it is a fact of the server, not private, left as is.
