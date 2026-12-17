---
ticket: AP-24
stage: plan
role: developer
result: done
commit:
model: claude-opus-5-5
tokens_out: total 93977
started: 2026-12-15
ended: 2026-12-15
---

## Summary

A user timer on the server polls the public repository every five minutes with `git ls-remote`, which needs no
credential. When `main` has moved, it runs one Python command, `infra/prod-server/deploy`. That command waits for a
running idea, builds only when the monitor allows it, switches the show's own checkout (AP-41), restarts only what
changed and checks four things. If a check fails, it rolls back to the last commit that passed. A stand-in server keeps
the page saying "updating" during the restart. Each deploy leaves one record, built only from fixed fields, that the
page serves. Nothing new goes to the maintainer.

## What was done

I read the ticket, `runs/AP-24/01-pm.md`, `docs/workflow.md` (stage 12), the `finish` skill and the foreman's README.
I read `services/runner/show`, `services/runner/agent/agent.py` (ideas, `away`, SIGTERM) and
`services/web/live/serve.py`. On other branches, read with `git show`, I read AP-41 (`01-plan.md`,
`03-plan-decision.md`, `infra/prod-server/show-checkout`, the unit), AP-40 (`01-plan.md`, `04-build.md`: `monitor.py
allows-build`, the state folder, the brief) and AP-22 (`12-build.md` and its `show`: `FIRST_FILM=840`, the page
started last). I wrote no code.

### How the server learns of a merge, and who runs the deploy

- **Polling, no credential.** `agent-percent-deploy.timer` (a systemd user timer, every 5 min, `Persistent=true`)
  starts `agent-percent-deploy.service` (`Type=oneshot`, `Nice=10`, `EnvironmentFile=%h/show.env`, like the show).
  That service runs `deploy auto`, which calls `git ls-remote <public https URL> refs/heads/main`. This is one request
  over the git protocol, not the GitHub API, and it needs no login. If the hash equals the deployed commit, or is on
  the list of failed commits, the command ends without changing anything. Otherwise it deploys that hash. Worst case
  from merge to start: 5 min plus a timer jitter of seconds, inside the ten minutes. A push from GitHub Actions was
  rejected: it would need an inbound path or a credential on the server. When AP-35 decides, only `auto` changes (it
  would read the newest release tag instead of `main`).
- **As which user.** The same Unix user the show runs as, through its user units. ADR-002's separate operational user
  is AP-23's; the units move with it. A lock file (`flock`) in the state folder keeps a manual run and the timer from
  overlapping.
- **Written in Python, not sh.** The command switches the checkout it lives in. Python reads the whole file at start;
  sh reads a script while it runs, so a switched file could change a deploy that is already running.
- **One command.** `deploy [commit|tag]` (default: the newest `main`) and `deploy auto` share one path.
  `show-checkout` from AP-41 keeps only the first clone (AP-23 calls it). On later runs it hands over to `deploy`, so
  there is one path that changes the show's checkout. The units are installed from the repository, as AP-41 installs
  its unit.

### The steps of one deploy

1. **Fetch and check.** Refuse a checkout that is not the show's, or that has local changes (AP-41's `guard`/`show
   check`). Run `git fetch origin main` (with `--tags` for a tag). Refuse a target that is not an ancestor of
   `origin/main`.
2. **What changed.** Run `git diff --name-only HEAD target` and sort the result into one of three groups, read from
   one table at the top of the file:
   - *nothing to restart*: docs, board, runs, tools, hooks, and the monitor, whose timer reads its code at every run;
   - *page only*: `services/web/`;
   - *the show*: `services/runner/` and the show's unit.
   The deploy units themselves are installed when they change. The lab's image is rebuilt only when
   `services/runner/lab/` changed.
3. **Hold check.** When a lab image is needed, run `monitor.py allows-build` (AP-40) from the target's tree. If the
   build is held, the deploy is postponed: no build, no pull, nothing switched, and a record "held: disk critical".
   The next timer run tries again. A deploy that needs no image goes ahead.
4. **Build while the old show runs.** The lab image is built from the target with the label
   `agent-percent.lab-tree=<git tree hash of services/runner/lab>`. The image in use is tagged
   `agent-percent-lab:previous` first, so its layers stay cached and a rollback builds from cache.
5. **Wait for the idea.** Write the marker `results/updating` (since, from, to: times and hashes only). The agent
   starts no new idea while the marker is there. This step applies only to the *show* group, because nothing else
   touches the agent. If the last idea in `ideas.jsonl` is `open`, the deploy waits for it to end, up to
   `IDEA_LIMIT = 10 min` (a starting value, written in the README). Past that limit the restart goes ahead: `show
   stop` sends SIGTERM to the agent as it does today. With the marker present, `away()` raises `Stop("Cut off by an
   update.", "update")` instead of "The maintainer left.". The idea is kept with its attempts so far and that reason,
   the story event `result` carries it to the page, and `state()` shows it to the next idea as "Given up: Cut off by an
   update.". The person's terminal gets the line "the show was updated: run show think again".
6. **Switch and restart.** `show stop`, when the marker is there, starts the stand-in page right after it ends the
   page server (see below). Then `git checkout --detach <target>`. Then:
   - *show* group: `systemctl --user restart agent-percent-show`;
   - *page* group: a new `show page`, which restarts the page server alone;
   - *nothing*: no restart.
   `show start` and `show page` stop the stand-in just before they start `serve.py`.
7. **Health check** (`deploy health <commit>`, also usable by hand). It waits for the unit to become active (bounded
   by its `TimeoutStartSec=900`, which covers AP-22's first film), then gives the four parts **120 s**, tried every
   5 s:
   - (a) `GET https://<first AGENT_PERCENT_HOST>/` answers 200 with the real page's marker, not the stand-in's;
   - (b) the live search reaches a client: through the same host name, `/story` answers JSON and `/picture` delivers
     at least one JPEG frame;
   - (c) `docker inspect agent-percent-lab` shows the label `lab-tree` equal to the tree hash of
     `services/runner/lab` at the deployed commit;
   - (d) a new `/version` in `serve.py` (it reads the checkout's `HEAD` at each request, plus the commit the page
     server started from) reports the deployed commit.
   The *nothing* group checks (a), (b) and (d).
8. **After a pass.** Store the commit as the last good one in the state folder, remove `results/updating`, keep
   `:previous` and remove the project's other unused images (`docker image prune` without `-a`, on the user's
   rootless daemon). Write the record.
9. **Rollback after a failure.** Add the commit to the failed list, which `auto` never deploys again by itself. Then
   run steps 5 to 7 for the last good commit: no idea wait, because the agent is already stopped, and the image comes
   from cache or `:previous`, so no new build is needed. Check again. If the rollback passes, the show runs the last
   good commit. If it fails too, the stand-in is left serving "updating", nothing more is tried, and the alarm is
   critical. A newer merge to `main` is deployed normally: a fix arrives that way.

### What the viewer sees

- **New visitors** during a restart get the stand-in: `services/web/live/updating.py`, standard library, on the same
  loopback port with `SO_REUSEADDR`. `/` serves a plain page: "Agent% is being updated to a new version. It comes back
  by itself." It reloads every 10 s. `/story` and `/level` answer `{"updating": true}`, and `/version` answers 503, so
  the stand-in can never pass a health check. Because `show stop` itself starts the stand-in, the port is free for
  milliseconds only, not for the length of a deploy.
- **Pages already open:** `index.html` shows the same line when an answer says `updating` or a fetch fails. It keeps
  polling, and reloads itself once `/version` names a commit different from the one it loaded with. It never shows a
  bare error and never freezes in silence.
- **A cut idea** shows on the page from its `result` event: "Idea 12 was cut off by an update."
- **A rollback** shows as one line from the public deploy file: "An update failed its checks and was undone."

### Who is told of a failed deploy

- **The admin session at its start.** The deploy writes its alarm into its state folder, and `deploy brief` prints the
  open alarm in plain words: "deploy of <short hash> (AP-n) failed its health check (part c) and was rolled back to
  <short hash>". It is printed by AP-40's `SessionStart` hook: one line is added to `monitor.py brief`, or a second
  command if AP-40's file is not there. That is "a file of its own until AP-40 exists". The alarm closes when a later
  deploy passes.
- **The ticket.** The key comes from the merge commit's subject (`Merge pull request #n from .../agent/AP-n-...`).
  The server cannot push, so reopening the ticket is for the admin session (later the foreman), as the brief says.
  Stage 12 in `docs/workflow.md` says the same.
- **The page and the record**, as above.

### The public record of a deploy

`$XDG_STATE_HOME/agent-percent-deploy/deploys.jsonl` is the full log, capped. After each run the deploy writes the last
50 records to `results/deploys.json`, which `serve.py` serves at `/deploys`; the page shows the latest one. One
function builds each record from fixed fields only:

- times in UTC;
- the commit before and after, and the rollback commit (40 hex characters each);
- the ticket key (`AP-\d+`);
- the group restarted, from a closed list;
- the seconds the page said "updating";
- the seconds waited for the idea, and whether it was cut;
- a pass or fail for each health part (a to d);
- the result, from a closed list: deployed, rolled back, rollback failed, held, refused, nothing new.

No error text, host name, address, login or path can enter the record. The repository is not the record's home for
now: writing there from the server is a push, and that waits for the foreman's login (below). When that login exists,
a run record per deploy in `runs/` is a small follow-up, noted in `STATUS.md`.

## Definition of Done: the check for each item, and how it is seen to fail

Tests: `infra/prod-server/test_deploy.py` (unittest, in CI). They use throw-away git repositories as "origin", stub
`systemctl` and `docker` on `PATH`, and a local HTTP server standing in for the host name (the base address can be
overridden for tests only). Being "seen to fail" means running the test against a deliberately broken build, with the
failure written in the build record (as AP-40 did with `seen_to_fail.py`).

| DoD item | Check | Seen to fail by |
|---|---|---|
| One command, commit or tag, default newest `main`, refuses not-on-`main`, restarts only what changed, nothing by hand | Cases: no argument goes to `origin/main`; a tag works; a commit of a side branch is refused, nothing changes; docs-only, web-only and runner changes call none, `show page`, and `systemctl restart` respectively (the stubs record the calls). `show-checkout` hands later runs to `deploy` | A build without the ancestor check; one that always restarts the show |
| No credential to read | `deploy` refuses a repository address containing `@` (as `show-checkout` does); `git ls-remote` and `fetch` run with `GIT_TERMINAL_PROMPT=0` and an empty credential helper; on the server, `git -C ~/show/agent-percent config --get-regexp credential` is empty | A test address with a user name, which must be refused |
| Runs by itself within ten minutes of a merge | The units are checked statically (`OnCalendar=*:0/5`, `Persistent=true`). `auto` deploys a new head and does nothing on an unchanged one or a failed one. On the server, after the first real merge, the record's start time minus the merge commit's time is under 10 min (in the test record) | `auto` with the comparison removed, or deploying a failed commit again |
| Pushing from the server waits for the foreman's login | The deploy pushes nothing (a grep finds no `push` in `infra/prod-server/`). `STATUS.md` and the README name `admin/requests/2026-12-14-foreman-github-login.md` as the blocker for a deploy record in the repository and for any push by the foreman | The grep against a test file that holds a `git push` |
| Page says "updating" and comes back; no error page, never silent | Case: with a stand-in "page", a restart's every request (polled every 50 ms) gets either the real page or the stand-in, never a refused connection or a 5xx at `/`. A browser check as in AP-18: an open page shows the line and reloads to the new `/version` | `show stop` without the stand-in, so the gap shows; `index.html` without the `updating` branch |
| A running idea: wait up to the limit, else cut and keep; the page and the next idea see it | Two cases with a fake agent that holds an open idea (`IDEA_LIMIT` set to seconds): within the limit, the idea ends `done` and the restart comes after; past it, `ideas.jsonl` keeps the idea with its attempts and `why: "Cut off by an update."`, the story holds the `result` event, and `state()` contains "Cut off by an update." | A deploy without the wait (the first case is cut); `away()` without the marker branch ("The maintainer left.") |
| Health check of four parts within a written time | One case per part, against the stand-in host: wrong page body (a), no frame (b), wrong `lab-tree` label (c), old `/version` (d). Each must fail within 120 s and name its part | Each part's check made to always pass, one at a time |
| Automatic rollback to the last good commit, check again, no retry; the alarm in the admin brief | Case: a throw-away `main` whose newest commit breaks `/version`. The deploy rolls back to the previous good commit, health passes, the commit is on the failed list, a second `auto` does nothing, and `deploy brief` prints the alarm with the ticket key. Rollback failing too leaves a critical alarm and no further try | A build that retries the failed commit; one that rolls back to `HEAD~1` and not to the last good commit (the test has a good commit two back) |
| One public record per deploy, nothing private | Case: a record has every field. The environment, the stubs' error texts and the stand-in host carry a known host name, address, login and home path; `results/deploys.json`, the state log and the brief hold none of them (`check_private.Scan` with those values) | Putting the error text of a failed check into the record |
| `docs/workflow.md`, `finish` and the foreman README describe stage 12 | Stage 12 and the paragraph under the table say who starts the deploy (the timer, later the foreman through the same command), what the health check is and what a rollback does to the ticket (it reopens it through the admin session). `finish` says the merge hands over to the deploy. A grep for "Until a deploy stage exists" finds nothing | The grep before the edit finds it |

## Decisions and open points

- **Order of the build.** It needs AP-41 (the checkout, `guard`, `show-checkout`, the unit), AP-40 (`allows-build`,
  the brief hook) and AP-22 (`show` and `serve.py`, which this changes too: `show page`, the stand-in, `/version`,
  `/deploys`) merged first. The overlapping lines in `show` and `serve.py` are added on top of theirs.
- **Starting values**, set by the build and changed only with a reason in its record: poll every 5 min, `IDEA_LIMIT`
  10 min, health window 120 s after the unit is active, 50 records on the page.
- **Rollback reaches the code, not the results.** A deploy whose new code rewrites `results/` in a way the old code
  cannot read is not undone by the rollback. The review of such a change has to say so. Recorded, not built.
- **Agent code changed while nobody is thinking:** the *show* group still restarts the show. That is correct: the page
  and the lab come from the same checkout.
- **To the maintainer (RULES §4): nothing new.** Reading needs no credential. The timer runs as the existing user and
  needs no administrator rights or money. Pushing stays behind the existing request
  `admin/requests/2026-12-14-foreman-github-login.md`.
- **The first real deploy** after merge is the cutover from `show-checkout` to the timer. The test record shows it
  with the real host name kept out of the record.

## Workflow observations

- Three tickets in flight (AP-41, AP-40, AP-22) change `show` and `serve.py`, and this one changes them too. A plan
  that touches a file other open branches touch has to read those branches, or the build will meet the conflict
  instead.
