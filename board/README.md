# `board/` — the ticketing system

One file per ticket, `<column>/NNN-AP-n.md`: `NNN` is the rank inside the column (lower is sooner), `AP-n` is
the key and never changes. The column a file sits in and its `status:` field always agree. Template:
`docs/templates/ticket.md`.

| Column | Means |
|---|---|
| `backlog/` | proposed; not yet through product review and the safety check |
| `todo/` | accepted and safe; architecture, design and test intent happen here |
| `in-progress/` | plan and build |
| `in-review/` | review, test, deploy |
| `done/` | closed; the retro is in the ticket's kitchen |

`epics/` holds the containers. A ticket names its epic in `epic:`.

**Types.** Story: the problem is clear, the solution is not. Task: it is clear what to do. Bug: version, steps
to reproduce, expected and actual. Epic: a container.

**Rules.** No ticket without a checkable Definition of Done. Comments are append-only, dated and signed with a
role. The board is rendered read-only on the website, so write for a stranger.

**Next free key: AP-11.**

## Commands

None yet. `tools/board.py` (AP-2) will provide `new`, `move`, `validate`, `rank` and `export`; until then
tickets are created and moved by hand, and the key counter above is bumped by hand.
