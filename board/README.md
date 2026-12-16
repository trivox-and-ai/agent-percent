# `board/` — the ticketing system

One file per ticket, `<column>/NNN-AP-n.md`: `NNN` is the rank inside the column (lower is sooner), `AP-n` is
the key and never changes. The column a file sits in and its `status:` field always agree. Template:
`docs/templates/ticket.md`.

| Column | Means |
|---|---|
| `backlog/` | proposed; not yet through product review |
| `todo/` | accepted and safe; architecture, design and test intent happen here |
| `in-progress/` | plan and build |
| `in-review/` | review, test, deploy |
| `done/` | closed; the retro is in the ticket's kitchen |
| `cancelled/` | not wanted any more; a comment says why |

`epics/` holds the containers. A ticket names its epic in `epic:`.

**Types.** Story: the problem is clear, the solution is not. Task: it is clear what to do. Bug: version, steps
to reproduce, expected and actual. Epic: a container.

**Rules.** No ticket without a checkable Definition of Done. Comments are append-only, dated and signed with a
role. The board is rendered read-only on the website, so write for a stranger.

**Next free key: AP-45.**

## Commands

`tools/board.py` does all bookkeeping; tickets are not created, moved or renumbered by hand.

| Command | Does | Refuses |
|---|---|---|
| `new --title T --type Task --source maintainer < body.md` | writes a ticket at the end of `backlog/` with the next free key: at least the one named above, and above every ticket here and every `AP-n` in the file names under `board/` and `runs/` of all local and remote-tracking branches | a body without a checkable Definition of Done, an unknown epic |
| `move AP-n <column>` | moves the file and sets `status:` | an open `blocked_by`; `done` with an unticked item, without a `merge` review and a `pass` test of the present code and Definition of Done, without a retro or with an unsettled proposal; `cancelled` without a comment `Cancelled: <reason>` or while another ticket waits for it |
| `ready AP-n` | checks a closed ticket's branch just before the merge | the same, and uncommitted changes |
| `rank AP-n <position>` | sets the position in the column and renumbers it | a position outside the column |
| `validate` | lists every inconsistency; CI runs it | |
| `export` | writes `dist/board.json` for the website | an invalid board |

`blocked_by:` holds ticket keys or `request/<file>`, separated by commas. A ticket blocks until it is in
`done/`, a request until its status is `answered` or `done`; a declined request keeps blocking until the
ticket is changed. A title with a colon followed by a space is written in double quotes. The export holds raw
ticket text, so whatever renders it must escape it.
