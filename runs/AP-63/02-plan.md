---
ticket: AP-63
stage: plan
role: developer
result: done
commit: 78e166ad39412f883e19497092c02cb69f0833f5
model: opus
tokens_out: total 137650
started: 2026-12-22
ended: 2026-12-22
---

## Summary

One new read-only script, `infra/prod-server/board-lag`. It reads the live page's `/board` on loopback every 30 seconds,
renders it through the page's own Lab script under `node`, and fails if the ticket's row does not name the new column
within 15 minutes of the push. The live measurement is the push of this ticket's own move to in review at `finish`
step 1. The coordinator runs it, the reviewer checks item 1 independently, and the tester judges both records and runs
every offline case. Nothing restarts at the merge. Nothing for the maintainer.

## What was done

Read for this plan: `RULES.md`; `CLAUDE.md`; the ticket with its three comments; `runs/AP-63/01-pm.md`;
**`.claude/skills/finish/SKILL.md`**, whose first paragraph this plan is checked against at the end, and its steps 1
and 2. Also read: `runs/AP-61/06-plan-decision.md` (conditions 8, 11 and 12, ruling 7) and `runs/AP-61/retro.md`
(proposals 1 to 4); `runs/AP-68/01-plan.md` and `08-close.md`; `runs/AP-69/02-plan.md` (the model for this record),
`04-plan-decision.md` and `10-close.md`; and `admin/requests/2026-12-22-tester-outside-call.md`. In the code:

- `infra/prod-server/board-status` (head and constants);
- the board status's timer and service units;
- `infra/prod-server/README.md` (the deploy, L13, L14, the board status section);
- `infra/prod-server/deploy` (`NOTHING`, `changed`, the public deploy record);
- `services/web/live/board.py` and `serve.py` (`/version`, `HOSTS`);
- the Lab script in `services/web/live/index.html` (`labState`, `LAB_POLL`, `LAB_LAG`);
- `LAB_NODE` and `LabPage` in `services/runner/test_show.py`;
- `tools/board.py` (`STATUS_STALE`, `STATUS_FUTURE`);
- `.github/workflows/ci.yml` and the head of `tools/check_ci_tests.py`;
- `.claude/hooks/private_data.py` and `show_checkout.py`;
- `.claude/agents/reviewer.md` and `tester.md`.

No repository file but this record was written. No suite was run. I made no request to GitHub, the live page, or the
live units, journal or state folders. The only thing I ran was one measurement in the scratch space: `LAB_NODE`,
taken out of `test_show.py` by `ast` without importing it, rendered a 39-row answer of today's board in 0.08 to 0.10 s
(3 runs, node v22, this machine).

### What the ticket needs, and what is already there

- **The timer.** AP-68 made the deploy switch it on by itself; the pm saw it on at 17:10 UTC on 2026-12-21. AP-69 fixed
  the run that then failed on GitHub's answer size. AP-69's merge, f7b460b, touches `services/runner/test_show.py`, so
  its deploy is a *show* deploy. The timer runs the show checkout's script, so the fix is live as soon as that
  checkout holds f7b460b.
- **The row.** Since AP-61 the Lab row says "in progress" or "in review" (`labState`), plus " · blocked by ..." when a
  blocker exists. The page polls every 30 s (`LAB_POLL`), and the server keeps its answer for 20 s (`CACHE`).
- **The harness.** `LAB_NODE` in `test_show.py` already renders the Lab script under `node` with a hand-made DOM. It
  is what CI's `LabPage` checks use.
- **The bound, by calculation only.** The worst case from a push to the row is about 8 minutes:
  - the timer every 5 min, with `AccuracySec` 10 s;
  - the run's deadline, 120 s;
  - the page cache, 20 s;
  - the check's own poll, 30 s.

  These are constants of the code, not measurements. The pass rests on the live measurement only, never on this sum.

### The design: `infra/prod-server/board-lag`

Python, standard library and `node` only. About 150 lines; that figure is an estimate.

    board-lag <KEY> <in-progress|in-review> <pushed-at, UTC, YYYY-MM-DDTHH:MM:SSZ>   measure; exit 0 shown in time, 1 not, 2 cannot measure
    board-lag --look <KEY> <in-progress|in-review>                                   one read, no timing; exit 0 when the row shows it

1. **The timer, first.** `systemctl --user is-active agent-percent-board-status.timer` and `is-enabled` on the same
   unit. Each call is one command with a 10 s timeout, and the answer is printed only from a closed set of words.
   Anything but `active` and `enabled` prints `timer: <word>` and ends with 1 before anything else is read.
2. **The page.** Each poll makes two GETs: `http://127.0.0.1:<port>/` (the page's own HTML, so the script that is
   rendered is the one the viewer is served, whatever has merged since) and `/board`. The port defaults to 8018 and
   can be changed only by `--port`, for the tests. Each GET has the `Host: 127.0.0.1` header, a 10 s deadline for the
   whole answer (read with `read1`, as AP-69 condition 1 requires), and a cap of 1 MiB. Today the HTML is 37,086
   bytes. The whole board export is 298,610 bytes, which is more than `/board` sends. A stand-in's answer (503,
   `updating`, not JSON, no `startLab`) counts as "not shown" for that poll. It is never a failure of the check itself.
3. **The render.** The poll runs `LAB_NODE` with `node -e`, a 30 s timeout and the answer on stdin. `LAB_NODE` is taken
   from `services/runner/test_show.py` by `ast.parse`, never imported. The file is opened without following a link and
   without waiting, must be a regular file, and is capped at 1 MiB. The ticket's row is found by a full match of the
   key in cell 1. Its state cell is mapped to a closed word: `in progress`, `in review`, `other` or `no row`. The column
   shows when the cell equals the expected words or starts with them followed by " · ".
4. **When it counts.** The row shows the expected column **and** `statuses.source` is `branches`. A row that `main`
   gives on its own does not prove the branch path (item 1).
5. **The time.** At the start the script reads the wall clock once:
   - it refuses a `pushed-at` more than 5 min in the future (exit 2);
   - it refuses one that is already past the limit (exit 1).

   After that, the time passed is the start offset plus `time.monotonic()`, so a clock step does not move it. The poll
   comes every 30 s, the page's own rhythm. The limit is 900 s. `--limit` may only lower it, for the tests, and the
   script refuses any value above 900.
6. **What it prints**, in fixed words, numbers, the column words and a commit hash only:
   - `timer: active, enabled`;
   - `page: head <40 hex>`, from `/version`;
   - one line per poll: `+<s> s: <closed word>, source <branches|main|other>, columns <age> s old`;
   - at the end, `shown AP-63 in review after <s> s` or `not shown within 900 s`.

   It never prints a title, the page's text or a host name. Exit 2 also covers: `node` missing, the harness not found,
   and bad arguments.

`--look` makes one read with the same steps 1 to 4 and prints the same lines without a time. It is how the reviewer
checks item 1 on its own (below).

Not changed: `board-status`, the units, the timer, the deploy, `tools/board.py` and `services/`. The check only reads.

### Where the live measurement comes from, and who does what

The measured move is **AP-63's own move to in review**, pushed at `finish` step 1. The branch is
`agent/AP-63-board-lag`. It is not pushed earlier: pushing at in progress is still the maintainer's open question
(`admin/requests/2026-12-18-push-at-in-progress.md`). So the first push is a new branch, and since AP-69 the board
status asks about a new branch first. Under the open request
`2026-12-22-tester-outside-call.md`, no tester makes a live read:

| Who | What | Outside it touches |
|---|---|---|
| Coordinator, before the build | Reads `/version` and `/deploys` on loopback and gives the builder the head and the last deploy's `result` and `target` | the live page, read-only |
| Builder | `git merge-base --is-ancestor f7b460b <the head given>` in its clone and quotes the exit code; writes the code, the tests and the broken versions | none |
| Coordinator, at `finish` step 1 | The commands below: the time, the push, the check run detached, then `runs/AP-63/NN-lag.md` (stage `deploy`) quoting all the output, committed and pushed before step 2 | GitHub (the push), the live page and the timer's state, read-only |
| Reviewer, in step 2 | Repeats item 1 alone: `board-lag --look AP-63 in-review`, `/version` and ancestry, the public deploy record of f7b460b's deploy; reads `NN-lag.md` against the code | the live page and the timer's state, read-only; `git fetch` |
| Tester, in step 2 | Every offline case and its own broken versions in its own clone; judges `NN-lag.md` and the review's live reads | none |

**How the build confirms that AP-69 is live.** Before the build starts, the coordinator runs, each alone:

    curl -s -m 10 http://127.0.0.1:8018/version
    curl -s -m 10 http://127.0.0.1:8018/deploys

The coordinator gives the builder `head` and the newest record's `target`, `result` and `started`. The builder runs
`git merge-base --is-ancestor f7b460b <head>` and quotes its exit code in the build record. "No hand step" is shown by:

- a record whose `result` is `deployed` and whose `target` holds f7b460b;
- the coordinator's statement that nobody ran `deploy` by hand.

If that deploy was `held` or rolled back, the build stops, a Bug is filed, and the line takes the next ticket.

**The commands at `finish` step 1**, from the ticket's clone, after CI's wait as the skill says. Each command stands
alone, and every value is written out:

1. `date -u +%Y-%m-%dT%H:%M:%SZ`, just **before** the push. Taking the time before the push can only make the
   measured lag longer than the true one.
2. `git push -u origin agent/AP-63-board-lag`
3. `infra/prod-server/board-lag AP-63 in-review <the time of 1>`. It runs detached, because it can outlast the command
   timeout. Its output goes to a file in the session's scratch space, and its exit code goes to a second file by
   `; echo $? > <file>`. The pid is kept in a third file in case it has to be stopped.
4. When the exit file exists (at most about 16 minutes), the coordinator writes `NN-lag.md`. It quotes the output
   whole, the exit code, the pushed commit, and the line `timer: active, enabled`.

The pull request is opened after the push, as step 1 says. If the PR opens before the first run, the branch is
settled from the open list. If not, it is a branch without a pull request, which counts for 7 days. Both are right.

### Checks for each item

All tests go into a new file, `infra/prod-server/test_board_lag.py`, and get one line in `ci.yml`:
`python3 -B infra/prod-server/test_board_lag.py`. `check_ci_tests.py` needs that line.

The tests run the script as a program, from the path named by `BOARD_LAG` (default: the file beside them), against:

- a loopback server of the test's own, on port 0, that serves scripted answers in turn and counts every request;
- a stub `systemctl` first on `PATH`, which records its calls;
- for the time cases only, the script imported by path with `time` patched.

Broken versions are applied by `runs/AP-63/seen_to_fail.py`. Each is an exact text that the script asserts occurs
once, in a copy of the script named by `BOARD_LAG`. The runs use `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`. One row
per case:

**Item 1: timer active, `source: branches`.**

| Check | Broken version it fails on |
|---|---|
| Stub says `inactive`: exit 1, `timer: inactive`, no request to the page (the server counts 0) | the timer check removed |
| Stub says `active` but `disabled`: exit 1 | only `is-active` asked |
| Stub prints a long or odd word: printed as `other`, exit 1 | the stub's text echoed |
| The row says in review, `source` is `main` for the whole limit: exit 1 | the source not checked |
| **The real way, the timer stopped.** The test's server serves the clone's own `index.html` and the real `board.py` `board_answer`, with `AGENT_PERCENT_BOARD_STATE` set to a fresh scratch folder (nothing writes there: the timer is stopped). A ticket in backlog on the clone's board is picked from its own export. With no `columns.json`: exit 1, `source main`. With one 13 min old: exit 1. With a fresh one naming the ticket in review: exit 0 | fresh case: the `Host` header left out (the test's server applies `serve.py`'s `HOSTS` rule and answers 403, so it never shows). The two stopped cases pass on no broken check, because `main` has the ticket in backlog; they show the chain through the real board tool ends in exit 1 when the timer stops, which is the ticket's own example |

**Item 2: at most 15 minutes from the push, measured to the rendered row.** `--limit 3` and polls every 0.2 s:

| Check | Broken version |
|---|---|
| Row shows at 1 s: exit 0, `after 1 s` (allowing for the poll) | the comparison inverted |
| Row shows only after the limit: exit 1 | the limit comparison removed |
| `pushed-at` 2 s ago and the row at 2 s: exit 1, because the time counts from the push and not from the start | the time taken from the check's start |
| The JSON says `in-review` but the page served is the pre-AP-61 Lab script ("in work"): exit 1 | the JSON's `status` read instead of the rendered cell |
| Expected in review, row says in progress: exit 1 | any `b-work` row counted |
| "in review · blocked by AP-1" counts | the cell matched by equality only |
| A row for AP-630 does not count for AP-63 | the key matched by prefix |
| `pushed-at` 6 min ahead: exit 2; 4 min ahead: measured | the future check removed |
| The wall clock steps back 10 min halfway (patched): the end comes at the limit by `monotonic` | the time taken from `time.time()` on each poll |
| `--limit 901`: exit 2 | the cap on `--limit` removed |

**Item 3: committed, seen to fail, the record quotes time and timer.** The rows above are the failures. The live
quote is `NN-lag.md`. One more check: the output of every case above holds only the closed words, numbers and hex.
Fed a title and a page text with a marker in them, the marker never appears in the output. Broken version: the state
cell printed as found.

**Input the check did not write (finish skill: limits and files).**

| What grows or goes wrong | Check | Broken version |
|---|---|---|
| `/board` one byte over 1 MiB | not shown for that poll; one exactly at the cap is read (cap lowered in the test) | the cap removed |
| An answer without end (no length) | dropped just above the cap; the server counts what it sent | a plain `read()` |
| An answer that trickles below each wait | the poll ends at its 10 s deadline (lowered in the test), and the run ends by limit + one request + one render | `read(65536)` in the loop (AP-69 condition 1) |
| 503, `{"updating": true}`, not JSON, refused connection, a page with no `startLab` | not shown for that poll, the next poll comes, and the stand-in ends in exit 1 at the limit | the first error taken as the end (exit 2) |
| `node` hangs (a stub that sleeps) | exit 2 at the render timeout (lowered); the stub counts its start | no timeout on `node` |
| `node` missing | exit 2, `cannot render` | it falls back to the JSON |
| Two checks at once | each makes 2 GETs per 30 s against a page that caches 20 s; nothing is shared, nothing is written; no test, by reason | — |
| The timer's `AccuracySec`, the page cache, the board status's one question a run | in the calculated 8 min; the live measurement takes them as they are | — |

**The one file the check reads, `services/runner/test_show.py`** (for `LAB_NODE`). Each of these is fed in a copied
tree: bytes that do not decode, a file without `LAB_NODE`, `LAB_NODE` that is not a string, a folder, a named pipe
with no writer, a link to nowhere, and a file over 1 MiB. Each ends with exit 2 `cannot render`, within 2 s, and
never waits. Broken versions:

- a plain `open` (it waits on the pipe);
- the link followed;
- the shape not checked (it raises a traceback, which the check rejects as a crash: exit code 1 and not 2).

Nothing is killed or stopped by the check, and it has no clean-up of its own, so no simulated crash applies. Its only
"stop" is the limit, and each limit case asserts the request count the server saw.

**Also changed:**

- `infra/prod-server/README.md`: a short "Measuring the lag (AP-63)" part in the board status section; L13 names the
  check.
- `.github/workflows/ci.yml`: one line.
- `STATUS.md`.
- No new decision: the 15 minutes, 90 minutes and 7 days stand as decided on 2026-12-18 and 2026-12-21. The check adds
  no number that binds.

### The merge, and how to undo it

- Every changed path falls under `NOTHING` in `deploy` (`infra/prod-server/` outside its units, `.github/`, `runs/`,
  `docs/`, `STATUS.md`). The deploy switches the checkout and restarts nothing.
- When to merge: AP-61's condition 8. Nobody holds the heavy slot, no pause is in force, and the deploy's last result
  is not `held`. The finish record states all three with the time.
- **Undo:** revert the merge through a pull request. Nothing ran and nothing was written on the server.
- **If the live measurement fails** (exit 1): item 2 is not ticked and AP-63 does not close. A Bug against the board
  status is filed with the measured time and linked. AP-63 is blocked by it, and once it is fixed AP-63 measures the
  next pushed move to in review of any ticket, as AP-61's condition 11 allowed. A second failure is the case the pm
  named for AP-70.

## Evidence

- Base: `git rev-parse HEAD` gives the hash above. f7b460b is AP-69's merge, and the pm's commit follows it.
- `deploy`, lines 107 to 108: `NOTHING` holds `infra/prod-server/`. Line 556: only `.service` and `.timer` under it
  give *show*.
- `serve.py` line 75: `HOSTS` holds `127.0.0.1`. Line 238: `/version` answers `head` and `started`.
- `index.html` line 198: `LAB_POLL = 30000`. Line 227: the row words. `board.py` line 22: `CACHE = 20`.
- Timer: `OnUnitActiveSec=5min`, `AccuracySec=10s`. `board-status`: `DEADLINE = 120`, `HEAD_CALLS = 1`.
- Measured here: `LAB_NODE` taken out by `ast` and run by `node` v22.23.3 rendered 39 rows in 0.08, 0.08 and 0.10 s.
  `index.html` is 37,086 bytes. `tools/board.py export --out -` is 298,610 bytes.
- `python3 tools/check_private.py files` is to be run by the coordinator on commit. This record holds no address but
  loopback and the public port named in the README.

## Decisions and open points

### Questions for the decider

1. **The live run is the coordinator's, item 1 is also read by the reviewer, and the tester judges both.**
   Recommendation: **yes**. That is what the pm's comment and the open request's cheapest alternative say. The finish
   skill counts a proof that "only the builder can make" as none; the coordinator and the reviewer are not the builder.
   But the tester cannot repeat these reads until the request is answered. The decider should say whether that is
   enough for items 1 and 2.
2. **Seen to fail by the real board tool and page script behind the test's own loopback server, with a stub
   `systemctl`**, not a test install of units. A test install would enable units in the live user manager under
   another prefix, and the finish skill treats that manager as a resource the checkers may not touch.
   Recommendation: **yes**.
3. **The page's script is read from the live page, not from the clone.** If AP-60 changes the Lab list first, the
   check renders what the viewer gets. If `LAB_NODE` no longer fits the list, it says `cannot render` and does not
   guess. Recommendation: **yes**.
4. **`LAB_NODE` is read by `ast` from `test_show.py`**, one source and no import. The alternative is moving it to a
   shared file under `services/`, which would restart the show or the page at the merge. Recommendation: **ast**.
5. **The measured move is AP-63's own push at `finish` step 1**, and not a push at in progress, which is the open
   request. Recommendation: **yes**.

### Risks

- **Another new ticket branch pushed in the same minutes.** The board status asks about one branch a run. A third one
  at once can pass 15 minutes; that case is not held in L13. The coordinator pushes AP-63 at a time when no other
  ticket branch is being pushed and says so in `NN-lag.md`. AP-60 in the heavy slot may push. If it does, the
  measurement waits for the next quiet minute; this ticket is light and waits rather than measure a known worst case.
- **A deploy during the window.** A merge by another ticket in those 15 minutes puts the stand-in on the page. The
  check counts that as not shown, and the stand-in alone could fail it. The coordinator does not merge anything while
  the check runs.
- **Clock skew between this machine and GitHub** does not matter: both times come from this machine's clock.

### Left out

- An alarm for a job that keeps failing (AP-70).
- Pushing at in progress (open request).
- A browser screenshot. AP-61's decision found it heavy and not needed.
- A permanent watch of the lag.

### In the ticket, found wrong or out of date

- "Confirm the deploy installed and enabled" the timer: AP-68's deploy already did that on 2026-12-21. Item 1 now
  checks that the timer is still active and enabled after AP-69's deploy.
- Item 2 says "to the page's answer". This plan measures to the **rendered row**, as AP-61's ruling 7 asks. That is
  stricter, not looser.

## Checked against the finish skill's first paragraph

- A guard's allow-and-deny rule: the check is not a guard; it denies a pass unless a closed set of conditions holds.
- One row per case, each with its own broken version, applied by a committed script with exact text, `python3 -B` and
  `PYTHONDONTWRITEBYTECODE=1`: yes, see the tables.
- Stops counted: the limit cases assert the server's request count, and the `node` and `systemctl` stubs count their
  calls. No kill applies.
- Limits: 15 minutes against a page that grows, trickles, stands in or never ends, a clock step, a slow `node`, two
  runs at once, and the timer's `AccuracySec`. Each is fed or argued above.
- Files read: `test_show.py`, fed bad bytes, other shapes, a folder, a pipe and a link to nowhere. Missing or
  unreadable counts as `cannot render`, never as a wait.
- A check for each item before the merge: items 1 and 3 offline in the tester's clone; items 1 and 2 live, by the
  coordinator and the reviewer (question 1). Nothing is left to a run after the merge. The live proof runs before step
  2, on the pushed branch.
- Figures: the pass rests on the measured time against the ticket's 15 minutes. The 8 minutes is a calculation and the
  plan does not rest on it. The render time and the sizes were measured here.
- Commands for the server: each stands alone, with literal values. The long one runs detached with its exit code in a
  file and a pid file. Nothing touches the show checkout, the live units or the live state folder. The live reads
  (`/version`, `/deploys`, `/board`, `/`, `systemctl --user is-active/is-enabled`) are marked here as touching the live
  page and the user manager read-only, so that their owner can refuse them before the decision.
- No command set here is refused by a hook. The `curl` calls go to loopback, not to GitHub's API, and nothing writes
  into the show checkout.

## Workflow observations

- The ticket's "seen to fail with the timer stopped in a test install" assumes that a test install is light. Since AP-61
  a test install means units in the user manager, which the finish skill keeps checkers away from. A ticket that names
  a way to fail should name one that the tester can run.
- A check that needs a pushed move can only run inside `finish` step 1, between the push and the three agents. The skill
  has no place for such a record, so this plan puts it in step 1 and commits it before step 2.
