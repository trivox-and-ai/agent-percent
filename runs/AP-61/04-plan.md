---
ticket: AP-61
stage: plan
role: planner
result: done
commit: 9a4be2efbac5fd65a56bd2e8c2e368d1bcb614f6
model: opus
tokens_out: total 125815
started: 2026-12-18
ended: 2026-12-18
---

## Summary

The plan takes **the ticket's second way, narrowed**. A small fetcher on the production server runs every five minutes
on a user timer of its own. It reads the public repository over https with no credential: the open and closed pull
requests from GitHub's unauthenticated REST interface, and the **file names only** under `board/` of each ticket's own
pushed branch (`agent/<KEY>-*`), fetched into a bare partial clone that holds commits and trees but no file contents. It
writes one small file of fixed words, `columns.json`, `{key: in-progress | in-review}`, in a state folder outside every
checkout. `board.py export --statuses <file>` lays those columns over `main`'s board. Titles, texts, ranks and every
other field stay `main`'s. The page's `/board` and any export made with the same file therefore agree by construction.
When the file is missing, failed, stale or malformed, the board shows `main`'s columns and the page says that statuses
may lag.

The bound is about 7 minutes in the normal case and 12 minutes 20 seconds in the worst case, against the ticket's 15.
No gate is loosened and nothing waits for the maintainer. No build step is heavy. The merge's deploy installs a new
timer, which restarts the show once. That deploy runs on the live show by itself, so the decider places the merge
(question 1).

Read for this plan: `CLAUDE.md`, `RULES.md` §3 to §7, the ticket and `runs/AP-61/01-03`, the admin session of
2026-12-17, `tools/board.py` (`queue`, `move`, `export_data`), `board/README.md`, `services/web/live/board.py`, `serve.py`
and the Lab script in `index.html`, `infra/prod-server/README.md` (show checkout, deploy, limits) and `deploy` (unit list,
path groups), `.github/workflows/ci.yml`, AP-28's `BoardFixture` in `services/runner/test_show.py`, AP-60's
`04-plan.md` and `06-plan-decision.md` (from its clone; not pushed), and AP-25's `04-plan.md` and `06-plan-decision.md`
(from its clone). The board and web code are the same at c6ce2f2 and at this commit (`git diff c6ce2f2 HEAD -- tools
services infra` is empty), so "fails on `main` at c6ce2f2" is checked at this commit. Nothing was run but reads and one
`git ls-remote` count (26 `agent/*` branches today).

## The three ways against the Definition of Done

| DoD item | 1. Each move merged to `main` at once | 2. The page reads pushed branches (chosen, narrowed) | 3. AP-25's exporter carries the column |
|---|---|---|---|
| 15 minutes from the push | Fails. CI takes about 12 minutes, the deploy poll up to 5, and a running deploy holds the lock for up to 4200 s (L1). That gives about 17 minutes in the good case and over an hour in the bad one | About 7 minutes typical, 12 min 20 s worst (below) | About 1 minute, once installed. But AP-25 is in review (#53), and its exporter is installed only by a follow-up ticket. The bound holds nowhere today |
| Done before the merge, closed PR, deleted branch | A move merged on `main` is final. A closed PR leaves the moved file on `main`, so it needs a revert PR | `done` on a branch maps to in review. Pull request state from the API; a deleted branch drops out of `ls-remote` | It reads the development repository's local branches. It knows nothing of pull requests or of what was pushed, and it shows unpushed state |
| Only the column from outside `main` | Holds: everything is on `main` | Holds by construction: only path names of the ticket's own branch are read, and no file content of a branch is even fetched | It reads branch board files (titles) today and would need a second filter |
| Fallback when the source cannot be read | Not applicable | `ok: false`, stale or malformed file gives `main` plus a lag sentence | AP-60's expiry rule. Needs the same sentence |
| Export and page agree | Yes | Yes, the same function with the same file | Only if the export reads `dev-state.json` too, which ties the board tool to a show-side file |
| RULES §5, read-only, AP-28 | **Loosens a gate.** Merging a move without compliance (`RULES.md` §3: compliance clears every change before it is merged) needs an admin request. A PR and a CI run per move costs Actions minutes and leaves rename conflicts on every branch (AP-33's retro). With the full finish checks per move, the bound is lost and tokens are spent (§6) | Nothing reaches `main` but through this ticket's PR. The fetcher never pushes and has no credential. The board is still written only by `board.py` | Same as 2 |
| Survives ADR-002's later split of the two servers | Yes | Yes: it reads the public repository, not the development tree | No: it reads the development repository on the same disk |

Way 1 is rejected on the bound and on cost, so no admin request is needed: no plan chooses it. Way 3 is rejected
because it depends on two things that are not merged or installed, and because it reads unpushed local state. It stays
a place where AP-60 and AP-32 take the **stage** and the agent. AP-61 adds no stage, as the DoD allows ("where the fix
has one").

## The design

### The rule for a ticket's shown column

For each ticket on `main` (the checkout the page runs from):

1. If `main` says `done` or `cancelled`, that column stands. A branch never reopens or closes a ticket.
2. Candidate branches are the ones whose names fully match `agent/(AP-[0-9]{1,6})-[a-z0-9-]{1,60}`. Only the branch of
   the ticket's own key counts. This follows the naming of `RULES.md` §5, so a pm branch that reranks other tickets
   says nothing about them.
3. A candidate counts while it exists on the remote **and** one of these holds:
   - it has an open pull request whose head is in this repository (`head.repo.full_name` equals the repository; a
     viewer's fork named `agent/AP-1-x` changes nothing);
   - it has no pull request at all (pushed before its PR, the usual case for in progress);
   - its pull request was merged less than 30 minutes ago. This covers the deploy's lag after a merge (L1, 10 min) and a
     margin, so a just-merged ticket does not flicker back to backlog.

   A branch whose latest pull request is closed without a merge, or was merged longer ago than that, counts no more.
4. On a counting branch, the ticket's file name `board/<column>/NNN-<KEY>.md` gives the column. `in-progress` and
   `in-review` are taken as they are. `done` becomes `in-review`, because done on the page means merged. `backlog`,
   `todo`, `cancelled`, a missing file or two files give nothing.
5. The shown column is the furthest of `main`'s and the counting branches', in the order backlog < todo < in-progress <
   in-review. With two own branches, the furthest one wins.
6. A key that is not on `main` adds no row, because the title would come from outside `main`.

### Where the data lives and how it is fetched

- **State folder:** `$AGENT_PERCENT_BOARD_STATE`, else `$XDG_STATE_HOME/agent-percent-board`, else
  `~/.local/state/agent-percent-board`, read the way the monitor's `state_folder()` reads its own. It is outside the
  show's checkout and outside the development work folder, and it is not in Git. It holds:
  - `branches.git`: a bare clone made with `--filter=blob:none`;
  - `columns.json`;
  - a lock file.

  The show's checkout gets no new ref and no unreviewed object, so `guard`, `show-checkout` and the deploy's
  local-change refusal see nothing new.
- **Fetch:** `git ls-remote` of `refs/heads/agent/*`, then
  `git fetch --depth=1 --filter=blob:none --prune --no-tags origin '+refs/heads/agent/*:refs/b/*'`, then
  `git ls-tree -r --name-only refs/b/<branch> -- board/`. Only names are read. Lazy fetching is off
  (`GIT_NO_LAZY_FETCH=1`, git 2.53 here), so no blob is ever pulled in. Before each fetch, `gc --prune=now` keeps the
  store small.
- **Pull requests:** two GETs to `https://api.github.com/repos/<owner>/<repo>/pulls`, one with `state=open` and one
  with `state=closed&sort=updated`, `per_page=100`. The owner and repository are parsed strictly from the show
  checkout's `remote.origin.url`, as `https://github.com/<owner>/<repo>(.git)?`; anything else is unreadable. Only
  `head.ref`, `head.repo.full_name`, `state` and `merged_at` are taken. Titles and bodies are dropped at parse. If a
  candidate is absent from a full page of closed PRs, one `head=<owner>:<branch>` call settles it, at most 3 per run.
  That is at most about 60 calls an hour against GitHub's unauthenticated limit of 60 per address; the planned use is
  24 an hour. A 403 or 429 counts as unreadable.
- **No credential on screen or used:**
  - it runs only under the user timer, never in a terminal;
  - git runs with `-c credential.helper=`, `GIT_TERMINAL_PROMPT=0` and `GIT_ASKPASS=/bin/false`, under an environment
    cleared of `GIT_*`, `GH_*` and `GITHUB_*`;
  - urllib sends no `Authorization` header;
  - `gh` is never called;
  - stdout and stderr hold fixed words only (deploy L6), so the journal shows "board status: read N branches" or "board
    status: unreadable (fetch)";
  - the repository is public, so nothing here needs a credential that does not exist (`RULES.md` §4 not touched).
- **Write:** `columns.json` = `{"version": 1, "at": "<UTC>", "ok": true|false, "columns": {"AP-n": "in-progress"|"in-review"}}`.
  It is written to a temporary file and renamed, and it is capped at 64 KB. Any failure in a run writes `ok: false` at
  once, so the page falls back immediately and not only after the file goes stale. Before the rename,
  `check_private.Scan` reads the whole file as defence in depth (AP-25's pattern), although the vocabulary is closed.

### The timer and the bounds

`infra/prod-server/agent-percent-board-status.{service,timer}`: `OnUnitActiveSec=5min`, `OnBootSec=1min`,
`AccuracySec=10s`, `TimeoutStartSec=150`. The script has a run deadline of 120 s (`ls-remote` 30 s, each API call 10 s
and 1 MB, fetch 60 s), after which it writes `ok: false`. The deploy's `UNIT_FILES` and `TIMERS` get both entries, so the
deploy installs and enables them from the merged commit. The timer has its own lock and does not depend on the deploy's,
which can be held for 4200 s.

- **Push to the page, typical:** up to 5 min 10 s until the next run, about 30 s for the run, and up to 20 s for the
  page's cache: about 6 minutes.
- **Worst case for a move:** 5 min 10 s + 120 s + 20 s = 7 min 30 s.
- **Branch deleted or PR closed, worst case:** the same 7 min 30 s. If the timer has died, `columns.json` is ignored
  once it is older than 12 minutes (by its `at` and the server's clock, with a clock step treated as unreadable). The
  worst case is then 12 min + 20 s.
- All are under 15 minutes.

### Export and page

- `tools/board.py export [--out F] [--statuses F]`: the overlay is a pure function over the parsed file. There is still
  no git in the export, and AP-28's `test_export_to_stdout_reads_only_and_runs_no_git` stands. It changes only `status`
  and the queue order, which is recomputed over the shown columns so that in-review tickets lead as
  `docs/workflow.md` takes them. It adds `"statuses": {"source": "branches"|"main", "age": <s>|null}`. `file` keeps
  `main`'s path, the link that exists. `validate` never reads the file.
- `services/web/live/board.py` passes `--statuses <state folder>/columns.json` and passes `statuses` through.
- The Lab script shows the fixed sentence "Ticket statuses may lag: only merged moves are shown just now." when the
  source is `main`. It is set with `textContent`, next to AP-28's "could not be read" line, which is not changed.
- **`dist/board.json`:** CI runs `board.py export` on `main` without a statuses file, so it says `source: main`. That is
  honest, and it agrees with the page whenever the page's source is also `main`. With the file, the same command on
  the server gives the page's columns, and check F proves it. No website reads `dist/board.json` today. The ticket
  that answers architecture question 6 for the website (AP-4, "An ADR decides ... how board and pipeline status reach
  it") must build it on the server with `--statuses`, or accept `main`'s columns. A comment on AP-4 says so.

### What new data reaches the page, and how the scan covers it

The only new values are an enum per known key (`in-progress` or `in-review`) and `statuses.source`, `"branches"` or
`"main"`, with a number. Branch names, pull request titles and bodies, commit messages and branch file contents never
enter `columns.json`, the export or `/board`. Blobs are not even on the server. Covered by:

- check D, with planted values;
- the closed vocabulary, enforced at read in `board.py` (an unknown key or value is dropped and the source becomes
  `main`);
- the whole-file scan before the rename;
- AP-28's existing "the server's answers over the real board hold nothing private" test, run over a board with the
  overlay.

## Checks (each seen to fail; table rows are the build's checklist)

The fixtures are a temporary Git repository as `main` (built like AP-28's `BoardFixture`), a local bare repository as
`origin` reached by `file://` in the tests, and a fake pull-request API on loopback, served by a thread in the test.
The fetcher takes the remote and the API base as function arguments in tests, never from the environment, so a setting
cannot point the production unit elsewhere. All of this is light.

| # | DoD | Check | Broken version / seen to fail |
|---|---|---|---|
| A | 1 | `test_show.py` `BoardStatus.test_moves_on_unmerged_branches_show`: AP-1 moved to in-progress on `agent/AP-1-a` and AP-2 to in-review on `agent/AP-2-b`, both pushed to the fixture origin with no PR. The fetcher runs once, then `board_answer("")` gives in-progress and in-review | **First run on `main` (this commit) with only the page side stubbed in: both show backlog, FAIL recorded.** Then the build |
| B | 2 | (i) static: from the timer unit, `OnUnitActiveSec + AccuracySec`, plus the script's run deadline and `board_page.CACHE`, at most 900 s, with the 12-minute staleness + CACHE at most 900 s; (ii) dynamic: on the fixture, push → the fetcher's run (loop interval shortened) → `/board` over a real `serve.py` on a free port, three runs, each component timed and the sum projected with the real interval under 900 s; (iii) live, after the deploy: the next real move pushed by any ticket is timed from the push (`git log` time of the pushed commit) to loopback `/board` showing it, read-only, written into the deploy-stage record | (i) interval set to 20 min: FAIL; run deadline removed and a fake API that hangs: (ii) FAIL over its cap; staleness 20 min: FAIL |
| C | 3 | Cases: branch says `done` → in-review; PR closed unmerged → `main`'s column; branch deleted (`--prune`) → `main`'s column; PR merged 31 min ago → `main`'s; merged 5 min ago → in-review; a fork PR named `agent/AP-1-x` → nothing; a pm branch moving AP-1 → nothing | `done` passed as done; PR state ignored; `--prune` removed; fork check removed; any branch counted |
| D | 4 | The branch changes AP-1's title, problem, DoD and comments, and puts values assembled at run time (an email, a home-like path, an IPv4, a dotted host name, a token-shaped string) in the title, the branch name suffix, the commit message and the fake PR title and body. Assert: none of them is in the bytes of `columns.json`, the export (file and `-`), `/board` and `/board?key=AP-1`, or the fetcher's stdout and stderr; the title equals `main`'s; `git cat-file --batch-all-objects --batch-check` in `branches.git` lists only commits and trees. Failure messages name the kind of value, never the value (AP-60 condition 7) | Overlay takes the whole ticket from the branch; fetch without `--filter=blob:none`; the PR title kept in the file; the scan before rename removed |
| E | 5 | Each: file missing; `ok: false`; unparsable; over 64 KB; `at` 13 min old; `at` in the future by more than 5 min; an unknown column; a key not on `main`; API 403; fetch failure. The export says `source: main` with `main`'s columns, and the Lab script under `node` (AP-28's harness) shows the lag sentence. A fetch failure writes `ok: false` | Fallback keeps the last columns; staleness ignored; sentence removed; an unknown value passed through |
| F | 6 | On one fixture with a statuses file: the columns of `export --out F`, `export --out -` and `/board` are equal for every key. Without the file, `export` says `source: main` | The overlay placed in `services/web/live/board.py` instead of `board.py`: FAIL |
| G | 7 | Full `test_show.py` (AP-28's `BoardList`, `BoardPath`, node checks), `tools/board.py --self-test`, `test_deploy.py` with the two new units, `check_private.py --self-test`, all in CI. `check.py`'s path lists unchanged, so `/board` stays the one read-only route and a POST stays refused. A static check: the fetcher holds no `push`, no `gh` and no `Authorization` | A unit added to the folder but not to `UNIT_FILES`: `test_deploy` FAIL; `push` added to the script: FAIL |

`runs/AP-61/seen_to_fail.py` applies each broken version to a scratch copy and records the failing and passing output.
The build record shows both for every row.

## Steps

1. Branch `agent/AP-61-board-status` (exists). Move AP-61 to in-progress only after the plan decision (`board.py move`).
2. Check A on this commit first: record its FAIL.
3. `tools/board.py`: `--statuses`, the overlay, `statuses` in the export, the queue over shown columns, and self-tests.
4. `infra/prod-server/board-status` (script, standard library), `test_board_status.py`, and the two units. Add them to
   the deploy's `UNIT_FILES` and `TIMERS`, update `test_deploy.py`, and add the new test to CI.
5. `services/web/live/board.py` and the lag sentence in `index.html`; `BoardStatus` tests in `test_show.py`.
6. `seen_to_fail.py`; the build record with every row's fail and pass.
7. Propagation (`RULES.md` §7):
   - `board/README.md` (export row);
   - `infra/prod-server/README.md` (the timer, the state folder, the limits row);
   - `services/web/README.md`;
   - `docs/architecture.md` question 6;
   - `docs/decisions/2026-12-18-board-columns-from-pushed-branches.md`, which binds where a shown column may come from;
   - a comment on AP-4 (the export for the website), a comment on AP-60 (it reads `statuses.source` and the shown
     columns, and still takes the stage from AP-25);
   - `STATUS.md`.
8. `finish`. After the merge's deploy, check B(iii) on the next pushed move, in the deploy-stage record.

## Heavy or not

- **Light:** every step above. The tests use local Git repositories, a loopback fake API and `serve.py` on a free port
  with a scratch results folder, as AP-28's tests do. There is no browser, no container and no show command. The lag
  sentence is proven under `node`, which AP-28's decision ruled light.
- **Not done here, and not needed:** a browser screenshot of the sentence. If the decider wants one, it is heavy and
  waits for the slot.
- **Touches the live show, run by the deploy and not by an agent:** the merge changes unit files under
  `infra/prod-server/`, so the deploy's group is *show*. It restarts the show once, waits for an idea under way and
  installs the timer. `services/web/live/` also changes, which the *show* group covers.
- **B(iii):** reading loopback `/board` on the live server is light (it "never wakes the lab"). It waits for a real move.

## Open questions for the decider

1. **The show restart at the merge.** The new units under `infra/prod-server/` make the deploy restart the show. Accept
   this, so that the merge is placed when no heavy job runs and the show is not mid-attempt? Or put the units under a
   folder the deploy treats like `infra/monitor/` (no show restart), which needs a change to the deploy's
   `changed_groups` and its tests?
2. **Branches with no pull request count.** This meets "from the push", but an abandoned pushed branch shows its ticket
   in progress until the branch is deleted. Is that acceptable, or should such a branch count only for, say, 7 days
   after its head commit?
3. **The 30-minute grace after a merge.** It keeps a just-merged ticket from flickering back while the deploy lags.
   Approve the length?
4. **The unauthenticated GitHub API.** It is used within its published limits, with no account and no credential.
   Confirm that this raises no platform-terms doubt (`RULES.md` §4). The address's 60 calls an hour are shared with
   anything else on the server that calls the API without a login. The planned use is 24.
5. **The ticket's version line.** The reviewer noted that c6ce2f2 is not on `main`. The code is identical at
   9a4be2e, and check A is run there. Is that accepted as "seen to fail on `main` at c6ce2f2"?

## For the maintainer

Nothing is required: no money, no account, no credential and no loosened gate. Two things to know:

- the server will make up to about 24 unauthenticated calls an hour to GitHub's public API;
- `dist/board.json` from CI keeps `main`'s columns and says so, until the website's export route (AP-4) is decided.

## Workflow observations

- The ticket's DoD measures "from the push", but the workflow pushes a ticket's branch only at the finish step, so
  "in progress" shows only for a branch pushed early. If the maintainer wants in progress seen at once, the finish
  skill (or `/run`) could push the branch when the ticket moves to in-progress. That is a process change for the
  supervisor or the `pm`, not this ticket.
