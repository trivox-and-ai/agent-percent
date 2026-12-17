---
ticket: AP-46
stage: plan
role: planner
result: done
commit: 497f074ecbead167c341a2c86c731e0393a0df95
model: opus
tokens_out: total 153090
started: 2026-12-17
ended: 2026-12-17
---

## Summary

AP-46 turns on the rolling release (`docs/decisions/2026-12-17-rolling-release.md`). It is the one ticket that touches
the live show. It has four live steps. (1) `show-checkout` brings the show's checkout from 12aa399 to AP-24's merge
`f51c323`. (2) `deploy install`. (3) The deploy timer's own first run then takes the newest `main` by itself: this is the
first restart by the deploy, and it puts everything merged since 12aa399 on the page. (4) `show-log` is read off air.
A 1 s poll runs through all four. After that, AP-46 stays open to observe: six merges, the first page-only deploy, the
monitor's second hour at 48 h, and a restart of the server, which only the maintainer can do.

The heavy part is one session of about an hour and needs the heavy slot. No image is built from scratch, because
`services/runner/lab/` has not changed since 12aa399. The observation after it is light work.

**Expected downtime for viewers:** about 5 s of no answer in step 1, as the last `show-checkout` restart measured
(`runs/AP-40/19-deploy.md`: 5 s). There is no stand-in yet at that point. Step 2 has none. In step 3 the "updating" page
shows for a few seconds and the page never stops answering (estimate: 2 to 3 s in AP-24's stand-in runs, not yet
measured on the live show).

**Six findings for the decider before the build.** Two are blocking: a Definition-of-Done item that is known to fail as
worded. Two are risks that the pre-flight checks.

1. **F4 cannot pass as worded (blocking).** F4 asks for the order of AP-24's README, and that order starts with
   `show-checkout`. `show-checkout` stops and starts the show, and no stand-in exists until `deploy install` (step 2)
   has installed one. So the poll *will* miss about 5 samples in step 1. That contradicts "the live page answers at
   every sample ... from before the first step to after the last". The decider rules on it before the build (options
   below).
2. **F7's first half fails today (blocking).** `git config --get-regexp credential` on the show's checkout prints 4
   lines, all `global` scope. That is the development user's `gh` helper, which the show's checkout inherits because both
   run as one Unix user. The checkout's own (`--local`) config has none. The deploy's own git calls never read it:
   `git_env()` sets `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1`, and network calls add
   `-c credential.helper=`. The literal check can only pass under AP-23's separate operational user (options below).
3. **F6: merges that arrive together, and holds.** Two merges inside one five-minute poll are deployed together. Only
   the newer one gets a deploy start. F6 also does not name a *hold*. Today any merge that changes `services/runner/lab/`
   **is held by the disk**: the deploy needs more free space than the monitor's critical 3 GB plus 1.5 × the lab image
   (912 MB) = 4.37 GB, and the disk has 4.22 GB free (measured). Proposed readings are below. The disk itself goes to the
   `pm`.
4. **The deploy's `docker` calls have never been run against the real rootless daemon from the unit's environment
   (risk).** AP-24's live suite used a stub `docker` (`test_deploy_live.py` line 243). The deploy unit carries no
   `DOCKER_HOST`. A `docker` call from the shell without `DOCKER_HOST` did reach the rootless daemon (measured). The
   user manager's environment is still untested, so step 0 tests it in a transient unit. If it fails, the first *show*
   deploy would fail part (c) twice and leave the stand-in saying the update failed. That would be a Bug, and the
   install would not run.
5. **Part (c) needs a labelled image (risk, handled by the order).** The live lab image has no labels today (measured:
   `null`). After step 1, the `show start` of `f51c323` builds it with `agent-percent.lab-tree` (from the cache), and
   step 1 checks the label before step 2. The first deploy builds nothing, because the lab is unchanged, so part (c)
   relies on that label.
6. **F2 needs a restart of the server**, and this user has no sudo. The server is also shared with another project. The
   restart is the maintainer's, and the request text is below. Until then, F2 is proven only in its configuration:
   enabled, `Persistent=true`, `Linger=yes`.

## What was read and measured (read only, 2026-12-17, nothing changed)

Read: `CLAUDE.md`, `RULES.md`, `docs/workflow.md` (stage 12), `docs/decisions/2026-12-16-one-heavy-build-light-beside.md`
and `2026-12-17-rolling-release.md`, the first paragraph of `.claude/skills/finish/SKILL.md`, the ticket (F1 to F9, all
comments), `runs/AP-46/01-pm.md`, `infra/prod-server/README.md`, `infra/prod-server/deploy` (lines 60 to 103, 182 to 240,
472 to 660, 784 to 1226), the three units, `show-log`, `downtime`, `services/runner/show` lines 185 to 210,
`infra/monitor/thresholds.toml`, `runs/AP-24/retro.md`, `runs/AP-24/21-decision.md` and condition 1 of
`runs/AP-24/07-plan-decision.md`.

| Fact | Value now | How it was read |
|---|---|---|
| Show's checkout | 12aa399, unit `active` | `git -C ~/show/agent-percent rev-parse --short HEAD`; `systemctl --user is-active agent-percent-show` |
| Live page | 200, no `X-Agent-Percent` header, `/version` answers 404 | `curl -s -o /dev/null -w '%{http_code} %header{x-agent-percent}'` |
| AP-24's merge | `f51c323d09965fbf08886dd39473f96b2916eded`, on `main` | `git log --merges origin/main` |
| `main` | `5a8b0cbc3a5f90e9772c3e5629be2f309a992d56` | `git rev-parse origin/main` after `git fetch` |
| `services/runner/lab/` changed since 12aa399 | no (0 files to `f51c323` and to `main`) | `git diff --stat 12aa399 <c> -- services/runner/lab` |
| `f51c323..main` touches | `services/runner/test_show.py`, `services/web/**` | so the first deploy's group is **show**, with no build |
| Disk of the home folder | 89 %, 4217 MB free of 38106 MB | `df -B1M --output=size,avail ~` |
| Lab image | 912 MB, labels `null` | `docker image ls`, `docker image inspect --format '{{json .Config.Labels}}'` |
| Show's results | 152 MB, 0 unreadable entries, 1 file over 8 MB (linked, not copied, by the snapshot) | `du -sm`, `find ! -readable \| wc -l`, `find -size +8M \| wc -l` |
| Timers `agent-percent-*` | 0 listed | `systemctl --user list-timers --all \| grep -c agent-percent` |
| Linger | yes | `loginctl show-user "$(id -u)" --property=Linger` |
| Credential config on the show's checkout | 4 entries, all `global` | `config --show-scope --get-regexp credential`, scope column counted only |
| User manager's environment | no `DOCKER_HOST` (names only listed) | `systemctl --user show-environment \| cut -d= -f1` |
| `docker` without `DOCKER_HOST` from the shell | reaches the rootless daemon | `env -u DOCKER_HOST docker info --format '{{.SecurityOptions}}'` |
| systemd | 259; it logs "Consumed … CPU time" when each user unit run ends (137 in 3 days) | `journalctl --user -o cat \| grep -c` |
| Cores | 2 | `nproc` |
| Last `show-checkout` restart on this show | 5 s down in 1 outage | `runs/AP-40/19-deploy.md` |

## Who does what

- **The builder** is a fresh agent in AP-46's build session, holding the heavy slot. It runs as the project user, from
  its own worktree. It runs steps 0 to 5 on the live server, writes the build record, and commits the evidence files
  named below after scanning them.
- **The deploy timer** runs step 3 itself. The builder does not start the deploy for it, because the point is to see
  the deploy run unattended.
- **The maintainer:** one restart of the server for F2 (request below). Nothing in AP-46 needs money, an account or a new
  credential. The deploy reads a public repository without a login, and the monitor's push is optional (no topic needs
  to exist for any item). If the decider takes the "loosening" branch of finding 1 or 2, the maintainer also answers
  that request.
- **The tester and the reviewer** read the committed evidence in their own clones. On the live server they run only the
  read-only commands marked *(read)* below. They change nothing there: no `systemctl` verb other than `show`,
  `list-timers`, `is-active` and `is-enabled`, no `docker` other than `inspect`, and no write.

### What may be touched on the live show, and nothing else

Each touching command below is marked **[live: …]**. Only these:

| What | By | How |
|---|---|---|
| The show's checkout `~/show/agent-percent` | step 1 (`show-checkout`), step 3 and later (the deploy) | the scripts only; never an Edit or a shell write (the hook denies an Edit) |
| The unit `agent-percent-show` and the lab `agent-percent-lab` (container and image) | step 1, step 3 | through `show-checkout` and the deploy only; no `docker rm`, `docker prune` or `systemctl` by hand except in a rollback named below |
| `~/.config/systemd/user/agent-percent-*`, `~/deploy.env` (mode 600), a reload of the user manager, the two timers | step 2 (`deploy install`) | that command only |
| The deploy's and the monitor's state folders under `~/.local/state/` | the deploy and the monitor | read for evidence; written only by them |
| A transient user unit for the pre-flight | step 0.6 | `systemd-run --user --wait --pipe --quiet`, which ends by itself |
| The evidence folder `~/.local/state/agent-percent-AP-46/` (mode 700) | the builder | the poll log, saved outputs and exit files |

Not touched: `~/show.env` (never `cat`, never printed: only `deploy install` and `public-name` read it), the show's
`results/` (read for counts only), the development checkout `~/work/agent-percent`, the other project's files,
services and containers, the VPN funnel, and the server's power. No image is pruned or removed by hand.

## The steps

Each command stands alone, with literal values. A step that can outlast the two-minute command limit runs detached and
writes its exit code to a file. Processes are found by pid file only. Every output that could show a name is written to
a file in the evidence folder, never to the screen, and scanned by counts (the **scan** below) before anyone reads it.

**The scan** (counts only; `0 0 0` passes). For a file F in the evidence folder:

    ~/show/agent-percent/infra/prod-server/public-name | grep -c -i -F -f - F
    uname -n | grep -c -i -F -f - F
    echo ~ | grep -c -F -f - F

Seen to fail: the same three lines against a scratch copy of F with one line holding each of the three values added (a
count of 1 each). The builder writes that copy into the evidence folder and removes it afterwards.

### Step 0. Before anything changes (read, except 0.6, 0.9 and 0.10)

| # | Command | Must see before going on |
|---|---|---|
| 0.1 | (coordinator) the heavy slot is free: AP-21 merged or not building, no other heavy job | stated in the build record |
| 0.2 | `git -C ~/work/agent-percent-AP-46 fetch --quiet origin` then `git -C ~/work/agent-percent-AP-46 merge-base --is-ancestor f51c323d09965fbf08886dd39473f96b2916eded origin/main; echo $?` | `0` |
| 0.3 | `git -C ~/show/agent-percent rev-parse HEAD`; `systemctl --user is-active agent-percent-show`; `~/show/agent-percent/services/runner/show check` | `12aa399…`, `active`, allowed |
| 0.4 | `systemctl --user list-timers --all agent-percent-deploy.timer agent-percent-monitor.timer` | `0 timers listed`: the failing half of F4's and F2's timer check |
| 0.5 | `df -B1M --output=avail ~ \| tail -1`; `find ~/show/agent-percent/services/runner/results ! -readable \| wc -l` | at least 3500 MB free; `0` unreadable (AP-53, the snapshot that skips unreadable files, is not merged: without it one unreadable file would fail every deploy before a restart) |
| 0.6 **[live: user manager, a transient unit]** | `systemd-run --user --wait --pipe --quiet docker info --format '{{.SecurityOptions}}'` | contains `name=rootless`. Otherwise **stop**: file a Bug (the deploy unit cannot reach the daemon) and install nothing |
| 0.7 | `tr '\0' ' ' < /proc/$(cat ~/show/agent-percent/services/runner/results/agent.pid)/cmdline \| sed "s#$HOME#~#g"; echo` | no `--ideas` above 0, so no thinking session is cut by step 1. If there is one, wait for it to end |
| 0.8 | `git -C ~/show/agent-percent config --local --get-regexp credential; echo $?`; `git -C ~/show/agent-percent config --show-scope --get-regexp credential \| awk '{print $1}' \| sort \| uniq -c` | `1` and nothing printed; the scope count (`4 global` today) goes into the record for finding 2 |
| 0.9 | `mkdir -p -m 700 ~/.local/state/agent-percent-AP-46` | the folder exists, mode 700 |
| 0.10 | the poll (below), started detached | the first lines read `HH:MM:SS 200` |

**The poll** (one sample a second, UTC to match the deploy's record, the page's kind as a third word; it runs from 0.10
until 2 minutes after step 3's deploy has ended):

    nohup sh -c 'echo $$ > ~/.local/state/agent-percent-AP-46/poll.pid; while :; do sleep 1 & echo "$(date -u +%T) $(curl -s -o /dev/null -m 0.9 -w "%{http_code} %header{x-agent-percent}" http://127.0.0.1:8018/)"; wait; done' > ~/.local/state/agent-percent-AP-46/poll.log 2>&1 &

It is stopped with `kill $(cat ~/.local/state/agent-percent-AP-46/poll.pid)`. For `downtime`:
`awk '{print $1, $2}' ~/.local/state/agent-percent-AP-46/poll.log > ~/.local/state/agent-percent-AP-46/poll-codes.log`.
The log holds only times, codes and the words `page` or `updating`, so after the scan it is committed as
`runs/AP-46/poll.log`.

### Step 1. The show's checkout to AP-24's merge **[live: show's checkout, `agent-percent-show`, lab container and image]**

    df -B1M --output=avail ~ | tail -1
    nohup sh -c '~/show/agent-percent/infra/prod-server/show-checkout f51c323d09965fbf08886dd39473f96b2916eded > ~/.local/state/agent-percent-AP-46/step1.out 2>&1; echo $? > ~/.local/state/agent-percent-AP-46/step1.exit' > /dev/null 2>&1 &

Seen before going on:

- `cat ~/.local/state/agent-percent-AP-46/step1.exit` prints `0`. The scan of `step1.out` gives `0 0 0`: this is F3's
  "hints of `show-checkout`", and then the file is read.
- `git -C ~/show/agent-percent rev-parse HEAD` is `f51c323d…`, and `~/show/agent-percent/services/runner/show check` says
  allowed.
- `curl -s -o /dev/null -w '%{http_code} %header{x-agent-percent}\n' http://127.0.0.1:8018/` prints `200 page`, and
  `curl -s http://127.0.0.1:8018/version` names `f51c323…` as `head`.
- `docker image inspect --format '{{index .Config.Labels "agent-percent.lab-tree"}}' agent-percent-lab` equals
  `git -C ~/show/agent-percent rev-parse f51c323d09965fbf08886dd39473f96b2916eded:services/runner/lab`. This is what
  part (c) of the first deploy needs (finding 5). If it does not match, **stop** before step 2 and file a Bug.
- The free space is measured again and the difference goes into the record (disk budget below).
- The poll's samples during the step: the outage is expected (finding 1), and its seconds come from `downtime`.

**Rollback:** `nohup sh -c '~/show/agent-percent/infra/prod-server/show-checkout 12aa3999be49d013c9d7b91845f77df0e09f74c6 > ~/.local/state/agent-percent-AP-46/rollback1.out 2>&1; echo $? > ~/.local/state/agent-percent-AP-46/rollback1.exit' > /dev/null 2>&1 &`.
It puts back 12aa399's unit (the replaced one is kept as `.before-<date-time>`) and restarts. `show-log` says why a
start failed. **Viewers:** about 5 s of no answer (measured last time). If the start fails, the page is down until the
rollback has started the old show again (estimate: under a minute, because the image is cached).

### Step 2. `deploy install` **[live: `~/deploy.env`, units in `~/.config/systemd/user`, reload, two timers enabled]**

    ~/show/agent-percent/infra/prod-server/deploy install > ~/.local/state/agent-percent-AP-46/step2.out 2>&1; echo $?

Seen before going on:

- Exit `0`. The scan of `step2.out` gives `0 0 0`. The output names the settings (`3 of 3 values, mode 600`), the units
  installed, and `timers enabled; Linger=yes`.
- *(read)* `systemctl --user list-timers agent-percent-deploy.timer agent-percent-monitor.timer` shows `2 timers listed`
  (F4, F2). `systemctl --user is-enabled agent-percent-deploy.timer agent-percent-monitor.timer` prints `enabled` twice.
  `loginctl show-user "$(id -u)" --property=Linger` prints `Linger=yes`. `stat -c %a ~/deploy.env` prints `600`.
- The page is untouched: the poll stays at `200 page`, and `systemctl --user is-active agent-percent-page.service`
  prints `inactive` (the page moves into its unit at step 3).
- The second run is not repeated here. Its idempotence was proven by AP-24, and repeating it on the live checkout would
  only race with the timer's first run ("busy").

**Rollback:** `systemctl --user disable --now agent-percent-deploy.timer agent-percent-monitor.timer`, then
`rm ~/.config/systemd/user/agent-percent-deploy.service ~/.config/systemd/user/agent-percent-deploy.timer ~/.config/systemd/user/agent-percent-monitor.service ~/.config/systemd/user/agent-percent-monitor.timer ~/.config/systemd/user/agent-percent-page.service ~/.config/systemd/user/agent-percent-page.socket ~/.config/systemd/user/agent-percent-updating.service`,
`rm ~/deploy.env` and `systemctl --user daemon-reload`. The show's own unit stays as step 1 installed it. **Viewers:**
nothing changes in this step or in its rollback.

### Step 3. The first deploy, started by the timer **[live: everything the deploy may act on]**

The timer looks every five minutes. It finds `main` newer than `f51c323`, deploys it as group **show** with no build,
and runs the first-deploy health check of the running commit first, which makes `f51c323` the good commit. The builder
only watches:

- While it runs, every ~10 s: *(read)* `systemctl --user show agent-percent-deploy.service --property=ActiveState,TasksCurrent`.
  This should show `active` (or `activating`) with `TasksCurrent` above 0, which is the failing half of F7's cgroup
  check.
- When it has ended: *(read)* `tail -n 1 ~/.local/state/agent-percent-deploy/deploys.jsonl`, written to the evidence
  folder and scanned. It must show `result: deployed`, `group: show`, `before: f51c323…`, `target` = `main`'s head,
  every health part `pass`, `public_check: 200`, a `downtime` figure and `results_check: ok`. That record is F3.
  `curl -s http://127.0.0.1:8018/deploys` serves the same record.
- *(read)* `curl -s http://127.0.0.1:8018/version` shows `head` and `started` = `main`'s head.
  `systemctl --user is-active agent-percent-page.socket agent-percent-page.service agent-percent-updating.service`
  prints `active active inactive`. `TasksCurrent` is now `[not set]` or `0`, and `ActiveState` is `inactive`.
- The deploy's own probe log is copied before the next deploy overwrites it:
  `cp ~/.local/state/agent-percent-deploy/probe.log ~/.local/state/agent-percent-AP-46/first-deploy-probe.log`.
- Two minutes later the poll is stopped. Then `downtime` is run on `poll-codes.log` and on `first-deploy-probe.log`.
- The page is opened once by the builder (curl of `/` and `/story`). AP-27's screens, AP-28's list and AP-21's header
  are now on the live page, and the record says so.

**Rollback:** the deploy does it by itself. A failed part puts `main` on the failed list, switches back to `f51c323`,
and checks again. If the record says `rolled-back`, the build stops: the record says which part failed, a Bug is filed,
and the page runs `f51c323`. If it says `rollback-failed` or `failed-no-target`, the stand-in reads "the update failed":
`systemctl --user stop agent-percent-deploy.timer`, then
`nohup sh -c '~/show/agent-percent/infra/prod-server/deploy f51c323d09965fbf08886dd39473f96b2916eded > ~/.local/state/agent-percent-AP-46/rollback3.out 2>&1; echo $? > ~/.local/state/agent-percent-AP-46/rollback3.exit' > /dev/null 2>&1 &`
by hand, and `~/show/agent-percent/infra/prod-server/show-log` (to a file, scanned) says why.
**Viewers:** the real page until the restart, then the "updating" page, then the new page. It never stops answering
(estimate). On a failed rollback they see the "update failed" stand-in until the manual deploy ends.

### Step 4. `show-log`, read off air (F9)

After step 3, so that the checkout holds AP-45's filter:

    ~/show/agent-percent/infra/prod-server/show-log 200 > ~/.local/state/agent-percent-AP-46/show-log.txt 2>&1; echo $?

- Exit `0`. The scan gives `0 0 0`.
- Private values, by counts: `grep -c -E '[A-Za-z0-9_+/=-]{32,}' F` (token-like),
  `grep -c -E '([0-9]{1,3}\.){3}[0-9]{1,3}' F` (addresses), `grep -c -i -E 'token|secret|password|key=|authorization' F`,
  `grep -c '@' F`.
- Only when all of these are 0 (or a hit is explained, such as a commit hash counted as token-like) does the agent read
  the file with the Read tool. No stream exists yet (`STATUS.md`: no streaming account), so this is off air. The record
  says, for each kind, whether it was found.
- Any hit is a Bug, filed before any `show-log` output is shown on the stream or the page. Nothing in AP-46 shows it on
  either.

### Step 5. The checks of AP-43 by hand, against the live show (F3)

- `~/show/agent-percent/infra/prod-server/public-check`: prints `200` and no name.
- `~/show/agent-percent/infra/prod-server/downtime ~/.local/state/agent-percent-AP-46/poll-codes.log`: prints seconds
  and outages.
- `results-check` is the deploy's own (in step 3's record). The record states that AP-53 was not merged and that 0
  entries were unreadable at step 0.5.
- Then the heavy slot is released.

### Step 6. F1: the monitor's hour (light)

For the first whole hour after the install (for example 14:00 to 15:00 UTC, written as literals in the command):

    journalctl --user -u agent-percent-monitor.service -o cat --since "2026-12-17 14:00:00" --until "2026-12-17 15:00:00" --utc | grep "Consumed" > ~/.local/state/agent-percent-AP-46/f1-monitor.txt

**Method.** Sum the CPU time of each run. An awk turns `1min 2.5s`, `2.5s` and `312ms` into seconds. Divide the sum by
3600 s and multiply by 100: that is the % of one core. The pass is at most 1 % (36 s of CPU in the hour). There should
be about 60 runs. "No model call": `infra/monitor/monitor.py` contains no model client (0 matches for a model API), and
its only outbound request is the optional push. The lines hold only the unit's name and durations, so after the scan the
file is committed as `runs/AP-46/f1-monitor.txt`. This figure is not measured yet; AP-24 measured only a test round
against a budget (L5).

### Step 7. Observation, light (F2, F6, F7, F8)

- **F6 and the first regular deploy.** For the first merge to `main` after step 2, and the next five, there is a table
  in the record. Each row has the merge commit and its time (`git log --first-parent --format='%H %cI' origin/main`),
  the deploy record that took it (`/deploys` or `deploys.jsonl`: `started`, `target`, `result`, `group`), and the
  minutes between them. The first such merge (expected: AP-21's, or a board or process PR) is the first regular
  deploy. Its row also shows that `/version` names it and the health parts passed.
- **F7, second half.** After the first deploy whose record says `group: page`:
  *(read)* `systemctl --user show agent-percent-deploy.service --property=ActiveState,TasksCurrent` shows `inactive` and
  no tasks, and `cat /sys/fs/cgroup$(systemctl --user show agent-percent-deploy.service --property=ControlGroup --value)/cgroup.procs 2>/dev/null | wc -l`
  prints `0`.
- **F8.** At 48 h after step 2 or later, choose an hour that holds a deploy's `started` (from `/deploys`). Run the same
  extraction and method as step 6 for that hour, and write both averages (F1's and this one) into the record. It is
  measured after the fact from the journal, so no merge has to be timed to it.
- **F2.** After the maintainer's restart: *(read)* `uptime -s` is later than step 2; `systemctl --user list-timers
  agent-percent-monitor.timer agent-percent-deploy.timer` lists both with a last run after the boot; `journalctl --user
  -u agent-percent-monitor.service -o cat --since "<boot time>" | grep -c Consumed` is above 0.

AP-46 stays in `in-progress` until every item has its evidence. Then `finish` runs.

## Disk budget

| Item | Size | Source |
|---|---|---|
| Free now | 4217 MB (89 %) | measured |
| Monitor critical (holds builds, pulls and new films, starts its clean-up) | below 3000 MB free, or 92 % used | `thresholds.toml` |
| Step 1: `show-checkout`'s build, then `show start`'s labelled build of the unchanged lab | about 0 MB: both come from the cache, and the labels add only a new image config. Estimate, measured by `df` before and after | |
| Step 3: snapshot for `results-check` | up to 152 MB while the deploy runs (files up to 8 MB copied, the one larger file linked), removed after | measured size of `results/` |
| Poll, probe and evidence logs | under 1 MB a day | 1 line a second |
| Monitor and deploy state | 1 MB cap with two old copies for the deploy record, plus the monitor's history | README L10 |
| **Peak during AP-46** | about 4.0 GB free, which is about 1 GB above critical | |
| A later deploy that **does** build the lab | needs free > 3000 + 1.5 × 912 = **4368 MB**. Today 4217 MB, so it is **held** | `held()` in `deploy`, measured inputs |

Stop rule: if free space is under 3500 MB at step 0.5, AP-46 does not start, and the `pm` gets the disk as an obvious
bug. The monitor will open a disk **warning** (above 85 %) on its first run. That is expected, and the record says so.
Before the first lab-changing merge (AP-25 or AP-52 may be one), about 150 MB more must be free. The `pm` should file
that clean-up now, so that it does not show up as a hold inside F6. Any clean-up that would delete published films is
a request to the maintainer (`RULES.md` §4).

## Definition of Done: proof, who can run it, seen to fail

"Live, read" means a read-only command on the live server, which the tester may run without touching anything (as
`runs/AP-24/21-decision.md` option 4 allows for `list-timers`). "Committed" means an evidence file in `runs/AP-46/`
that the tester recomputes in its own clone. Nothing here rests on the builder's word alone. The deploy's record is
written by the deploy, not by the builder, and the tester reads it itself at `/deploys`.

| Item | Proof | Tester, afterwards, without the builder | Seen to fail |
|---|---|---|---|
| F1 | step 6: sum of "Consumed" over the hour, ≤ 36 s CPU (≤ 1 %); 0 model clients in `monitor.py` | committed `f1-monitor.txt`, recomputed; live, read: the same `journalctl` window, compared line by line | the tester adds one line `Consumed 40s CPU time` to a copy, and the sum goes over 1 % |
| F2 | `is-enabled` ×2, `list-timers` 2 listed, `Linger=yes`, `Persistent=true` in the timer; after the restart, runs after `uptime -s`; the steps are written in `infra/prod-server/README.md` | live, read: the same commands; the README section | step 0.4: `0 timers listed` before the install (measured today) |
| F3 | step 3's deploy record: `public_check`, `downtime`, `results_check`; step 1's `show-checkout` output scanned `0 0 0`; step 5 hand runs; AP-53 noted | live, read: `/deploys`; committed: the first record line, the probe log, recomputed with `downtime` | the scan against a copy with planted values (1 each); `downtime` on a copy of the probe log with one `000` line (1 s more) |
| F4 | committed `poll.log` from 0.10 to the end of step 2: samples counted by code; `downtime` figure; `list-timers` | committed log, recomputed: `awk '$2!="200"' runs/AP-46/poll.log \| wc -l` over the window; live, read: `list-timers` | step 1's outage itself (finding 1); step 0.4 |
| F5 | committed `poll.log` over the deploy's `started`..`ended` (UTC): every sample `200 page` or `200 updating`, and `page` after; the probe log's `downtime` | recomputed: `awk '$1>="<start>" && $1<="<end>" && !($2=="200" && ($3=="page" \|\| $3=="updating"))' runs/AP-46/poll.log \| wc -l` gives `0` | the same awk over step 1's window gives more than 0 (the 12aa399 page has no kind, and the outage gives `000`) |
| F6 | the six-row table: merge time, deploy `started`, minutes ≤ 10, or the named running deploy | live, read: `git log --first-parent`, `/deploys`; recompute each row | a row with a merge 11 minutes before its deploy, in a scratch copy of the table, fails the tester's script |
| F7 | `config --local` prints nothing (exit 1); after the first page-only deploy, `cgroup.procs` count 0 and `TasksCurrent` not set | live, read: the same commands | in its own clone the tester sets `credential.helper` locally and sees a line; step 3's sample of `TasksCurrent` > 0 while it ran |
| F8 | step 7: the second hour, with a deploy inside it, by the same method; both averages | as F1 | as F1 |
| F9 | step 4: scan and private-value counts, then the agent's reading; Bug if anything is found | live, read: `show-log 200` into the tester's own private file, with the same counts | the scan against a copy with planted values |

## Decisions asked of the decider before the build

1. **F4 versus the README's order (finding 1).** Options:
   - (a) **Move the clause.** "Answers at every sample from before the first step to after the last" goes word for word
     to the ticket that removes the outage of the first step, which is AP-23's setup script on a new server, where the
     stand-in can be installed before the show starts. AP-46 keeps the poll, the `downtime` figure and `list-timers`.
   - (b) **Reword** F4 so that its first step's outage is the recorded figure. That changes what F4 accepts, so if the
     decider counts it as a loosening, it goes to the maintainer. Request text: *"AP-46 F4: the README's first step
     (`show-checkout`) restarts the show before any stand-in exists, so the page is down about 5 s. May F4 accept that
     outage as its recorded figure? Cost: none. Blocked meanwhile: the first live deploy, so nothing merged since
     12aa399 reaches the page. Cheapest alternative: move the clause to AP-23."*

   I propose (a). It is a move like AP-24's decision, and it does not hold up the rolling release.
2. **F7's credential clause (finding 2).** Move the literal clause word for word to AP-23 (the separate operational user
   has no global helper). Keep in AP-46 the checkout's own config (`--local`, nothing), plus the fact from the code that
   the deploy's git reads no global or system config, which `test_deploy.py` covers. Or else: a request to the
   maintainer, worded like the one above.
3. **F6's reading (finding 3).** A merge that a later deploy in the same poll took (its commit is an ancestor of that
   deploy's `target`) counts as started by that deploy. A hold is not "a running deploy", so a lab merge held by the
   disk fails its row. The plan asks the `pm` to free the disk before then. The alternative is to count a hold named in
   the record like a delay, which is a reading the decider may take or refuse.
4. **The heavy slot.** Steps 0 to 5 are heavy (they deploy). Steps 6 and 7 are light observation and do not hold the
   slot.

## Request for the maintainer (filed by the builder at step 5, `blocked_by` not set: AP-46 waits only for this item)

> **Restart the server once, at a time you choose (AP-46 F2).** The monitor's and the deploy's timers are installed as
> timers of the project's user with `Linger=yes`. F2 needs to see them survive a restart of the server, and this user
> cannot restart it (no sudo), and the server is shared with another project. Cost: none in money. During the restart
> the live page and every session are down for the length of the boot. Blocked meanwhile: only F2's last check, and
> AP-46's close. Cheapest alternative: wait for the next restart that happens anyway (the server has run since
> 2026-09-28).

## What the first regular deploy looks like (after AP-46)

The next merge to `main` (AP-21's, if it merges after step 2, or any process or board PR) is taken within ten minutes
by `agent-percent-deploy.timer`, with nobody involved. A fresh agent sees it with read-only commands only:
`git log --first-parent --format='%H %cI' -1 origin/main` (merge time); `curl -s http://127.0.0.1:8018/deploys` (the
record: `started` less than 10 minutes after the merge, `target` = that merge, `result: deployed`, the parts, and the
group: `nothing` for documents, `page` for `services/web/`, `show` otherwise); and `curl -s
http://127.0.0.1:8018/version` (`head` = the merge). A `rolled-back` result reopens the merged ticket (stage 12). The
admin session shows the alarm at its start (`deploy brief`). That row is F6's first.
