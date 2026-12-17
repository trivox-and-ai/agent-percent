---
ticket: AP-28
stage: plan
role: developer
result: done
commit:
model: sonnet
tokens_out: total 84156
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The Lab screen gets one list, drawn from a new read-only path `/board` of the page server. The server asks the board
tool for its export (`tools/board.py export`, a new `--out -` that prints it), keeps the answer for 20 seconds, and sends
the page one short line per open ticket in the order the next one is taken. The page asks again every 30 seconds while
the Lab screen is shown. A ticket's text is fetched when its line is opened. Done and cancelled tickets come with a
switch. The order is computed once, in the board tool (`Board.queue()`), and both the server and the page only pass it
on, so there is one definition of "the order" to check. The build is **light** by the decision's list; one real-browser
run is offered for the tester and is the only heavy part (see "Heavy or light"). Nothing goes to the maintainer.

## What was done

Plan only; nothing built, started or committed. Read: `CLAUDE.md`, `RULES.md`, `docs/workflow.md` ("Choosing the next
ticket"), the finish skill's first paragraph, the ticket and its comments, `runs/AP-28/01-pm.md`, AP-27's `02-plan.md`
and `04-plan-decision.md`, `services/web/live/{serve.py,index.html,check.py}`, `tools/board.py` (`export`, `Board`,
`open_blockers`), `docs/decisions/2026-12-14-half-product-half-support.md`,
`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`, the epics, and a real export (49 tickets, 163 KB whole; the
32 open tickets are about 10 KB as lines without their texts).

### Stages before the plan

- **Product review: the problem and the Definition of Done are right, with two readings fixed here.**
  - "Product or support" is not a field of a ticket today. The decision of 2026-12-14 defines it by epic (speedrun lab,
    live stream, videos, website = product; workflow, tools, operations, debt = support). The plan makes it a field of
    the **epic** (`side: product|support`) that the board tool validates and the export copies to each ticket. A ticket
    with no epic (AP-43, AP-44, AP-45 today) shows `side` as a dash and says so; it is not guessed.
  - "In the order they will be taken" is the column then rank rule (in-review, in-progress, to do, backlog, each by
    rank). The two rules that go before the rank (bug first, 50:50) are applied by the `pm` when it ranks, so they are
    already in the rank; the screen does not recompute them. The `pm` comment of 2026-12-15 says the same. A blocked
    ticket stays in its place in the list and is marked; only the pick skips it.
  - The ticket in work is the ticket in `in-progress` (or `in-review`); the list shows it marked. Today none stands in
    those columns on `main` (AP-24 is still in the backlog there), so the first look shows no mark; that is correct.
- **Architecture: no structure changes.** The page server gets one more named path, as AP-27 and AP-25 added theirs; the
  board tool gets read-only additions (one method, one flag, two exported fields); the website still never writes to the
  system (`docs/architecture.md`, "the website never writes"). Open question 6 of `docs/architecture.md` (how the export
  reaches the website) is answered for now as "the server asks the tool on the checkout it runs from, at most every 20 s"
  and noted there. No ADR. If the decider reads "a new path on the page server" as structure, an ADR is the stage to add.
- **Design: the screen is seen, so it is specified.**
  - One column of lines under the heading "Agentic Lab", then a line of text "Open tickets, in the order they are
    taken", then the list. Each line: rank number, key, title, type, side, priority, then a state word. State words:
    `in work`, `blocked by AP-n` (one or more; a `request/...` blocker shows as `blocked by a request`), or nothing.
  - A line is a `<details>`: closed it is one line (the title cut with an ellipsis on a phone, the full text in the open
    part); open it shows problem, Definition of Done as a list with ticks, related and comments as plain pre-wrapped
    text, and two links: "ticket file on GitHub" and "kitchen on GitHub" (only if `runs/<KEY>/` exists).
  - A checkbox "Show done and cancelled" under the heading, off at first, with a count next to it. On, the closed
    tickets follow the open ones under their own sub-heading.
  - The mark for the ticket in work is a text label and a left border, not colour alone. Same palette as the other
    screens; the 900 px breakpoint already makes one column; the list has no horizontal scroll at 390 px.
  - A line is built by a function that takes an item with a `kind` (`ticket` today) and a table of `kind` to renderer, so
    AP-38 adds `release` by adding one entry, not by changing the ticket line (pm comment of 2026-12-15).
  - Empty or failed: "Reading the board..." until the first answer; on a failed or stale answer the old list stays and a
    line says "The board could not be read just now" with the age of the list.
- **Test intent: each DoD item has a check that was seen to fail**, in the table below. Unit tests for the order and the
  export go in `tools/tests/test_board.py`; tests for the path and the page go in `services/runner/test_show.py` (class
  `Server` and class `Screens`), which CI already runs. No new CI step.

### Design of the change

**`tools/board.py` (read-only additions).**
- `Board.queue()`: open tickets in the order of the pick: columns in-review, in-progress, to do, backlog, then rank.
  Exported as `queue` (list of keys) beside `columns`, `epics`, `tickets`.
- `export` copies each ticket's epic `side`, adds `open_blockers` (from the existing `open_blockers`, so "a done ticket
  clears it" stays the tool's own rule), `file` (`board/<column>/<NNN>-<KEY>.md`) and `kitchen` (`runs/<KEY>` when that
  folder exists, else empty).
- `problems()` refuses an epic with no or an unknown `side`. Seven epic files get one frontmatter line.
- `export --out -` prints the JSON to stdout and writes nothing. The data is built by one method (`export_data()`), the
  file write stays in `export`.

**`services/web/live/serve.py` (a new block, three touch points).**
- `board_answer(root, query, now)` in a new `services/web/live/board.py` imported by `serve.py` (keeps the diff in the
  contended file to the import and one branch). It runs `python3 tools/board.py export --out -` on the checkout the
  server runs from (`HERE.parents[2]`) as a subprocess with a 10 s timeout, a fixed argument list and no shell, keeps the
  last good result for 20 s (one lock, one run at a time), and answers from it.
- Answer to `/board`: `{"now", "rev", "stale", "items": [{kind:"ticket", key, title, type, side, priority, status,
  open_blockers, blocked_by_shown, file, kitchen}...]}` in queue order. Fields are picked by name from the export; nothing
  else of the export leaves the server. `?done=1` appends done and cancelled tickets. `?key=AP-n` answers the texts of
  one ticket (problem, DoD, related, comments); a key that does not match `^AP-\d+$` is 400, an unknown key is 404.
- If the tool fails or the board is invalid, the last good answer goes out with `stale: true`; with none, 503.
- The branch comes after the host check, as every path does; `/board/`, `/BOARD`, `/board.json` stay 404. The branch does
  not call `presence.story()`, so reading the board never wakes the lab.
- `check.py`: `/board` into `KNOWN_PATHS`; `/board/`, `/BOARD`, `/board.json`, `/dist/board.json` into `OTHER_PATHS`.

**`services/web/live/index.html` (the Lab section and one script block).**
- The two empty `div`s and the "being built" text of the Lab are replaced by the list. `startLab()` is called when the Lab
  screen is first shown, like `startLive()`; polling is every 30 s while that screen is shown and the tab is visible, and
  once at once on return. A visitor who only reads the CV or the live screen makes no `/board` request.
- Every string from the board is set with `textContent` or `createTextNode`; no `innerHTML`, `outerHTML`,
  `insertAdjacentHTML` or `document.write` anywhere in the page. Links are built from `file` and `kitchen`, which the
  tool builds from the validated key and column, never from a title; `rel="noopener noreferrer"`. The repository address
  is read from the page's own constant, set from the `README.md` link by the same test that guards the CV links.
- The order is not recomputed in the page: it renders `items` as received. No `.sort(` in the script.
- Within a minute: server cache 20 s + page poll 30 s = at most 50 s from the board change on the server's checkout.
  What reaches that checkout (a pull after a merge) is AP-24's deploy, outside this ticket.

**What stays private.** Only the board export's own fields, which are public in the repository anyway. The server never
sends a path of the machine, the export's `epics.description`, or an error text (a failure is "stale" or 503 only). The
comments of a ticket are public text already; the plan's check scans the served texts with `tools/check_private.py`
rules on the real board. Nothing from `admin/` or `credentials/` is read: the tool reads `board/` and the existence of
`runs/<KEY>/` only.

### Definition of Done: the change, the check, the broken version

All unit checks run in `tools/tests/test_board.py` (T) or `services/runner/test_show.py` (S). Each broken version is
applied in a scratch copy, the check is shown to fail, the copy is restored, the check is shown to pass, and the three
outputs go in the build record.

| # | DoD item | Change | Check | Broken version that must fail it |
|---|---|---|---|---|
| 1 | one line each: key, title, type, side, priority, blocked | `/board` items carry those fields; page draws one `<details>` summary per item | S: on a fixture board of 6 tickets (one of each column, one blocked, one with no epic) every item has the seven fields; the script's line renderer is run with an item (node, no browser, below) and its text holds each field | the server drops `side`; or the renderer omits the priority |
| 2 | the order is the pick order; a check compares it with the board tool | `Board.queue()`; `queue` in the export; page renders in received order | T: `queue()` on the fixture, with files shuffled so that name order, key order and priority order all differ from the rank, equals the expected list written by hand. S: the order of `/board` items on the fixture and on the real `board/` equals `Board.queue()`. S: no `.sort(` in the script | `/board` sorts by `priority` then key (the "other reading"); or the page sorts by key; or `queue()` puts backlog before todo. Each fails one of the checks |
| 3 | the ticket in work is marked; a blocked one names the blocker | `open_blockers` in the export; `in work` label for in-progress and in-review; blocker keys in the line | T: a ticket blocked by a ticket not in `done` shows it; blocked by a done ticket shows none; blocked by `request/x` with the request not answered shows it. S: the renderer marks only in-progress and in-review | `open_blockers` reads the raw `blocked_by` (a cleared blocker still shows); or the mark goes on the first item of the list |
| 4 | each line opens the text, the file and the kitchen on GitHub | `?key=` texts; `<details>`; links from `file` and `kitchen` | S: `?key=AP-28` returns the problem, 7 DoD items and the comments of the real ticket; bad key 400, unknown 404; links are exactly `REPO/blob/main/<file>` and `REPO/tree/main/runs/<KEY>`, the kitchen link only when the folder exists, `REPO` equals the `README.md` link | the key is put in a path without the regex (`?key=../../STATUS` answers a file); or the link is built from the title; or the kitchen link is shown for a ticket with no kitchen |
| 5 | reads the export only, never writes; markup in a title is plain text | the server runs the tool read-only (`--out -`), no write; page sets text only | S: the server code path writes no file (the fixture root is made read-only and `/board` still answers, then a file count before/after is equal). S, static: none of the banned sinks in `index.html`. S, with node and a fake DOM: render a ticket titled `<img src=x onerror=alert(1)>` and `</details><script>x</script>`; the recorded node has the text as `textContent` and no element named `img` or `script` is created | the renderer uses `innerHTML` (fails the static and the fake-DOM checks); the server writes the export into `dist/` (fails the read-only check) |
| 6 | a change reaches the screen within a minute without a reload | cache 20 s, poll 30 s, `startLab()` loop | S: with an injected clock, change a ticket file on the fixture; the answer is unchanged at 19 s and changed at 21 s; the page constants satisfy `CACHE + POLL <= 55`. S: the polling loop is in the page (static: `setTimeout`/`setInterval` of at most 30000 ms near `/board`) and nothing calls `location.reload` | cache of 60 s; or a page that polls once (no loop); or `location.reload()` used for refresh |
| 7 | done and cancelled on request, hidden at first | `?done=1`; checkbox, off at start | S: `/board` without the query has no done or cancelled item; with it has them after the open ones; the page's checkbox has no `checked` in the markup | the server includes done items always; or the checkbox is `checked` in the markup |
| - | cross-cutting: allow-list and the lab stays asleep | one named path | S: `/board/`, `/BOARD`, `/board.json` 404; unknown host 403 for `/board`; a GET of `/board` leaves `results/watched` untouched past `story_for` | the branch placed before the host check; the branch calls `presence.story()` |

The fake-DOM check is a short `node` run of the page's script functions with a hand-written minimal `document` (a few
dozen lines inside the test); `node` is on this server (v22) and on the CI runner. The test **fails** when `node` is
missing, it is not skipped, so that a runner without it cannot make the check silently absent. It starts no browser and
no server.

### Heavy or light

**Light** under `docs/decisions/2026-12-16-one-heavy-build-light-beside.md`: no container, no show, no deploy, no
browser. The tests that bind a loopback port are the in-process ones that class `Server` in `test_show.py` already runs
in CI (a thread inside the test process, a temporary results folder); I add cases to it and do not start `serve.py` as a
program. If the decider reads "a page server started" to include that, the build is heavy and waits for the heavy slot
after AP-25; I read it as the process of `show start`, which the build does not touch. A subprocess of the board tool
runs inside the tests.

What could be heavier, and is not planned for the build: a real-browser run (headless Chrome against a test page server
on its own port, with the `<img onerror>` title and a board change seen within 60 s, as AP-27's tester did for its
screens). The fake-DOM check and the clock check cover the same two claims without it; a real browser adds proof that the
live DOM really shows the text and that two timers really fire. I leave it to the tester's discretion as **one short
heavy job in the heavy slot**, taking the screenshots (laptop 1366 and phone 390) the screen needs; the build's own
checks do not wait for it.

### AP-24 overlap (being built, not on `main`)

AP-24 changes `services/web/live/serve.py`, `services/web/live/index.html` and the page's port handling (`page_port`).
My planned changes that touch the same files:
- `serve.py`: the import of `board.py`, the new `/board` branch beside the `PAGES` branch in `do_GET`, a constant for
  the repository root. `page_port`, `ADDRESS, PORT`, `main` and the host check are not touched.
- `index.html`: the Lab section (lines of the "being built" text and the two empty `div`s), one `<style>` block, and one
  script block with `startLab()`, plus one line in `show()` to call it. This is the same `show()` and the same `<script>`
  that AP-24 may edit.
- `check.py` (`KNOWN_PATHS`, `OTHER_PATHS`) and `test_show.py` (classes `Server`, `Screens`): AP-24 may extend both.
New files (`board.py` of the web page, no other) are not in conflict.

**The build starts from a `main` with AP-24 merged and first re-reads `serve.py`, `index.html`, `check.py` and the page
tests** (diff of `main` against this plan's base `895f81a`), and adapts the three touch points above to what it finds
(for example if AP-24 renames the path table or moves the port code). Two builds that change the same files are not run
together (the decision); this plan was written against a `main` without AP-24, so it is for the build to say, in
`runs/AP-28/NN-build.md`, which lines moved.

## Evidence

- `python3 tools/board.py export` on the clone: 49 tickets and 7 epics; the 32 open tickets are about 10 KB as lines
  (without problem, DoD, related, comments); the whole export is 163 KB, which is why texts are fetched per ticket.
- Tickets without an epic on the board now: AP-43, AP-44, AP-45 (the `side` dash case).
- `services/web/live/serve.py` today: three named paths in `PAGES`, `/level`, `/story`, `/picture`, 404 for the rest; the
  page's script has `show()`, `startLive()` and no use of `innerHTML` in the routines I read (the build re-checks the
  whole file).
- Figures for the build record to measure, not estimate: lines changed per file; the 3 outputs of each broken version
  (expected 14); the size of the `/board` answer on the real board.

## Decisions and open points (for the decider)

1. **Where does the epic's `side` live?** The plan adds `side:` to the seven epic files and validates it. The other
   way is a constant table in `board.py`; it avoids touching the epics but hides a rule that the decision file states in
   prose. Plan chooses the epic field.
2. **Who refreshes the export?** The plan has the page server call the tool every 20 s while asked. The alternatives are a
   file written by the deploy step after a pull (AP-24) or by CI. If AP-24 already provides a refresh, the build uses it
   and drops the subprocess; this is why the build re-reads AP-24 first.
3. **A "next" marker.** The ticket asks to mark the ticket in work, not the next one. Today nothing is in progress, so
   the list would carry no mark at all. The plan does not add "next"; adding the first unblocked ticket as a second label
   is cheap if the decider wants it.
4. **Is the tester's browser run wanted?** Offered, not required (above). Decide whether it takes the heavy slot.
5. **Texts of comments on the page.** All comments of a ticket are shown to a stranger, as they are on GitHub. The plan
   assumes that is intended ("write every ticket as something a stranger will read").
6. **Tickets with no epic** show `side` as a dash. Fix them on the board instead (epic assigned by the `pm`)? Plan leaves
   the tickets alone.

## What this plan cannot prove

- That the screen looks right and fits a phone: no layout check without a browser; only the tester's screenshots can.
- That a real browser, not the hand-written fake DOM, shows markup as text; the fake DOM follows the standard methods but
  is not the engine.
- That a board change reaches the **live** server within a minute: the check proves cache plus poll on a fixture. The
  step that brings a merge to the server's checkout is AP-24's, not tested here.
- That the order is the order the foreman takes: the foreman's code does not exist yet (`services/foreman/` is a
  README). The check compares the list with the board tool and the written rule in `docs/workflow.md`, not with a picker.
- That the `pm`'s ranking is right, or that product and support are balanced; the screen shows the rank, it does not judge.
- Behaviour under many viewers: one export run per 20 s regardless of viewers, but no load test (AP-26 owns limits).
