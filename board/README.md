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

**Next free key: AP-63.**

## Commands

`tools/board.py` does all bookkeeping; tickets are not created, moved or renumbered by hand.

| Command | Does | Refuses |
|---|---|---|
| `new --title T --type Task --source maintainer < body.md` | writes a ticket at the end of `backlog/` with the next free key: at least the one named above, and above every ticket here and every `AP-n` in the file names under `board/` and `runs/` of all local and remote-tracking branches | a body without a checkable Definition of Done, an unknown epic |
| `move AP-n <column>` | moves the file and sets `status:` | an open `blocked_by`; `done` with an unticked item, without a `merge` review and a `pass` test of the present code and Definition of Done, without a retro or with an unsettled proposal, or with an empty `model:` or `tokens_out:` in the latest compliance, review or test record; `cancelled` without a comment `Cancelled: <reason>` or while another ticket waits for it |
| `ready AP-n` | checks a closed ticket's branch just before the merge | the same (including an empty `model:` or `tokens_out:`), and uncommitted changes |
| `rank AP-n <position>` | sets the position in the column and renumbers it | a position outside the column |
| `validate` | lists every inconsistency; CI runs it | |
| `export [--out F] [--statuses F]` | writes `dist/board.json` for the website (`--out -` prints it). With `--statuses`, the file of `infra/prod-server/board-status`, an open ticket shows the column of its own pushed branch where that is further along; only `status` and the queue change, and `statuses.source` says `branches` or `main` (AP-61, `docs/decisions/2026-12-18-board-columns-from-pushed-branches.md`) | an invalid board |

**What `ready` and `move done` compare.** Each check names a commit. The tool lists the files that differ between
that commit and the working tree, minus the board, run records and other documents (`RECORDS` in the tool). It then
drops a file from that list when git finds it equal to the merge-base of `HEAD` and `refs/remotes/origin/main`, the
commit of `main` the branch last merged: it exists there and `git diff` against that commit shows nothing for it, so
content, executable bit, symlink and presence in the index all match; it is not untracked. A file deleted on the
branch but present on `main`, a mode change, a symlink, a file taken out of the index, a file the ticket made and later
removed, and a change to the Definition of Done all still refuse. Only `origin/main` counts, never a local `main`;
the tool does not fetch. With no such ref, no common commit or a git error, every change counts. What this does not
stop: a ticket that, after its checks, resets one of its own files to `main`'s version, and any content that `main`
itself carries unchecked. Nor does it stop a deliberate way around it: `git update-index --skip-worktree` on an
edited file, or moving `refs/remotes/origin/main` by hand (AP-44's test showed both); no agent's work needs either. The
decision (`docs/decisions/2026-12-16-ready-ignores-files-from-main.md`) names none of these one by one; each is a
change its checks never saw, and if one is found in use, that decision is revisited.

`blocked_by:` holds ticket keys or `request/<file>`, separated by commas. A ticket blocks until it is in
`done/`, a request until its status is `answered` or `done`; a declined request keeps blocking until the
ticket is changed. A title with a colon followed by a space is written in double quotes. The export holds raw
ticket text, so whatever renders it must escape it.
