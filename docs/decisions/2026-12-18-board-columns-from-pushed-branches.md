---
title: The live board's columns come from main and from each ticket's own pushed branch
status: decided
owner: the decider
last_updated: 2026-12-18
---

# The live board's columns come from main and from each ticket's own pushed branch

**Decided by:** the decider on AP-61's plan (`runs/AP-61/06-plan-decision.md`, rulings 1 to 4 and conditions 1 to 3 and
9), with the compliance look's conditions (`runs/AP-61/05-compliance-plan.md`). Built in AP-61.

**The problem:** a ticket is moved on its own branch, and that move reaches `main` only when the ticket is merged. The
live page and the board's export read `main`, so a visitor never saw a ticket in progress or in review (the maintainer's
report, `admin/sessions/2026-12-17-board-status-lag.md`).

**Decided:** the shown column of a ticket is `main`'s, or its own pushed branch's where that is further along. Nothing
else comes from outside `main`: titles, texts, ranks, links and every other field stay `main`'s.

## The rule for a shown column

1. A ticket that `main` has in `done` or `cancelled` keeps that column. A branch never reopens or closes a ticket.
2. Only a branch of the form `agent/<KEY>-<topic>` (`RULES.md` §5, matched in full) speaks, and only for its own key.
   A `pm` branch that reranks or moves other tickets says nothing about them.
3. Such a branch counts while it exists on the public repository and one of these holds:
   - it has an open pull request whose head is in this repository (a fork's branch of the same name, or a head of no
     repository, counts as nothing);
   - its latest pull request was merged less than **90 minutes** ago;
   - it has no pull request at all, and its head commit is **at most 7 days** old and not more than 5 minutes in the
     future.

   A pull request closed without a merge, or merged longer ago, ends it. A pull request's state is never guessed: a
   branch the fetcher cannot settle in a run counts as nothing.
4. On a counting branch, the file name `board/<column>/NNN-<KEY>.md` gives the column. `in-progress` and `in-review`
   are taken as they are, `done` becomes `in-review` (done on the page means merged), and anything else gives nothing.
5. The shown column is the furthest of `main`'s and the counting branch's, in the order backlog, todo, in progress, in
   review. A key that `main` does not have adds no row.

## Why these numbers

- **90 minutes of grace after a merge:** the merge is live only when the deploy has taken it, and a running deploy can
  hold its lock for 70 minutes (L1), then the 5-minute poll, then about 10 minutes of deploy: about 85 minutes. Once
  `main` says `done`, rule 1 wins by itself. A shorter grace would show a merged ticket in the backlog while a long
  deploy runs.
- **7 days for a branch with no pull request:** a ticket's branch is pushed before its pull request is opened, so "from
  the push" needs such branches. Without a limit, an abandoned branch would show its ticket in work for ever, and
  deleting it is deleting public content, which only the maintainer decides (`RULES.md` §4).
- **15 minutes from a push to the page** (AP-61's DoD): a run every 5 minutes (with 10 s of accuracy), a run deadline
  of 120 s and the page's 20-s cache make 7.5 minutes at worst. If the fetcher stops, its file is ignored after 12
  minutes, so a closed pull request or a deleted branch leaves the page within 12 minutes and 20 seconds.

## The closed vocabulary

The fetcher (`infra/prod-server/board-status`) writes one file, `columns.json`, in its state folder outside every
checkout: `{"version": 1, "at": "<UTC>", "ok": true | false, "columns": {"AP-n": "in-progress" | "in-review"}}`. The
board tool (`board.py export --statuses <file>`) takes the file only when it is whole: `ok` true, not older than 12
minutes, not from more than 5 minutes ahead, at most 64 KB, and every key `AP-n` and every value one of the two words.
Otherwise it shows `main`'s columns, says `statuses.source: main`, and the page says that statuses may lag. Branch
names, pull request titles and bodies, commit messages and file contents never reach the file, the export or the page;
the fetch takes commits and trees only (a blob-less fetch with lazy fetching off), so no file's content is even on the
server. The fetcher prints fixed words only.

## GitHub's interface without a login

The pull requests are read from GitHub's public REST interface with no account and no credential: one GET of one
template, no body, no `Authorization` header, a fixed User-Agent `agent-percent-board-status`. Two calls a run (open and
closed pull requests) and at most one more for a branch not on the first page of closed ones: at most 36 calls an hour
against the published limit of 60 an hour per address. After a 403 or a 429 it does not ask again until the interface
allows it, at most for an hour, and the page shows `main`'s columns meanwhile. The decider and the compliance look found
no doubt about the platform's terms, so this is not a `RULES.md` §4 item. The git fetch also runs with no login: the
credential helper is cleared and no prompt can appear.

## What it does not decide

- Whether a ticket's branch is pushed as soon as it moves to in progress. Without that, "in progress" shows only for a
  branch pushed early: `admin/requests/2026-12-18-push-at-in-progress.md` asks the maintainer.
- The stage and the agent in work (AP-25's state file, AP-60 and AP-32).
- How `dist/board.json` reaches a website: CI makes it from `main` without the file, so it says `source: main`. The
  ticket that answers `docs/architecture.md` question 6 for the website (AP-4) builds it with `--statuses` on the server
  or accepts `main`'s columns.

**Revisit when:** a deploy's lag is measured above 85 minutes; GitHub changes its limit or terms for use without a
login, or a 403 or 429 shows in more than one run in ten over a day; or the maintainer answers the request above.
