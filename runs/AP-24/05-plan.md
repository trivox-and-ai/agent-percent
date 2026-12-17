---
ticket: AP-24
stage: plan
role: developer
result: done
commit:
model: claude-sonnet-5-5
tokens_out: total 116905
started: 2026-12-16
ended: 2026-12-16
---

## Summary

This plan replaces `02-plan.md`. The design of 02 stands (a user timer polls the public repository with `git ls-remote`;
one Python command, `infra/prod-server/deploy`, waits for a running idea, builds only when the monitor allows it,
switches the show's own checkout, restarts only what changed, checks four things and rolls back to the last good
commit) and takes in the ten conditions of `04-plan-decision.md` and the Definition-of-Done items that came from AP-40
and AP-43. Four things are new:

1. **One definition of the lab's image.** `services/runner/show start` and the deploy build the image with the same
   labels, so the second build is a cache hit and keeps the label that health part (c) and the image clean-up read.
2. **The deploy names its lab from the show's settings** and reuses `services/runner/guard` for the strict forms. A
   test deploy needs another checkout, page port and `LAB_NAME`, and a clone marked as a test can never act on the
   public names.
3. **The stand-in answers 200**, with a marker, so that AP-40's page check does not restart a show that is being
   updated on purpose; the deploy's own probe log maps the stand-in to 503, so AP-43's `downtime` counts "updating".
4. **Every limit has its growers listed** (section "The limits"), with the check that feeds each. Two limits of 02 were
   wrong: the stale-marker time (condition 5 would call a live deploy dead while the first film renders) and the
   "nothing new" record, which would write 288 records a day.

Most of the ticket is proven before the merge on this machine, which is also the server, against a **test deploy beside
the show** (another checkout, page port, `LAB_NAME` and unit names; the public show is never touched). What only the
merged code on the live show can prove moves, word for word, to a follow-up ticket before the build (section "What
cannot be proven here").

## What was done

I read `CLAUDE.md`, `.claude/rules/RULES.md`, the first paragraph of `.claude/skills/finish/SKILL.md`, the ticket,
`runs/AP-24/01-pm.md`, `02-plan.md`, `03-compliance-plan.md`, `04-plan-decision.md`; `infra/monitor/` (README, units,
`thresholds.toml`, `monitor.py`: `allows-build`, `brief`, alarms, state folder); `infra/prod-server/` (README, the unit,
`show-checkout`, `public-check`, `downtime`, `results-check`, `test_checks.py`); `services/runner/show` and `guard`;
`services/web/live/serve.py` (routes only); `runs/AP-40/04-build.md`, `12-build.md`, `16-review.md`, `runs/AP-43/retro.md`.
`board/*/*AP-45.md` is not in this clone, so the Bug is a risk only (section "Risks"). I wrote no code, and I started and
changed nothing. Read-only facts measured on this machine today, used below: home filesystem 87 % used with 4.9 GB free
(the monitor's warning level is 85 %, critical 92 % or less than 3 GB free), `Linger=yes` for the project's user, no
project timer installed (the only user timer is another tool's), load average about 2.5.

### What changed since 02, and what stays

| Part | Now |
|---|---|
| Polling, one Python command, `flock`, three groups of change, four health parts, last-good rollback, failed list, record from fixed fields, admin-brief alarm | as in 02 |
| Stand-in page and page restart | each a **user unit of its own** (condition 1 and 2), see "The stand-in and the page" |
| Lab name, port, host | read from the deploy's own settings file, not `show.env` (condition 8) |
| Image build | one definition shared with `show start`; skipped under a hold; a disk headroom check before it |
| Health (a) | in-process fetch under the host name with the page's marker header; `public-check` is run after a pass and its code recorded |
| Probe log | one sample a second in AP-43's format, read by `downtime` |
| Results | a snapshot before the switch, compared by `results-check` after |
| Monitor | installed by `deploy install` together with the deploy's units; cost measured an hour on a test instance before the merge |

## The design in the steps of one deploy

Files: `infra/prod-server/deploy` (Python, executable, no extension like its neighbours), `agent-percent-deploy.service`
and `.timer`, `agent-percent-page.service`, `agent-percent-updating.service`, `services/web/live/updating.py`, changes to
`services/runner/show`, `agent.py`, `serve.py`, `index.html`, `infra/prod-server/README.md`, `infra/monitor/README.md`.

0. **Settings.** `deploy install` copies exactly three variables (`AGENT_PERCENT_HOST`, `LAB_NAME`, `AGENT_PERCENT_PORT`)
   from the show's settings file to `~/deploy.env` (mode 600) with `sed`, never running, printing or exporting the
   file, as `public-check` reads it. The deploy service's `EnvironmentFile` is that file only. The names are checked by
   `guard`'s strict forms (the deploy calls `services/runner/guard start` with those variables).
1. **Fetch and check.** Refuse a checkout that is not marked (`show`, or `test` for a test deploy), is a worktree, has
   local changes (tracked or untracked), or whose mark does not match the names: a `show` clone acts only on the public
   port and lab, a `test` clone only on a port and lab that are neither. `git fetch` (with `--tags` for a tag) with
   `GIT_TERMINAL_PROMPT=0`, an empty credential helper and no `@` in the address. Refuse a target that is not an
   ancestor of `origin/main`. A tag is resolved to a commit by `git rev-parse <tag>^{commit}` and then checked the same way.
2. **What changed**, from `git diff --name-only HEAD target`, read from one table: *nothing* (docs, board, runs, tools,
   hooks; the monitor, whose timer reads its code at each run), *page* (`services/web/`), *show* (`services/runner/`,
   the show's units, the deploy's own units). The lab image is needed only when `services/runner/lab/` changed. A path
   outside the table counts as *show* (restart more, never less).
3. **Hold check.** If an image is needed, run `python3 <checkout>/infra/monitor/monitor.py allows-build` from the
   **running** checkout. Exit 0 builds. **Any other exit, including 2 ("the monitor failed") or a missing file, is a
   hold**, as in `show start`. A hold ends the run before anything is switched: no build, no pull, no marker, one record
   "held: disk critical" (written once per hold, not at every poll), and the plain words of the monitor on the console.
   A rollback never builds (it uses `:previous` or the cache) and so ignores the hold.
4. **Headroom.** Before a build, free space on the home filesystem must exceed the monitor's `critical_free_gb` plus
   one and a half times the size of the present lab image (read by `docker image inspect`, its size is measured at
   build time and written to the record), otherwise the deploy is held for the same reason in words. This is a guard
   against the build itself pushing the disk into critical, which the hold check cannot see.
5. **Build with the show running**, from `git archive <target>:services/runner/lab` into a scratch folder, as
   `show-checkout` does: `docker build --quiet --tag <lab> --label agent-percent.project=1 --label
   agent-percent.lab-tree=<tree hash of services/runner/lab at target>`, no `--pull`, and the old image first tagged
   `<lab>:previous`. `show start` builds with the same two labels computed by `git rev-parse HEAD:services/runner/lab`,
   so its build is a cache hit with the same labels. The build is `nice` and bounded by a timeout of 600 s.
6. **Snapshot of the results** for `results-check`: files up to 8 MB are copied, larger ones hard-linked (an in-place
   rewrite of a large file that shares its inode is not seen; every `.jsonl` is append-only, and a deletion or a rename is
   seen). Removed after the check.
7. **Wait for the idea** (*show* group only). Write `results/updating` (since, from, to). Wait for the last idea of
   `ideas.jsonl` to end, at most `IDEA_LIMIT` (10 min, starting value). A wait ends at once when the agent's pid file
   names no live agent, whatever `ideas.jsonl` says. Past the limit, `show stop` (SIGTERM) goes ahead; with the marker
   `away()` raises `Stop("Cut off by an update.", "update")`, so the idea is kept with its attempts and that reason, the
   page's `result` event says so and the next idea's `state()` reads "Given up: Cut off by an update.".
8. **Switch and restart.** `daemon-reload` first if a unit file changed (condition 7), then, for the *show* group: stop
   the page unit and start the stand-in unit, restart the show unit, start the page unit (the stand-in stops with it);
   for *page*: start the stand-in, restart the page unit; for *nothing*: no restart. The deploy never leaves a process
   in its own cgroup.
9. **Health** (`deploy health <commit>`, also by hand), within a written time: wait for the show unit to be active
   (bounded by `TimeoutStartSec=900`), then **120 s** from that moment, one try every 5 s with every probe bounded
   (below). Parts: (a) the page answers 200 under its host name with the real page's marker header, not the stand-in's;
   (b) the live search reaches a client: `/story` answers JSON and `/picture` delivers a JPEG (magic bytes, size cap);
   (c) the lab container's image carries the label `agent-percent.lab-tree` equal to the tree hash at the deployed
   commit, and the container's image id is the id of the image the tag names now; (d) `/version` reports the deployed
   commit as `head` for every group, and as `started` for *page* and *show* (condition 3). The *nothing* group checks
   (a), (b) and (d: head).
10. **After a pass:** store the commit as the last good one; remove the marker and the snapshot; run `results-check
    <snapshot> <results>`, `public-check` and `downtime <probe log>` and record their verdicts and numbers (they print
    no name and no home path); `docker image prune --force --filter label=agent-percent.project=1` (dangling images
    of the project only; `:previous` stays tagged); write the record; close an old alarm.
11. **Rollback after a fail:** add the commit to the failed list, rerun steps 7 to 9 for the last good commit (no idea
    wait: the agent is stopped; no build), record the result, write an alarm for the admin brief. If the rollback
    fails too, the stand-in is left up saying that the update failed (condition 4), nothing more is tried, the alarm is
    critical. Never one more attempt of the failed commit by itself; a newer merge deploys normally.

### The stand-in and the page (conditions 1 and 2)

`agent-percent-updating.service` (Type=simple, `services/web/live/updating.py`, loopback, `SO_REUSEADDR`) and
`agent-percent-page.service` (Type=simple, `serve.py` in the foreground, `Restart=on-failure`) name each other in
`Conflicts=`, so starting one stops the other inside one transaction and the port is free for milliseconds. The show
unit no longer starts the page on the server (`show start` under the unit takes the page from its unit; a test show
started by hand keeps `setsid nohup` as today, so `show` and its tests keep their meaning). The stand-in answers `/`
with 200, `Retry-After`, the header `X-Agent-Percent: updating` and a plain page that reloads every 10 s; `/story` and
`/level` answer `{"updating": true}`; `/version` answers 503. After a failed rollback its text says that the update
failed and that the show returns with a fix. It answers 200 on purpose: AP-40's page check would otherwise count a
long deliberate restart as a dead page and restart the show.

## Definition of Done: the check for each item

"Seen to fail" is a recorded mutation in `infra/prod-server/seen_to_fail_deploy.py` (the shape of AP-40's
`seen_to_fail.py`: it replaces a text in the build, runs the named test, and fails the build when that test passes).
The test files are `infra/prod-server/test_deploy.py` (stubbed `systemctl`, `docker` and `monitor.py` on `PATH`, throw-away
git repositories as origin and checkout, a loopback server for the page) and `test_deploy_live.py` (real user
service manager and real docker, **test names only**, see "What runs on the real manager"). Both run in CI where they
can; the live one is skipped there and its output is written into the build record.

### The deploy

| Item | Check | Seen to fail by |
|---|---|---|
| One command, commit or tag, newest `main` by default, refuses not on `main`, restarts only what changed | no argument goes to `origin/main`; a tag (annotated and light) works; a commit of a side branch and a tag on a side branch are refused and change nothing; docs-only, web-only, runner-only and an unlisted path call none, page restart, show restart, show restart (the stubs record calls) | no ancestor check; always restarting the show; an unlisted path treated as *nothing* |
| Reading needs no credential | address with `@` refused; `ls-remote` and `fetch` run with the prompt off and an empty credential helper (the stub git records the environment); `git config --get-regexp credential` empty in the clone (the build's test clone, and on the live clone in the follow-up) | an address with a user name accepted |
| Runs by itself within ten minutes of a merge | the limits table, row L1: static unit check; `auto` deploys a new head, ignores the same head and a failed one; **a transient timer with the real unit's calendar value against a local origin deploys a merge within ten minutes** (run detached for 12 min, exit code in a file) | `auto` without the comparison; the failed list ignored; the timer at 15 min |
| Pushing from the server waits for the login | grep: no `push` in `infra/prod-server/` (the test file's own fixture is the only allowed hit and is named); the README and `STATUS.md` name `admin/requests/2026-12-14-foreman-github-login.md` and that a deploy record in `runs/` waits for it | the grep run on a file with `git push` |
| Uses `public-check`, `downtime`, `results-check` and the show-checkout hints without a public name or home path | each is run by the deploy and its output is in the record; a test uses a known host name, home path, address, login in `deploy.env`, the environment, the stubs' errors and the probe log, and `check_private.Scan` finds none of them in the record, the console, the journal text and the brief; the deploy's refusals print `~`, as `show-checkout`'s `home_relative`. The first record against the **live** show moves (below) | the record taking a stub's error text; a refusal printing the real home path; `public-check` called with the name as an argument |
| Builds, removes and inspects only the lab named by the show's settings | a test deploy (checkout marked `test`, another port, `LAB_NAME=agent-percent-lab-test`): every `docker` call of the stub carries that name and none the public one; a `test` clone with the public lab or the public port is refused; a `show` clone with a test name is refused; the strict forms `guard` refuses (`08018`, `/agent-percent-lab`) are refused; **one real run on this machine with a test lab leaves the live lab's container id and start time unchanged** (read before and after) | the lab name hard-coded as in `show-checkout`; the mark/name coupling removed; a check with a test name was seen to fail by this mutation |
| Under a hold, no build and no pull, said in words; after a pass, unused images of the project removed | with `monitor.py allows-build` stubbed to exit 1 (state folder `hold`), again with only `results/disk-hold`, again with exit 2, again with the file missing: the docker stub sees no `build`, `pull`, `load`, or `run` of an unknown image; the console says the disk is nearly full; one record "held". A pass prunes with `--filter label=agent-percent.project=1` and no `-a`. Real docker: a labelled and an unlabelled dangling test image: only the labelled one goes | treating only exit 1 as a hold; checking the hold after the build; a prune without the label filter; `--pull` on the build |

### The resource monitor

| Item | Check | Seen to fail by |
|---|---|---|
| At most 1 % of one core on average, no model call, over an hour on the server | `deploy install --test <name>` installs the monitor's units under test names (state folder and unit names of its own; the same `monitor.py`, the real `thresholds.toml`) and one hour of rounds is run on this machine, detached; the average is `(sum of cost.cpu_s + cost.daemon_s) / 3600 s` over the 60 readings by the README's own command, plus a **full-history round** (state seeded to the cap, fake probes) in `test_deploy.py` under a stated per-round budget. The method, the figure and what was running beside it go into the build record. Caveats and what goes to the follow-up: "What cannot be proven here" | the budget test with a probe that burns 1.5 s a round; the hour's script run on a command that costs more |
| Runs as a timer of the project's user, survives a restart, installed by AP-23's setup script (steps in `infra/` until then) | `deploy install` writes the units from the repository into the user's unit folder with the checkout path filled in, `daemon-reload`, `enable --now`; the test (stub manager) checks the written text, that `@CHECKOUT@` is gone and that it is idempotent; the real manager runs the test-named instance; `Linger=yes` is checked and written in the record; the README steps are the ones `deploy install` runs, named as AP-23's to take over. **The restart of the server is not proven here** | an install that leaves `@CHECKOUT@`; one that skips `enable`; one that runs twice and doubles a line |

### What the viewer and the agent see

| Item | Check | Seen to fail by |
|---|---|---|
| Page says "updating", comes back by itself, no error page, never silent | stub or test show restarted while a poller asks `/` every 50 ms: each answer is the real page or the stand-in, with at most one failed sample in a row at the switch, none for a rollback or a page restart; a browser check as in AP-18 (open page shows the line, reloads when `/version.started` changes, shows the failed-update text after a failed rollback) | `show stop` without the stand-in; `index.html` without the `updating` branch; the stand-in answering 5xx |
| An idea is never lost silently; wait up to a written limit, else end it and keep it | fake agent with an open idea and `IDEA_LIMIT` in seconds: ends within the limit and the restart follows; ends past it and `ideas.jsonl` keeps the idea with attempts and `why: "Cut off by an update."`, the story has the `result` event, `state()` has "Given up: Cut off by an update."; a dead agent with an "open" idea does not wait | no wait; `away()` without the marker branch; the dead-agent short cut removed |

### Health and rollback

| Item | Check | Seen to fail by |
|---|---|---|
| Four parts within a written time | one case per part, each failing within 120 s and naming only its part: stand-in body or header (a), no JPEG, a body over the cap, a non-JPEG (b), label of another tree, a container on an old image id (c), old `head`, old `started` (d); a hung probe is cut by its own timeout and the whole step ends by the monotonic clock | each part made to always pass, one at a time; the deadline counted in ticks |
| Failed health rolls back to the last good commit, checks again, never retries | throw-away `main` whose newest commit breaks `/version`, with a good commit two back and one in between that failed earlier: rollback goes to the last **good**, health passes, the commit is on the failed list, a second `auto` does nothing, `deploy brief` prints the alarm with the ticket key (AP-40's brief line, or the deploy's own `brief` until the hook is changed); a rollback that fails too leaves a critical alarm and no third try | rollback to `HEAD~1`; a retry; the failed list not read by `auto` |

### Recorded and described

| Item | Check | Seen to fail by |
|---|---|---|
| One public record per deploy: when, before and after, what was restarted, seconds "updating", each health part, rollback; no host name, address, login or path | every field is built by one function from fixed fields (UTC times, 40-hex commits, `AP-\d+`, a closed list of groups and results, integers, pass/fail); known test values of each kind are put into the environment, the stubs' errors, the settings file, the merge subject and the probe log and none reaches the record, the served file, the state log, the console or the brief | an error text in the record; a merge subject copied whole |
| `docs/workflow.md` stage 12, `finish`, the foreman's README | stage 12 and the paragraph under the table say who starts the deploy (the timer; later the foreman through the same command), what the health check is, what a rollback does to the ticket (the admin session reopens it); `finish` says the merge hands over to the deploy; grep for "until a deploy stage exists" finds nothing; `STATUS.md`, `infra/README.md`, `infra/prod-server/README.md` (the "test deploy waits for AP-24" sentence), `infra/monitor/README.md`, `services/runner/README.md` agree | the grep before the edit |

## The ten conditions of `04-plan-decision.md`

| # | Condition | How this plan meets it |
|---|---|---|
| 1 | Stand-in in a unit of its own | `agent-percent-updating.service`, started by the deploy, never from `show stop`. Check on the real manager with test names (`test_deploy_live.py`): a test show unit and a test stand-in unit, `systemctl --user restart` of the test show while `/` is polled at 1 s and 50 ms: the stand-in answers from the stop until the page is back. Seen to fail with the plan-02 form (a stand-in started inside `ExecStop` of the show unit) kept as a fixture unit. The live restart of the public show: the follow-up |
| 2 | Nothing long-lived is a child of the deploy service | the deploy only calls `systemctl --user` and git; the page runs in its own unit. Test on the real manager: after a page-only test deploy ended, the test page and `/version` answer, and the no-gap poll runs for the page group too. Seen to fail with the page started by `setsid` from the deploy |
| 3 | Reload only when the page's own commit changes | `/version` returns `head` and `started`; (d) compares `head` for every group and `started` for *page* and *show*; `index.html` reloads on a changed `started` only. Case: a docs-only deploy changes `head`, not `started`, and the browser check sees no reload. Seen to fail with a reload on `head` |
| 4 | Failed rollback is told as a failure | the stand-in's text for that state; a case with a rollback made to fail checks the text and the critical alarm. Seen to fail with the "being updated" text |
| 5 | A half-finished deploy cannot hide | a run that finds `results/updating` while it can take the lock knows the writer is dead (a live deploy holds the lock) and finishes or rolls back, with an alarm. **A change to 04:** the age of the marker is not the test. 04 said "health window plus `IDEA_LIMIT`", which is 12 minutes, while a live restart can take `IDEA_LIMIT` + `FIRST_FILM` (840 s) + the health window = 26 minutes; judged by age, a healthy deploy would be called stale. The lock decides, and a marker older than that sum with the lock free is also treated as stale. One case kills the deploy after the marker, another keeps it alive past 12 minutes (fake clock). Seen to fail with the recovery removed and with the age test of 04 |
| 6 | Only the project's images pruned | `--filter label=agent-percent.project=1`, no `-a`; stub test that the call contains the filter, and the real-docker test with a labelled and an unlabelled test image. Images from before this change carry no label and stay (the monitor's own prune of dangling images covers them). Seen to fail without the filter |
| 7 | Changed unit file reloaded | `daemon-reload` precedes the first `restart` when any file under the unit names changed; the stub records the order. Seen to fail without it |
| 8 | Deploy gets only what it needs | `~/deploy.env` with three variables, extracted by `sed` and never printed; the unit has no `show.env`. Test: a known secret line in a fake `show.env` does not reach the deploy's environment or output. Seen to fail with `EnvironmentFile` pointing at `show.env` |
| 9 | Output and served files stay closed | the console, stderr and journal lines are built from fixed words, a part's letter and a result; no URL, body or raw error; `/deploys` and `/version` serve fixed fields and take no path or parameter; the ticket key is `AP-\d+` from the merge subject only. The privacy case scans captured output. Seen to fail with a raw error text |
| 10 | Build order and assumptions | AP-41, AP-22 and AP-40 are merged on this base (`show-checkout`, `guard`, `allows-build`, `brief`, `FIRST_FILM=840` and `TimeoutStartSec=900` are present; the first build record shows their merge commits as ancestors). Checked on this base: `guard`'s own-checkout test accepts a detached `HEAD` that is on `main`; `monitor.py allows-build` and `brief` exist; the page still starts last in `show start`. Not found on this base and so a task of this build: the monitor's `SessionStart` brief takes lines only through `monitor.py brief`, so the deploy's alarm file is read by a one-line addition to that command or by the hook calling `deploy brief` second, whichever the review of AP-40's hook allows; the build says which |

## The limits: what can grow or run against each, and how the check feeds it

Inputs the code did not write itself are marked **(outside)**. A check that feeds only values the code made proves
nothing about these.

| Limit the ticket promises | What can grow or run against it | How the check feeds it |
|---|---|---|
| **L1** deploy starts within ten minutes of a merge | poll period 5 min plus timer accuracy (set `AccuracySec=10s`); `ls-remote` that hangs or answers late **(outside)**; a deploy already running that holds the lock (up to 26 min for a *show* group) so the next merge waits; a monitor hold; the server off (`Persistent=true`); two merges inside one poll (the newest is taken, the middle one reaches `main` and the show with it); the answer of `ls-remote` that is not 40 hex or names another ref **(outside)**; the server's clock against the merge commit's time **(outside)**, used only to compute the proof | cases: `ls-remote` stub that sleeps past its 30 s timeout (the run ends "busy" or "unreachable", no deploy, next poll); garbage and a multi-line answer refused; a run that finds the lock held ends at once with one line; a merge during a deploy is taken at the first poll after it ends; the bound is written in words: **the start is within ten minutes when no other deploy is running**, and a deploy in progress delays the next by its own length, which the README says; a 12 min wall-clock timer test |
| **L2** restart only what changed | a path the table does not list; a rename (`git diff --name-only` shows both sides); a submodule or symlink; a unit file that changed together with code; a very long diff **(outside: the merged change)** | one case each, with the stubs recording the calls; the table's default is the larger restart; the diff output is read with `-z` and a size cap, so a change of 100 000 files neither stalls nor splits on a newline in a name |
| **L3** the idea limit (`IDEA_LIMIT`, 10 min) | an idea that never ends; an "open" idea whose agent is dead; `ideas.jsonl` that is huge or has a broken last line **(outside: the agent's own writing, from model output)**; a clock that steps; the stop itself (`show stop` kills by pid file, may leave a film unfinished, a finishing film render that outlives the limit) | fake agents: one that ignores SIGTERM for 5 s, one whose pid file is stale; only the last 64 KB of the file is read and an unreadable last line counts as "no open idea" with a word in the record; the wait uses the monotonic clock; a case with the clock stepped back |
| **L4** the health time (120 s after the unit is active, a step bounded by 900 s) | a probe that hangs; a response that never ends or is huge **(outside: the page, `/picture`, `/story`)**; the container daemon that hangs on `docker inspect`; the unit that never becomes active; the first film's time; the stand-in that answers for the real page | every probe has its own timeout (3 s for HTTP, 10 s for docker) and a read cap (2 MB for `/story`, 4 MB for `/picture`; an answer over the cap fails the part); the deadline is on the monotonic clock; stubs: a slow-loris server, an endless body, a `docker` that sleeps, a unit stuck in `activating`; the failure names the part only |
| **L5** monitor at most 1 % of one core, an hour | the 15-minute probes (`du` of every checkout `~/work/agent-percent*`, so each new worktree adds to it **(outside: other agents' checkouts)**); scratch roots with many entries **(outside)**; images and build cache count; the history up to its 20 MB cap, parsed each minute; a clean-up round (`docker image prune`, scratch removal); a deploy's build on the same machine inflating the commands it waits for; a hold that makes rounds do more | the hour is run beside normal work and the load at start and end is written down; a full-history round test with a budget; a test with 200 fake checkouts and 5 000 scratch entries under a time budget; the first hour of the follow-up is run with a deploy inside it and reports both averages |
| **L6** the record and every output hold no host, address, login or path | the merge subject and branch name **(outside: GitHub text)**; a stub's or git's error text **(outside)**; the settings file; `docker inspect` output; the home path in a refusal; the page's response body; the deploy's own journal; a ticket key that is not `AP-\d+` | known values of each kind are placed in each input one at a time and `check_private.Scan` reads every output and every served file; the key is cut by one regular expression and anything else becomes `none` |
| **L7** no build, no pull under a hold | a hold written after the check and before the build; an implicit pull (`docker build` of a `FROM` that is not local, `docker run` of a missing image) **(outside: the Dockerfile's base)**; the monitor's answer 2 or a missing file; a rollback that needs an image | stubs for each of those; the build is `--pull=false`; `show start` already refuses to run an absent image under a hold, and the deploy reads its answer; a hold that appears during the build is named in the record and is the monitor's to alarm (the build is bounded by 600 s and the headroom check) |
| **L8** only the named lab | `LAB_NAME` or the port with a strange spelling, empty, a prefix of the public name or an id prefix **(outside: the settings file)**; a `test` clone with a public name; a leftover test container; another tenant's container with a similar name | the strict forms of `guard` called, not copied; the docker stub fails the test on any call whose name argument differs from the setting; real test run on the live machine; the live lab's id and start time before and after |
| **L9** rollback to the last good commit, once, no retry | the failed list and the good-commit file growing (cap 200 each, the newest kept; a failed commit that is still `main`'s head is never dropped); a good-commit file that is missing or names a commit gone from the clone; two merges that fail in a row; a rollback target that has no monitor or unit | cases for each; with no last good commit the deploy does not switch at all (it checks the target's health first on the running show: the first deploy of a server cannot roll back and says so) |
| **L10** the public record | one record per deploy; the poll that finds nothing new writes **no** record (it overwrites one small file with the time of the last poll); a hold writes one record per hold, not per poll; a rolled-back deploy writes one; `deploys.jsonl` capped at 1 MB with two old copies; `results/deploys.json` the last 50, about 20 KB | a test of 1 000 polls with no change and 300 held polls: record count, file sizes and the journal's lines stay inside the caps; a test with 10 000 seeded records |
| **L11** images of the project removed after a pass | the project's images that are tagged (`:previous`, test names) or in use; images from before the label; disk at 87 % today | real docker test with labelled, unlabelled, tagged and used test images; the unlabelled count is written into the build record so the maintainer sees the one-time leftover |

## What runs on the real manager (marked as outside the ticket's own space)

Marked **[S]** are steps that touch a checkout, service or folder other than the ticket's own; whoever owns it can refuse
before the decision. All use test names (`agent-percent-test-<n>` units, lab `agent-percent-lab-test`, a page port other than 8018, a
checkout in the scratch folder marked `test`, a state folder of its own). None touches `agent-percent-show`,
`agent-percent-lab`, port 8018, `~/show/agent-percent`, `~/show.env`, or the live monitor state.

- **[S]** `systemctl --user` start, restart, stop and `daemon-reload` for the test units only (the user manager is shared with
  the live show; `daemon-reload` re-reads the live unit files and changes nothing in them).
- **[S]** `docker build` (`FROM` the local lab image, `--pull=false`, test tags), `docker image prune` with the label filter on
  test images, `docker rm` of the test container. Read-only `docker inspect` of the live lab's id and start time.
- **[S]** one hour of the monitor's rounds under a test unit; its readings go to a state folder in the scratch folder.
- Shell discipline: every command stands alone with literals; the one-hour run, the 12-minute timer run and the real-manager
  suite run detached (`nohup`, a pid file, the exit code written to a file); processes are found by pid file, never by
  `pgrep -f` or `pkill -f`; the build removes its test units and images at the end, checks that none is left and writes the
  count into its record.

## What cannot be proven here, and where it goes

These need the merged code running as the live show, or an event this machine cannot cause. The `finish` skill moves them
word for word to the Definition of Done of a follow-up ticket whose own work runs the check, before the build; the plan is
not cleared while AP-24 holds them. Proposed ticket: "The first live deploy: the monitor installed on the show's checkout
and the deploy seen working on the live show". The pm creates it and ranks it right after AP-24; `blocked_by` AP-24's merge.

1. *"the first deploy record shows their output against the live show"* (AP-43's `public-check`, `downtime`, `results-check`
   and the hints of `show-checkout`, run against the live show). Taken out of AP-24's item; the rest of that item stays
   here with the checks above. Why: the live show's results, name and downtime exist only on the live show, and the first
   live deploy is the cutover from `show-checkout` to the timer.
2. *"The monitor runs as a timer of the project's user and survives a restart of the server; it is installed by the setup
   script of AP-23 (until that script exists, the steps are written in `infra/` for it to take over)"* in its words about
   the restart: a restart of the shared server is not mine to cause. The follow-up checks, after the next restart of the
   server or one the maintainer chooses, that `list-timers` shows both timers with a last run after the boot time. Until
   then the written proof is `Linger=yes`, the enabled link in `timers.target.wants`, `Persistent=true`, and the test
   instance above.
3. *"The monitor itself costs at most 1 % of one core on average and no model call, measured over an hour on the server and
   written into the run record with the method"*, in its live half: AP-24's build measures an hour of the **same program**
   under a test unit on this server. What that cannot show is the cost with the live state: a history at its cap, every
   development checkout and scratch folder present then, and a deploy inside the hour. The follow-up measures the installed
   monitor for an hour after the first live deploy and again once the history has reached 48 hours.
4. *"within ten minutes after each merge to `main`"* against the real GitHub: AP-24 proves the timer, the comparison and a
   local origin; the follow-up writes the merge commit's time and the deploy's start for the first real merges and the next
   five.
5. *"While the show restarts … comes back by itself"* and condition 1 on the public show: the follow-up runs the 1 s poll
   during the first live show restart and its `downtime` figure goes into the record. The public show is not restarted in
   AP-24's build.
6. The two proofs the compliance record asked to be kept on the live machine: `git config --get-regexp credential` on the
   show's clone is empty, and no process of the deploy is left in the deploy service's cgroup after a live page-only deploy.

Not proven anywhere, recorded: a rollback does not undo a change a new version made to `results/` that the old one cannot
read; the snapshot does not see an in-place rewrite of a large shared-inode file; the stand-in answering 200 means the
monitor sees a page that is only the stand-in (the deploy's alarm covers a failed rollback); the real wall between the
deploy and the show is AP-23's separate user.

## Risks

- **AP-45** (open Bug on the edges of the AP-43 checks) is not in this clone. The deploy therefore uses `public-check`,
  `downtime` and `results-check` as recorded evidence and never as the only gate: the health parts and the rollback decide
  by the deploy's own probes. A verdict of one of the three that disagrees with the deploy is written into the record as
  a note, not turned into a rollback. When AP-45 changes a tool's output, `test_deploy.py` reads each tool's first
  line and its exit code only; the build re-reads AP-45 if it is merged by then.
- **Disk.** The home filesystem is at 87 % with 4.9 GB free and the monitor's critical free level is 3 GB. A lab build may
  not fit; the deploy then holds and says so. A first live deploy may therefore wait for the monitor's clean-up.
- **Three branches change `show` and `serve.py`** (this one, and any AP-22 follow-up). The build rebases on the newest
  `main` before its first commit and says which lines it added on top of theirs.
- The monitor's page check (`failures = 2` after a grace of 3 minutes) and the monitor's single restart of the show may
  meet a deploy: the stand-in's 200 avoids the first; the second is checked by one case (a marker present means no
  restart by the monitor is expected) and, if the monitor's code has to learn the marker, that is a change to AP-40's
  files made with a reason in the build record.

## Starting values (changed only with a reason in the build record)

Poll every 5 min (`OnCalendar=*:0/5`, `AccuracySec=10s`, `Persistent=true`); `IDEA_LIMIT` 10 min; health 120 s after the
unit is active; probe timeouts 3 s and 10 s; read caps 2 MB and 4 MB; build timeout 600 s; headroom 1.5 times the image's
size above the critical free level; 50 records on the page; failed and good lists 200; record log 1 MB with two old
copies. None of these is a measured fact except the disk figures above; they are chosen values, and the tests feed each
with a value just inside and just past it.

## To the maintainer (RULES section 4)

Nothing new. Reading needs no credential; the units run as the existing user; no money, account or loosened gate. Pushing
and a deploy record in `runs/` stay behind `admin/requests/2026-12-14-foreman-github-login.md`. A restart of the shared
server for item 2 above is asked of the maintainer only if none comes by itself, through the follow-up.

## Workflow observations

- A plan that lists a limit should list what feeds it. 02's two wrong figures (the stale marker and the per-poll record)
  were the ones no check was fed; the table above is the correction and is a candidate for the plan template.
- The monitor and the deploy are installed from the show's checkout, which holds neither until the first deploy of this
  ticket. The first install therefore follows the merge; this is why the install is proven on test names beforehand.
