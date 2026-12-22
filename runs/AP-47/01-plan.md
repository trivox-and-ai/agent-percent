---
ticket: AP-47
stage: plan
role: developer
result: done
commit: 705f02e620a385e0e67ff1c60796b4063da3bb6c
model: opus
tokens_out: total 141497
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The exporter of AP-25 is installed by the rolling deploy: its two unit files move from `NOT_YET_INSTALLED` into
`UNIT_FILES` and its timer into `TIMERS` in `infra/prod-server/deploy`, and AP-68's path switches the timer on at the
next poll after the merge, with no restart. The five items are then measured on the server, read-only where a checker
must repeat them; one heavy turn (a second show instance) and one heavy turn (the live deploy suite) are needed. Two
questions go to the decider: the install must be live before the checks, which needs a merge before the close
(section "Order"), and item 1 cannot be raised on demand while the disk's main warning is open (section "Item 1").

## What was done

Read `.claude/rules/RULES.md`, `CLAUDE.md`, `docs/workflow.md` (stage 6, the marking paragraph, the deploy paragraph),
`.claude/skills/finish/SKILL.md` (its first paragraph is checked against this plan below), the ticket and its four
comments, `runs/AP-25/04-plan.md`, `06-plan-decision.md`, `07-build.md` and `evidence/within_minute.py`,
`tools/devstate.py`, `infra/prod-server/deploy` (`UNIT_FILES`, `TIMERS`, `BY_HAND`, `NOT_YET_INSTALLED`, `render`,
`install_units`, `settle_units`, `changed`), `infra/prod-server/agent-percent-devstate.service` and `.timer`,
`infra/prod-server/README.md` (units, install), `infra/prod-server/test_deploy.py` (AP-61 and AP-68 cases),
`infra/prod-server/test_deploy_live.py` (`ROLES`, `clean`), `services/web/live/index.html` (`devRender`),
`services/web/live/serve.py` (`dev_state`), `docs/monitoring.md`, `infra/monitor/monitor.py` (`public_line`, the
public write) and `seen_to_fail.py`, and AP-74's ticket on `origin/agent/AP-52-stuck-agent` with
`runs/AP-52/11-build.md` "After the build". AP-63's plan decision was read for the pattern of a measuring tester.

Looked at the server, read-only, at 18:27 UTC: the monitor's timer runs every minute and `alarms-public.json` exists
in its state folder; the deploy's, the monitor's and the board status's timers are listed, no development-state timer;
`dev-state.json` is absent from the show's results folder, which is why the Lab says "The state of development is not
known right now." (`devRender`, no answer). One process named `claude` of the project's user runs, without `-p`, with
its working folder in the development folder: the shape the exporter's session check expects.

## Why the page says "not known" today

The exporter was built and merged by AP-25 but kept out of the deploy's lists (`NOT_YET_INSTALLED` names AP-47), so
no timer runs `devstate.py export` and `/dev-state` answers with no file. The page is correct; the install is
missing. Stage marks (`devstate.py begin/end`) are already written by the coordinator into the user's markers folder,
which the installed exporter will read.

## What changes

| # | File | Change |
|---|---|---|
| C1 | `infra/prod-server/deploy` | `devstate.service` and `devstate.timer` into `UNIT_FILES`; `devstate.timer` into `TIMERS`, not into `BY_HAND`; both out of `NOT_YET_INSTALLED`, which stays as an empty dict with its comment |
| C2 | `infra/prod-server/deploy`, `render` | for test settings only, the devstate unit gets `Environment=AGENT_PERCENT_DEV_STATE=<test state folder>/dev`, so a test copy never takes the live exporter's `export.lock` nor reads the live markers |
| C3 | `infra/prod-server/test_deploy.py` | the AP-61 static case now finds twelve unit files and four timers; a new Units case (U-dev) from today's script: a merge that adds the two devstate files to the lists ends, at the next poll, with both installed and the timer on once, recorded `units-installed`; a person's later `disable --now` is kept |
| C4 | `infra/prod-server/test_deploy_live.py` | `ROLES` and `clean()` name `devstate.service` and `devstate.timer` (disable, stop, unlink, drop-in folder), so the suite leaves no devstate unit; AP-74's two existing leftovers are not touched here (see "Leftovers") |
| C5 | `runs/AP-47/evidence/` | the measurement scripts of items 1 to 4 (below), committed with the change |
| C6 | Documents | `infra/prod-server/README.md` (units list, install, removal line gains the devstate timer, the drop-in), `docs/monitoring.md` (the exporter runs as a timer now), `tools/README.md`, `STATUS.md` |

No file under `services/`, no `.service`, `.timer` or `.socket` file and no file of `tools/devstate.py`'s code changes.
That matters: `changed()` in `deploy` marks any changed unit file under `infra/prod-server/` as a show restart.

### The settings drop-in (light, touches the live user unit folder: marked)

The unit reads two settings that are never committed (AP-25 condition 4): the development repository and the folder
the development sessions work in; and `own_names()` needs the page's public host name, which the unit does not load.
Before the install reaches the server, the coordinator writes one drop-in for `agent-percent-devstate.service` with
`AGENT_PERCENT_DEV_REPO`, `AGENT_PERCENT_DEV_WORK` (the folder that holds the development checkout and its worktrees)
and `AGENT_PERCENT_HOST`, mode 600, with the file tool, never echoed, never in a command's arguments. A drop-in
before its unit exists is inert; the deploy never writes drop-ins (README: "use a drop-in"). Without it the exporter
writes "not known", the state of today, so the order can only make the page better.

## How the install reaches the live server without restarting the show

1. The merge lands on `main`. The deploy timer (every five minutes) runs `deploy auto` with the old script: the diff
   holds `infra/prod-server/deploy`, tests, documents and records, so `changed()` gives group `nothing`; nothing
   restarts; the old script's lists lack the devstate units.
2. At the next poll the new script runs `settle_units` (AP-68): the two files are missing, so it writes them, runs
   `daemon-reload` and `enable --now agent-percent-devstate.timer` once, notes it in `units.json` and records
   `units-installed`. `daemon-reload` restarts no unit. The show, the page and the lab are untouched.
3. Check (light, read-only, by anyone): `systemctl --user list-timers agent-percent-devstate.timer`; the deploy's
   records at `/deploys` show `units-installed` for the commit; `/dev-state` answers with an age under 90 s.

A test (C3) asserts that the branch's own list of changed paths gives `nothing` from `changed()`; broken version: one
comment line added to `agent-percent-devstate.timer`, which must give `show`.

## Order: the install before the proofs (question for the decider)

`finish` says an item that only a run on the server after the merge can prove may not stay in a plan; and a proof
only the builder can make does not count. Every item here needs the installed timer, which arrives only by a merge.
Two ways out:

- **A (recommended): two pull requests of this ticket.** PR 1 carries C1 to C6 with their offline tests and
  seen-to-fail versions; it goes through compliance, review and test on those (the reviewer is told the five items are
  proven by PR 2), and is merged without a close. The ticket stays `in-progress`. After the deploy installs the timer,
  the measurements run (below) and PR 2 carries the records; compliance, review and test repeat the read-only checks
  themselves, then close and merge. The wording "installed by this ticket's work" stays true.
- **B: the `pm` splits the install into a Task of its own**, merged first; AP-47's build is then only the measurements.

Either way no item is claimed from a run only the builder can make: every live figure is written by a measuring
`tester` (AP-63's pattern) and each checker repeats a read-only check in its own clone.

## Definition of Done, item by item

Figures measured on this machine unless marked: timer 20 s with `AccuracySec=1s` (unit file); one export 0.183 s CPU,
slowest 0.62 s (AP-25 `cpu.py`, 30 exports); the page polls every 10 s and says "not known" at 90 s (`index.html`);
AP-25's loop measurement gave 20.6 to 21.0 s at 20 s and 121.3 s at 120 s.

### Item 1: a real alarm appears within 90 s and clears within 90 s (see "Item 1" below)

- *Change:* none beyond the install; the exporter reads the installed monitor's file from its default state folder.
- *Check:* `runs/AP-47/evidence/alarm_lag.py`, light, detached, pid file, exit code to a file: every 2 s it reads the
  set of distinct lines of `alarms-public.json` and of `/dev-state` on loopback (which never wakes the lab); for each
  change of the file's set it records the seconds until `/dev-state` has the same set, plus 10 s for the page's poll.
  Pass: one opening and one clearing, each under 90 s. It prints times and fixed words, never a line's figure.
- *Seen to fail first:* run against the server before the install: no `/dev-state` file, so it reports "not shown"
  and exits 1. A second broken version: the check's limit set to 5 s, which the measured lag must exceed.

### Item 2: both resting messages within 60 s through the systemd timer; at 120 s over 60 s

- *Change:* `runs/AP-47/evidence/timer_minute.py`, from AP-25's `within_minute.py`, with the loop replaced by a test
  timer: the committed unit and timer copied as `agent-percent-t47-devstate.*` with `@CHECKOUT@` set to a scratch
  clone and a drop-in giving the scratch repository, work folder, markers folder and monitor folder. The 120 s run
  adds a drop-in resetting `OnUnitActiveSec` to 120 s. The second show instance is the scratch clone's page server on
  a port of its own, `agent-percent-lab-t47`, headless Chrome on `/lab`, and the clone's `agent.py --ideas 0`. The
  session stand-in is a script named `claude` in the scratch work folder; both are stopped by pid file, the session
  with SIGKILL so its own clean-up does not run.
- *Check:* three runs at 20 s, each under 60 s; one at 120 s, over 60 s. At the end every `agent-percent-t47-*`
  unit file, loaded unit and process is gone; the script counts them and fails on any.
- *Seen to fail first:* the 120 s run is the broken version; and the clean-up with its `unlink` removed must fail the
  leftover count.
- **Heavy, one turn** (Chrome, a page server, the agent). Touches the live user manager with test names only
  (`daemon-reload`, the test timer): marked.

### Item 3: the exporter's share of one core over an hour

- *Check:* `runs/AP-47/evidence/cpu_hour.py`, light, detached: every 5 s it reads `InvocationID`, `ActiveState` and
  `CPUUsageNSec` of `agent-percent-devstate.service` and adds each finished invocation once; after 3600 s it writes
  runs, missed runs and the share. Before relying on it, the build shows on the monitor's oneshot unit that
  `CPUUsageNSec` after an exit is that run's own, not a sum (two readings across one run).
- *Estimate, not measured on the timer:* about 180 runs and 0.9 % of one core. No gate rests on it; the item asks for
  the figure.
- *Seen to fail first:* the script with the per-invocation key dropped counts one run 3 to 4 times; its own test on a
  recorded sample shows the inflated sum.

### Item 4: a real development session shows ticket and stage within 60 s, and resting within 60 s of its close

- *Check:* `runs/AP-47/evidence/session_lag.py`, light, detached, reads `AGENT_PERCENT_DEV_WORK` from the unit's
  settings itself and never prints it. Part a: `devstate.py begin AP-47 test tester` while the real session is open;
  the time until `/dev-state` names AP-47 and `test`, plus 10 s; then `end`. Part b: it waits up to 48 h for the
  moment no real session process (name `claude`, no `-p`, working folder inside that folder) is left, which happens at
  a pause of the maintainer's session, and measures the time to the resting line. Part c: right after, it starts a
  stand-in named `claude` with `-p` in that folder for 70 s and asserts the page stays resting; a real `claude -p`
  would spend tokens and has the same name and arguments, which is all the exporter reads.
- *Seen to fail first:* part a before the install (no file: fails); part c with the stand-in started without `-p`
  must turn the page to "idle" and fail.
- Part b depends on the session closing; if it has not closed within 48 h, the item is not ticked and the record
  says so.

### Item 5: `alarms-public.json` exists and `/dev-state` shows its lines

- *Check:* light, read-only, any checker: the file's distinct lines equal `/dev-state`'s `alarms`, one comparison
  printing counts and "equal" or "different". Today the file holds one line, the disk's main warning.
- *Seen to fail first:* the same comparison before the install gives "different" (no answer).

## Item 1: no alarm can be raised on demand (question for the decider)

The DoD says "as the monitor's own mutation script raises one", but `seen_to_fail.py` breaks a copy of the code
under the tests; it raises nothing on the server. Every live alarm is unsafe to provoke here: load and memory would
slow the live show; the page's alarm needs the page down; the main disk's critical level starts the clean-up; and
`/tmp` is a memory file system, so filling it to 85 % would take about 1.1 GB of the 1.6 GB available. The scratch
disk's pace warning opens and clears by itself (six times between 15:49 and 18:23 UTC today), but its sentence is the
same as the main disk's warning, which has been open since 2026-12-17, and the exporter lists a sentence once, so the
page does not change. Options:

1. Keep the item and let `alarm_lag.py` wait for a change of the set: once the main disk is below its warning level
   (AP-57 frees room), the scratch openings show. Not dated.
2. The `pm` rewords item 1 to accept the change the monitor's silence causes: the monitor's timer stopped for six
   minutes (light, touches the live monitor's timer: marked; the README allows a stop) gives "The resource monitor has
   not reported lately", and its restart clears it; both measured by `alarm_lag.py`.
3. Move item 1 into AP-57's Definition of Done, whose work brings the disk under the level that makes option 1 work.

Recommended: run `alarm_lag.py` through the whole measurement period (option 1); if no opening is seen by the time
item 4 is measured, option 2 with the `pm`'s wording.

## Leftovers of the live deploy suite

From this change on, the deploy installs a test copy of the devstate units in the live suite, as it installs the
board status's (AP-74). C4 names both devstate roles in the suite's clean-up, so the leftover count stays at AP-74's
six and does not become ten. C2 keeps the test copy away from the live markers and lock while it runs. If AP-74
merges first and derives the list from `UNIT_FILES`, C4 is dropped. Check: an offline test asserts that `ROLES`
contains both devstate roles and `clean()` disables `devstate.timer`; broken versions: each name removed, one at a
time. The live run's record compares its leftover line with AP-52's.

## Steps, light or heavy

| Step | Kind | Touches |
|---|---|---|
| Build C1 to C6, offline tests, seen-to-fail script | light, one test file at a time | the ticket's own worktree |
| The settings drop-in | light | live user unit folder (marked) |
| `finish` step 1: `test_deploy_live.py` (the branch changes `deploy`) | **heavy, one turn** | test units on the live user manager (marked) |
| `finish` step 1: `test_deploy.py` (about 630 s) | light but long: detached, exit code to a file | own clone |
| Merge of PR 1, the deploy installs the timer | light, by the deploy timer | live user manager (the deploy's own work) |
| Items 1, 3, 4, 5 watchers | light, detached, pid files | reads the live page and state folders only; `begin`/`end` marks |
| Item 2 `timer_minute.py` | **heavy, one turn** | test units and a test show on another port (marked) |

No step restarts the live show, its page or its lab. Each heavy turn is taken between two thinking runs of the live
show, one at a time.

## Limits and inputs (the `finish` skill's first paragraph)

- Limits promised: 90 s (item 1), 60 s (items 2, 4). What runs against them: the timer's interval and accuracy (20 s,
  1 s, read from the committed files, asserted by AP-25's static test), one export (slowest 0.62 s, `TimeoutStartSec`
  15 s), the page's poll (10 s), the monitor's minute, a skipped export when another run holds the lock (C2 removes
  the test copy as a holder), a clock step (the page uses the server's age).
- Files the change's code reads: the commit's unit files (`git show`), `units.json`; both are covered by AP-68's
  tests. The measuring scripts read `/dev-state`, `alarms-public.json` and `/proc`; each treats a file that cannot be
  read or decoded as "not shown" and goes on, and their own tests feed undecodable bytes, another shape, a folder and
  a dangling link.
- This is not a guard or a gate, so no allow-list rows are needed.

## What it does not show

- No change to the page, its text or `devRender`, and none to `tools/devstate.py`.
- Stage marks stay by hand: a stage nobody marked shows as "no stage is running" until AP-3 or AP-8 write them; stale
  markers (two exist today) are not cleaned here.
- No foreman: when the maintainer's session closes the page says development rests.
- AP-74's two existing leftovers are not fixed; no alarm is provoked; the dev repository's path, the folder of the
  sessions and the user's name are only in the drop-in, never on the page or in a record.

## Evidence

- `systemctl --user list-timers --all 'agent-percent-*'` at 18:27 UTC: three timers (monitor, deploy, board status).
- `ls` of the show's results folder: no `dev-state.json`. The monitor's state folder holds `alarms-public.json` with
  one line, "disk filling up: the project is watching it".
- The monitor's alarm log: the main disk's warning opened 2026-12-17 and has not cleared; the scratch disk's warning
  opened and cleared six times between 15:49 and 18:23 UTC.
- `df` and `free`: `/tmp` is a 1.9 GB memory file system at 27 %; the home disk at 88 %; 1.6 GB memory available.
- A scan of `/proc` of the user's processes: one `claude`, no `-p`, working folder in the development folder.
- `python3 tools/check_private.py files`: exit 0, with its warning that the private list is empty, so names are not
  checked by it; this record names no path of the server, no user and no host by hand.

## Decisions and open points

- For the decider: the order (A or B) and item 1's option.
- The build follows AP-57's merge or takes its text of `deploy` into account (pm, 2026-12-21).
- To the maintainer: nothing. No money, account, credential, licence or loosened gate.

## Workflow observations

- The rule "proved before the merge" and a ticket whose subject is the install by the rolling deploy pull against
  each other; the skill could name a two-pull-request path for install tickets.
- AP-25 wrote a DoD item around a mechanism ("the mutation script raises one") that does not exist on the server; a
  plan that moves an item to a follow-up could be asked to name the live mechanism.
