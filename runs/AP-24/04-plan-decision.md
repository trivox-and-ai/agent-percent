---
ticket: AP-24
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 26d85a3f2a89ffb1ef78a6f030c0117854887268
model: claude-opus-5-5
tokens_out: total 72139
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The plan may be built, under ten conditions. The design fits a small shared server: a timer polls the public repository,
one Python command deploys, four health checks run, and a rollback goes to the last good commit. One real gap must be
closed first. The stand-in page and a page restarted by the deploy would run inside systemd units that kill them, so
"updating" would not show at the moment it is needed (conditions 1 and 2).

## What was done

I read the ticket (`board/backlog/006-AP-24.md`), `runs/AP-24/01-pm.md`, `02-plan.md` and `03-compliance-plan.md`,
`docs/workflow.md` and `.claude/rules/RULES.md`. I checked these claims in the plan against the code at `26d85a3`:

- `services/runner/agent/agent.py`: `away()` raises `Stop("The maintainer left.", "away")` on SIGTERM. An open idea is
  kept as `abandoned` with `why` from the `Stop`, and its `result` event is told in `finally`. `state()` prints
  "Given up: <why>". So the plan's change (another text in `away()` when the marker is present) does carry the reason to
  the page and to the next idea, as the plan says.
- `tools/check_private.py` has the `Scan` class the privacy test names.
- `services/runner/show` starts the page with `setsid nohup python3 .../serve.py &`. `setsid` starts a new session but
  leaves the process in the same cgroup. This is the basis of conditions 1 and 2.
- `infra/prod-server/` is empty in this clone. The show's unit, `show-checkout` and `guard` are on the AP-41 branch,
  `allows-build` and the brief hook on AP-40, `FIRST_FILM` and the page-started-last order on AP-22. None of these
  branches is in this clone, so whatever the plan assumes about them is turned into a condition below.

### Proposal and options considered

The proposal: poll every 5 min with `git ls-remote`; `deploy [commit|tag]` and `deploy auto`; group the changed paths
into nothing, page or show; build the lab image while the old show runs; wait for an open idea up to 10 min; switch
with `git checkout --detach`; check four health parts in 120 s; roll back to the last good commit and never retry the
failed one; write a public record from fixed fields served at `/deploys`; add an alarm to the admin brief.

The other options I weighed:

- **A push from GitHub Actions to the server** (webhook or SSH). This needs an inbound path or a credential on the
  server. It conflicts with "reading needs no credential" and adds a public endpoint. The plan rejected it and I agree.
- **Restart the whole show on every merge** (no groups). This is simpler, but under AP-22 a show restart costs up to
  `TimeoutStartSec=900` (the first film), so viewers would get a stand-in page after every docs-only merge. The three
  groups are worth their small table.
- **Cut the idea at once.** Rejected by the pm with a reason, and the ticket asks for the wait.
- **The deploy record in the repository.** That is a push, which waits for the foreman's login. Serving it from
  `results/` is the right choice for now.

The choice: the proposal, with the conditions below.

### Judgement by question

- **A check that can fail for each DoD item.** Yes for all ten. Each row of the plan's table names a broken build that
  the test must catch. Two checks need more. The test of the "updating" gap uses stubs and a loopback server, so it
  cannot see systemd killing processes (conditions 1 and 2). The ten-minute item depends on a live measurement after
  the first real merge, which is acceptable because the static unit check fails on its own.
- **Simplest design for a small shared server.** Yes. It uses the standard library, one timer and no new daemon apart
  from the stand-in. Two places are not yet sized for a shared server: `docker image prune` without a filter
  (condition 6) and a unit file changing without `daemon-reload` (condition 7).
- **Rollback.** It is sound: the failed list, the last good commit (not `HEAD~1`), check again, no retry. A rollback
  that fails too is handled. The page must then not keep saying "being updated" (condition 4). The plan states openly
  that the rollback does not undo data changes in `results/`. I accept that as a recorded limit.
- **The viewer.** New visitors get the stand-in and open pages show a line. Two gaps: open pages must not reload on
  every docs-only merge (condition 3), and the page group needs the same no-gap check as the show group (condition 2).
  A runner deploy can keep the stand-in up for the whole first film (up to 15 min). That is honest, and the record
  measures it. I accept it at this stage.
- **Cost.** No model tokens at runtime. One unauthenticated `ls-remote` every 5 min. An image is built only when
  `services/runner/lab/` changes, and only when the AP-40 monitor allows it.
- **Privacy on a broadcast desktop.** The record is built from fixed fields only, and the check uses known test values.
  Compliance's conditions cover the environment file and the console output. They are repeated in conditions 8 and 9
  so that the build has one list.
- **Compliance's four conditions.** All four are taken over as written (1 into condition 8; 2 into 9; 3 into 5; 4 into
  9). None conflicts with the design.
- **Build order.** The plan needs AP-41, AP-22 and AP-40 merged first, and changes the same files (`show`,
  `serve.py`). The board already ranks them 1, 2 and 3, ahead of AP-24 at 6. This becomes condition 10.

## Evidence

```
$ git log -1 --format=%H
26d85a3f2a89ffb1ef78a6f030c0117854887268
$ git diff 75ca5ae 26d85a3 -- runs/AP-24/02-plan.md      # compliance checked 75ca5ae; only tokens_out changed since
-tokens_out:
+tokens_out: total 93977
$ grep -n "def away" -A1 services/runner/agent/agent.py
84:def away(*_):
85:    raise Stop("The maintainer left.", "away")
$ grep -n "Given up" services/runner/agent/agent.py
318:  ... f"- {idea.get('idea', ...)} Given up: {idea.get('why', '')}"
$ grep -n "serve.py" services/runner/show
96:    setsid nohup python3 "$here/../web/live/serve.py" >/dev/null 2>"$results/page.log" &
$ grep -n "class Scan" tools/check_private.py
109:class Scan:
$ ls infra/prod-server/
(empty: AP-41's files are not on main yet)
```

## Decisions and open points

**Decision: approved with conditions.** The build must meet each of these. The review and the test check each one by
number.

1. **The stand-in runs in a unit of its own.** It is started as its own systemd user unit (for example
   `agent-percent-updating.service`), not as a child of `show stop`. A process started from `ExecStop` belongs to the
   show unit's cgroup, and systemd kills it before `ExecStart`. `show start` and `show page` stop that unit. Check, on
   the server, in the test record: during a real `systemctl --user restart agent-percent-show`, polling `/` at 1 s
   gets the stand-in from stop until the real page is back. Seen to fail with the plan's first form (the stand-in
   started from inside `show stop`).
2. **Nothing long-lived is a child of the deploy service.** `agent-percent-deploy.service` is `Type=oneshot`. Anything
   it leaves running, such as the page started by `show page` or the stand-in, would be in its cgroup and killed when
   it exits. The page group restarts the page through a unit (the show's own or a new one) or another path that
   outlives the deploy service. Check, on the server: after a page-only deploy has ended, `/` and `/version` still
   answer, and the no-gap poll of the plan runs for the page group as well as the show group.
3. **The page reloads only when the page server's own commit changes.** `/version` returns two named fields: the
   checkout's `HEAD` and the commit the page server started from. Health part (d) compares `HEAD` with the target for
   every group, and also the start commit for the page and show groups. Open pages reload only when the start commit
   changes, so a docs-only merge does not reload every viewer's page. A test case shows this.
4. **A failed rollback is told as a failure.** When the rollback fails too, the stand-in says plainly that the update
   failed and that the show will return when a fix arrives. It does not keep saying "is being updated". The alarm is
   critical, as planned. A test case checks the text in that state.
5. **A half-finished deploy cannot hide** (compliance 3). If the deploy dies after writing `results/updating`, the next
   run (by timer or by hand, under the same `flock`) finds a marker it did not write, raises an alarm, and either
   finishes the deploy or rolls back. It never leaves the agent held or the stand-in up without an alarm. The marker
   carries a start time, and a run that finds it older than the health window plus `IDEA_LIMIT` treats it as stale.
   One test case covers this, and is seen to fail with the recovery removed.
6. **Only the project's images are pruned.** The image cleanup filters on the project's label (`agent-percent.*`)
   and never touches other images on the daemon. Test: a stub `docker` records the call, and the call must contain the
   label filter.
7. **A changed unit file is reloaded.** When a deploy changes a unit file (the show's or the deploy's), it runs
   `systemctl --user daemon-reload` before any restart. Test: the stub records `daemon-reload` before `restart`. Seen to
   fail with the reload removed.
8. **The deploy gets only what it needs** (compliance 1). The deploy service gets only the host variable, through
   `Environment=` or a small file of its own, and not `show.env`.
9. **Output and served files stay closed** (compliance 2 and 4). Stdout, stderr and the journal name the health part and
   the result, never a URL, a response body or a raw subprocess error. The privacy test scans the captured output with
   the same known values it uses for the record. `/deploys` and `/version` serve only their fixed files or fields: no
   listing, no path parameter. The ticket key is taken only by `AP-\d+` from the merge subject.
10. **Build order, and what is assumed of other branches.** The build starts only when AP-41, AP-22 and AP-40 are merged
    on `main`; the build record shows their merge commits as ancestors of its base. It confirms the following on that
    `main`, and goes back to plan if any of them does not hold:
    - AP-41's `guard` accepts a detached `HEAD` that is an ancestor of `origin/main`;
    - AP-40 provides `monitor.py allows-build` and a `SessionStart` brief that can take one more line;
    - AP-22's `TimeoutStartSec` and page start order match what step 7 assumes.

**What would make me revisit this.** If AP-41 or AP-22 changes the show's unit (for example its `KillMode` or a
separate page unit), conditions 1 and 2 may already be met, and the build says so with evidence. If AP-35 decides
that release candidates are deployed, only `deploy auto` changes, as planned. If the stand-in phase of a show deploy
regularly runs past a few minutes in the records, the pm should weigh a ticket to shorten the first film's wait.

**Accepted as limits, recorded:** the rollback does not undo data changes in `results/`. A deploy record in `runs/`
waits for the foreman's login (`admin/requests/2026-12-14-foreman-github-login.md`). Nothing new goes to the
maintainer.

## Workflow observations

- The plan's tests use stubs for `systemctl`. That hides how systemd treats processes (cgroups, `oneshot`), and that is
  exactly where the plan was wrong. A plan that starts or stops services should name at least one check on the real
  service manager. This is a candidate for the retro.
- The compliance record checked `75ca5ae`, and this decision is on `26d85a3`. The only difference is the plan's
  `tokens_out`, so the clearance still holds.
