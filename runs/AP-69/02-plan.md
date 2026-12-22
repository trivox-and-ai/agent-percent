---
ticket: AP-69
stage: plan
role: developer
result: done
commit: 45dc240e5d1c184feead6c50f301fb27da21bc76
model: opus
tokens_out: total 150562
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Each list is read 30 pull requests at a time, under a byte limit worked out from GitHub's longest description (30 x 1 MiB).
The job **remembers what it has learned about each branch** in a small file, so a branch is asked about once and not on every
run; new branches are asked about first. Calls stay at 24 an hour normally and 36 at most. The plan changes one script, its
tests and documents. One new dated decision; nothing for the maintainer.

## What was done

Read: the ticket, `01-pm.md`, `board-status` whole, its tests in `services/runner/test_show.py`, the decision of 2026-12-18,
AP-61's plan and plan decision, `services/web/live/board.py`, the deploy's path groups, the monitor's judging code, and the
`finish` skill's rules for a plan. Asked GitHub read-only. No code was changed and no suite was run.

### What the real repository holds (2026-12-21)

- 64 closed pull requests (63 when the ticket was written) and 2 open ones. The closed list as the job asks for it is now
  **1,101,778 bytes**. With 30 a page it is **517,984**; the open list is 34,784; the list of one branch (AP-22's) is 17,041.
- One entry is 16,852 to 18,265 bytes. Without its description it is at most 16,515, so the size is GitHub's repetition.
- 24 `agent/*` branches are pushed, 10 of them ticket branches:

| Branch of | Pull request | Place in the closed list | Head is in `main` |
|---|---|---|---|
| AP-24 | 32, merged | 33 | yes |
| AP-48 | 26, merged | 39 | yes |
| AP-43 | 18, merged | 46 | yes |
| AP-40 | 15, merged | 48 | yes |
| AP-27 | 16, merged | 50 | yes |
| AP-42 | 12, merged | 52 | yes |
| AP-44 | 13, merged | 53 | yes |
| AP-22 | 8, merged | 54 | yes |
| AP-46 | 52, open | - | no |
| AP-57 | 51, open | - | no |

- All 10 heads equal the head of a pull request in `refs/pull/<n>/head`, which `git ls-remote` lists without the interface.
- So with a page of 30, eight branches are outside the page, and all eight have a head commit younger than 7 days.
- The 30th entry was updated about four days ago. The busiest 90 minutes held 12 merges, so a page of 10 would
  have lost a merge inside its grace; a page of 30 holds two and a half times that.
- The repository allows squash and rebase merges, so a merged head is not always in `main`.

### The longest description

- GitHub's refusal text names a maximum of 65,536 characters. Its documentation has no page for it; a community collection
  of limits reports 65,536 code points for a pull request, tried through the interface, and a staff answer speaks of storage
  of 262,144 bytes. **Taken from others, not measured**
  (`https://github.com/dead-claudia/github-limits`).
- In JSON a character takes at most 6 bytes when it is a control character, and 12 when a character outside the basic plane
  is written as two escapes. GitHub writes such characters as they are (4 bytes, no escape in the 1.1 MB answer).
- So the longest description is 393,216 bytes as GitHub writes today and 786,432 if it began to escape everything. With the
  title and the repeated 17 KB, 1 MiB for each pull request covers both. It also covers 262,144 bytes of line ends or quotes
  (524,288 written). Only 262,144 control characters would pass it, if the byte reading were the true one; then the answer is
  refused with its own word.

### The designs compared

A run is every 5 minutes, so one call a run is 12 calls an hour. "Largest" is the answer the design must accept for item 1.

| Design | Calls an hour, normal / worst | Largest answer | The real repository today | Many old branches never deleted | Deleted, reopened, renamed, fork | Verdict |
|---|---|---|---|---|---|---|
| 1. A smaller page only | 24 / 36 | 30 MiB at 30 a page; 1 MB would allow one full-length entry | Reads, but AP-22 takes the one extra call on every run | A new branch stays in the backlog for ever: **fails item 3** | As now | Needed, not enough |
| 2. A higher limit, page of 100 | 24 / 36 | 100 MiB | Works (1.1 MB a run, about 317 MB a day) | The same fault from 100 closed pull requests on, days away at 9 or 10 a day | As now | Fails item 3 soon; most traffic |
| 3. Paging in the budget | 24 / 36 with one more page a run | 30 MiB | Three pages: two runs | Pages grow without end, and "no pull request" is proved only after the last one; it needs a memory too | Pages shift while it reads | More code, slower for a new branch |
| 4. Ask per branch and remember | 24 / 36 | 30 MiB | Eight branches asked once, over 8 runs, then none | Each is asked about once | Right by the memory's one rule, below | **Chosen, with 1** |
| 5. Git alone | 0 to 24 / 24 | none | All eight are in `main` | No call for a merged branch | Cannot see a squash merge, a merge's time or a close without a merge, nor tell "never had one" after a forced push; a fork can carry the same commit | Not enough alone; its cheap part gives the order |
| 6. Drop fields while reading | as its page | Held: small. Read: as its page | Works | No effect on item 3 | As now | A hand-written JSON reader, since the standard library has none; a bound is still needed |

**Chosen: 1 + 4, with the order taken from 5.** Design 1 makes the answer fit and 4 repairs what 1 breaks. A variant of 5, that a
branch whose head is in the show's `main` has nothing to add, would save today's eight questions, but it leaves
closed and squashed branches to design 4, so it would be a second mechanism for the same job. Not taken.

### The design

All in `infra/prod-server/board-status`; about 80 changed lines (an estimate).

1. **Page and limit.** `PAGE = 30`, `PULL_BYTES = 1 MiB`, `API_BYTES = PAGE * PULL_BYTES` (31,457,280). All three queries
   use `per_page=PAGE` and `sort=updated&direction=desc`.
2. **Reading.** In pieces of 64 KB, each asking `left()` first. Today the 10 seconds hold for each wait, not for the
   whole answer; with a limit 30 times larger, a trickling answer could outlast the run's deadline.
3. **Own word.** An answer above the limit ends with `unreadable (large)`. `api` stays for no answer or a broken one.
4. **Whether a list is whole.** A list with fewer than `PAGE` raw entries is whole. For a full one the job keeps the oldest
   `updated_at`, its *reach*. An entry without a usable time means that the list reaches nothing. Raw entries are counted; today
   an entry that `keep` drops makes a full page look whole.
5. **The memory**, `known.json` in the state folder: `{"version": 1, "branches": {<branch>: [<open | closed | none>, <merge time or
   null>, <when this was last known to be true>]}}`. **The one rule:** what was known at time T is still true when nothing of the branch on
   either list was updated after T, and each full list reaches back beyond T. Any opening, closing, merge or reopening updates the pull
   request, so it would be on a list. T is taken 5 minutes early (`FUTURE`) for clocks that differ, and a T in the
   future is dropped. Each good run sets T to now for what still holds, so an entry ages only while the job is down.
6. **Settling a branch**, in this order:
   - an open pull request on the list: it counts;
   - the open list is whole, and the branch is on the closed list or that list is whole too: settled as today;
   - the memory holds: its answer, with the 90 minutes and 7 days worked out for now, not when it was learned;
   - else the branch waits for a question.
7. **Who is asked first.** At most `HEAD_CALLS = 1` a run, as now. First the branches whose head is no `refs/pull/<n>/head`
   (they have no pull request, or moved on since), then the newest head commit, then the name. The references come with the
   `ls-remote` the job makes already, so this costs no call. They set only the order and never the answer: a fork's pull request
   with the same commit can delay a branch, never hide it.
8. **What is never done.** A branch not settled counts as nothing, as today. A memory that cannot be read is empty; one that
   cannot be written is let go, and the run stays good. Branches gone from the repository leave it. At most the 1,000 newest
   branches are kept, and the file is at most 256 KB.

The rule for a column, its numbers and `columns.json` do not change. No login, one GET of one template, fixed words.

**Its cases.**

| Case | What happens |
|---|---|
| First run after the merge | AP-46 and AP-57 are on the open list. The eight old branches are asked one a run, 40 minutes, and show nothing meanwhile, which is their right answer |
| A new branch beside them | Asked first: its column in the first run after the push |
| Several new branches at once, no pull request yet, closed list full | One a run: the first two inside 15 minutes in every case, a third usually (see risks). Opening the pull request settles a branch without a question |
| Deleted branch | Gone at the next run, as now; made again under the same name, it is still settled by its old pull request, as GitHub's own list by name says |
| Reopened | On the open list, or updated after T: the memory does not stand in the way |
| Renamed | A new name with a question of its own; GitHub closes the old name's pull request |
| 30 or more open pull requests, for example from forks | The open list is no longer whole, so a branch missing from it is asked about and not taken as closed |
| The job was down for days | Where the lists do not reach back to T, the branch is asked again |

**Old and new state files.** The old code reads neither `known.json` nor its absence. The new code reads the store, `wait.json`
and `columns.json` in their present form. After a rollback the old file waits; when the new code returns, the one rule decides per entry whether it
still holds. Nothing is to be deleted in either direction. A rollback brings the fault back: `unreadable (api)`, and `main`'s columns.

### Checks for each item

Tests go into `services/runner/test_show.py`, beside the job's others and already in CI. The fake interface learns `per_page`, the
order by update and `updated_at`; it gives real sizes. The broken versions are applied by `runs/AP-69/seen_to_fail.py`, exact
text that occurs once, run with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`.

**Item 1, any size. Files: `board-status`, `test_show.py`.**

| Check | Broken version it fails on |
|---|---|
| Closed list: 100 pull requests, each with 65,536 characters of the 6-byte kind, a 256-character title and 17 KB of repeats; the run says `read` and the column is right | the script of 2455557 |
| The same for the open list | the script of 2455557 |
| The same for the list of one branch | the script of 2455557 |
| The closed list once more with every character written in 12 bytes | `PULL_BYTES` at 512 KiB |
| Every query asks for `PAGE` entries | one query left at 100 |

**Item 2, bounded. Files: the same.**

| Check | Broken version |
|---|---|
| An answer one byte above the limit is refused; one exactly at the limit is read (the limit lowered in the test) | the comparison removed |
| An answer without end (no length, the fake counts what it sent) is dropped just above the limit | reading without a cap |
| An answer that trickles ends at the run's deadline | one single `read` of the whole answer |

**Item 3, no wrong column. Files: the same.**

| Check | Broken version |
|---|---|
| A branch whose closed pull request is outside the page shows `main`'s column; the fake asserts that it was left out | a branch missing from the page taken as "no pull request" |
| Five old branches outside the page, one more new branch without a pull request: its column in the first run | the order by name, as in 2455557 with the page at 30 |
| The same with the new branch's head commit older than the old branches', and no memory yet | the order without the pull request references |
| Two new branches: the first in run 1, the second in run 2, both still there in run 3 | the memory never written |
| Old branches are asked once; after that a run makes two calls | the memory never read |
| A remembered closed branch that is reopened counts | the memory looked at before the open list |
| A remembered branch without a pull request gets one, merged beyond the grace while the job was down, and it is outside the page: asked again | the reach not compared |
| The same, with its pull request on the closed page: the page wins | the memory looked at before the closed list |
| With a full open list, a branch missing from it is asked about | a full open list taken as whole |
| With a full open list, a remembered open branch closed since then ends | an update after T ignored |
| A merge asked about inside the grace ends after 90 minutes, from the memory | the verdict kept instead of the merge time |
| A fork's pull request holds the same commit: our branch still counts | the reference taken as the answer |
| A dropped entry on a full page: the page is still full | only kept entries counted |
| A `known.json` from the future is not believed | the check for the future removed |

`test_the_state_of_a_pull_request_is_never_guessed` asserts the order by name, which is the fault. It is rewritten to the
new order and to a second run that settles the second branch; it still allows three requests a run.

**Item 4, own word. Files: the script, `test_show.py`, `infra/prod-server/README.md`.** Too large prints exactly `board status: unreadable (large)`; no answer,
an error 500 and broken JSON print `(api)`. Broken version: the word `api` for both.

**Item 5, calls. Files: `test_show.py`, the new decision.** With 40 old branches, no run makes more than 3 requests, and that
times the timer's 12 runs is at most 36. Broken version: the limit on questions removed. The worst case is 36 of 60 an hour.

**Item 6, by hand.** On the built commit, in the ticket's own clone, once, no terminal on air:

- make a new empty folder in the session's scratch space and note `git remote get-url origin` is the plain https address;
- run `infra/prod-server/board-status` with `AGENT_PERCENT_BOARD_STATE` set, as a literal in that one command, to the new folder. That variable
  is the job's own switch for its whole state; nothing else is written by it;
- quote the line `read <n> branches`, its exit code, and `columns.json`, `known.json` and their folder's listing (no path);
- the size: `gh api` with the same query, piped to `wc -c`. That read uses the login of the session, the job does not.

It makes at most 3 calls. With the live job's 36 that is 39 of the 60 for the address. Expected today: 10 branches, or 11 once this
ticket's own is pushed. AP-61's condition 4 kept agents away from the real interface; this ticket's item asks for this one run (question 4).

**Files the job reads.** `known.json` joins the existing test that feeds each state file a pipe, a folder, a link to nowhere, bytes that do
not decode and another shape. Added for it: too large, a wrong type in each field, not a number, a number out of range. Each time the run ends well and writes the
columns. Broken versions: a plain `open` (it waits on the pipe), the shape not checked, a failed write not let go.

**Also changed:** the README's L13 row and its section; `docs/architecture.md` only if a sentence there becomes wrong; `STATUS.md`; the new decision.
Not changed: units, timer, deploy, `tools/board.py`, `services/web/`. No CI line is needed.

### A new decision

**Yes, a short one**: `docs/decisions/2026-12-21-board-status-remembers-branches.md`. No number of the old one changes: 90 minutes,
7 days, at most 36 calls. But it says that the job writes one file, and when the extra call is made. The new one states the
page, the limit and its reason, the one rule, the order, and that branch names (public already) stay in the state folder.
The old one stays `decided`, since the rest holds and it is not rewritten.

### The merge, and how to undo it

- The script's folder restarts nothing. **The tests' file does:** any path under `services/runner/` makes the deploy restart the show once, with
  the stand-in page, after an idea under way; no image is built.
- The timer takes the new script at its next run after the deploy moved the checkout. No hand step and no unit change.
- The page then shows AP-46 and AP-57 in review. The live proof is AP-63's.
- **Undo:** revert the merge through a pull request; the deploy takes it the same way. Until then the board shows `main`'s columns, as
  today. If only the columns are wrong, the timer can be stopped by whoever owns the server; after 12 minutes the page falls back by itself.

### A job that keeps failing

Today nothing raises it. The page says that statuses may lag, but nobody is told. **Not in this ticket:** the place for
it is the monitor, with a level, a reading, its public words, tests and its own broken versions. **For the `pm`:** a Task now, without waiting for a third
fault: the monitor raises a warning when `columns.json` says `ok: false`, is too old or is missing for an hour, and clears it by itself.
The ticket's own word `large` then says why.

## Evidence

- Head of the branch: `git log -1 --format=%H` gives the hash above.
- Sizes: `gh api "repos/<owner>/<name>/pulls?<query>" | wc -c`, with the script's own queries: 1,101,778 (closed, 100), 517,984 (closed,
  30), 34,784 (open), 17,041 (one branch). In the first, 64 characters of 4 bytes and no `\u` escape.
- Branches: `git ls-remote origin 'refs/heads/agent/*' 'refs/pull/*/head'` compared with the lists; `git merge-base --is-ancestor <head> <main>`.
- Memory: 30 entries of 65,536 six-byte characters are 12,356,730 bytes; reading them as JSON peaked at 27 MB (bytes included) and took 0.09 s here. The
  job's highest case, 31 MB, is an estimate at under 100 MB. The machine had about 2 GB available.
- The live job's file, read only: `ok: false`, written at 17:16 UTC on 2026-12-21.
- GitHub's documentation for the interface's limits: 60 requests an hour without a login.
- Deploy: `changed_groups` in `infra/prod-server/deploy`, `services/runner/` gives `show`; other files of `infra/prod-server/` give nothing.

## Decisions and open points

### Risks

- **Three new branches at once, no pull requests:** the third is asked in the third run, at worst 17 min 50 s after the push
  (15.5 min of runs, 2 min deadline, 20 s cache). Two builds at a time is today's most.
- **The longest description is from others' reports.** If it is wrong upwards, the answer is refused with `large`, and the board falls back.
- **An outsider** can open many pull requests from a fork. That fills the lists and costs questions, never more than 36 calls an hour and never
  a wrong column from the lists; branches then wait longer.
- **GitHub not updating `updated_at`** on a change of state would break the one rule. On all 64 closed ones it is not earlier than the closing.
- **The memory lost** means a first run again: about 40 minutes of questions, new branches first.
- `runs/AP-61/seen_to_fail.py` names text this build replaces; it belongs to AP-61's commit and is not updated.

### Left out

A page or a memory for other branches than tickets' own; deleting old branches (public content, the maintainer's); the push at
in progress (its request is open); the alarm; the measured lag (AP-63).

### Questions for the decider

1. **One extra question a run, or two?** Recommendation: **one**. Two would be 48 an hour and leave 12 for everything else on the address, to
   help only a third branch pushed in the same minutes.
2. **The order by pull request references:** it matters only without a memory, for a new branch with an old head commit. Recommendation: **keep it**; it is a few
   lines, no call, and item 3 has no exception for that case.
3. **The show restarts once**, only because the tests sit under `services/runner/`. Recommendation: **accept it**, and merge under AP-61's condition 8: no
   heavy job, no pause, the deploy not `held`. A second test file elsewhere would avoid it only if the old test could stay as it is, and it cannot.
4. **The one run by hand** makes real calls, which AP-61's condition 4 ruled out for that build. Recommendation: **allow exactly this one**; the
   tester judges its record and does not repeat it.
5. **1 MiB for each pull request**, although 512 KiB covers what GitHub writes today. Recommendation: **1 MiB**: it costs nothing until such answers come.

### In the ticket, found wrong or out of date

- 63 closed pull requests and 1,084,819 bytes are now 64 and 1,101,778.
- "A full page, each with a description of the longest length" cannot be met by the page alone: under 1 MB only one or two such entries fit. Page
  and limit have to move together.
- "Eight of them (AP-22 to AP-48)" is right for a page of 30, and AP-22 would indeed take the call on every run.

## Workflow observations

- A test file under `services/runner/` restarts the show, although nothing that runs has changed. A test that belongs to a job of
  `infra/` would sit better there.
- The fake interface gave every list in one small answer, so no check met a real size. A fake of an outside service should be given
  the size of a real answer once.
