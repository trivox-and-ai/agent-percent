---
ticket: AP-47
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 21c229eba3adb718df7f5a232d547d50544199af
model: opus
tokens_out: total 122920
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Approved with eleven conditions. Question 1, the order: **B**, the install goes to a Task of its own that the `pm` files
now. It is proven offline and merged through the normal gate. AP-47 then measures the live install before its own merge.
Question 2, item 1: **wait**, and the `pm` rewords only the parenthetical about a mutation script that does not exist.
Item 2's writes to the live user manager move from the checkers to the coordinator, as push did in AP-63.

## What was done

Read `.claude/rules/RULES.md`, `CLAUDE.md`, `docs/workflow.md` (the stage table, "The decider"), and
`.claude/skills/finish/SKILL.md`, whose first paragraph is checked below. Also read the ticket with its four comments,
`runs/AP-47/01-plan.md`, `02-compliance-plan.md`, `runs/AP-25/06-plan-decision.md`, `tools/devstate.py` (`alarms`,
`MONITOR_SILENT`, `begin`, `export`, the settings), `infra/prod-server/deploy` (`UNIT_FILES`, `TIMERS`, `BY_HAND`,
`NOT_YET_INSTALLED`, `changed`, `render`, `install_units`, `settle_units`), the two devstate unit files,
`infra/prod-server/README.md` (drop-ins, removal), `docs/monitoring.md`, and
`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`. Checked against `.claude/hooks/*.py`,
`.claude/settings.json`, `.claude/agents/tester.md`, `tools/board.py` (`ready`), AP-57's ticket, AP-63's plan decision
(the measuring tester) and AP-68's (placing a merge).

### Question 1: how the install reaches the server when the proofs must come first

Options:

- **A, two pull requests of AP-47** (the plan's recommendation). Rejected. Step 6 of `finish` merges only when
  `python3 tools/board.py ready AP-47` agrees, and `ready` refuses any ticket not in `done` (`tools/board.py`, `ready`).
  PR 1 could therefore merge only outside the gate, by hand. That is a second path to `main`, which `RULES.md` §3 rules
  out and which this repository's merge rule flags for review. A ticket left in progress across a merge also makes
  `finish`'s rule "every commit on the branch holds only this ticket's work" hard to judge for PR 2.
- **C, deploy the unmerged branch to the live show to measure, then merge.** Rejected. It skips CI and the rolling
  release, and it puts an unreviewed commit on the live checkout.
- **B, a separate install Task, merged first.** Chosen. Every item of that Task can be proven before its merge
  (offline tests, `changed()`, the suite's clean-up). Every item of AP-47 can then be proven before AP-47's merge,
  because the install is already live. Neither ticket keeps a post-merge item, so the skill's rule holds without a
  special path.

The risk the coordinator named: a merge that installs a broken unit is live at once. It is bounded here:

- `changed()` gives `nothing` for the install diff, so the show, page and lab do not restart. A test proves this
  (condition 1).
- The worst case is a oneshot that fails every 20 s. That is noise, not an outage: `TimeoutStartSec=15`, `Nice=10`,
  idle I/O.
- The stop is known and tested: `systemctl --user disable --now agent-percent-devstate.timer`. `settle_units` then
  keeps it off, because `units.json` remembers it was switched on once (C3).
- The live suite runs the rendered test copy under systemd once before the merge (condition 1), so a unit that does not
  run is seen first.

### Question 2: item 1 cannot be raised on demand

- **Option 2, stop the monitor's timer and reword the item around the silence.** Rejected, because it weakens the
  proof. "The resource monitor has not reported lately…" is the exporter's own sentence (`MONITOR_SILENT`, returned by
  `alarms()` for a stale file). It would prove the exporter's staleness check, not that a line the monitor raises
  reaches the page. It would also switch off the disk's watch while the home disk is at 88 % with its critical clean-up
  armed.
- **Option 3, move item 1 to AP-57.** Rejected. AP-57 is about disk room, and its six items do not touch the page. It
  would carry a check its own work does not run.
- **Option 1, wait for a real change of the alarm set.** Chosen. A real alarm opened and cleared by the installed
  monitor is a stronger proof than a provoked one. The parenthetical "(as the monitor's own mutation script raises one)"
  names a mechanism that does not exist on the server (`seen_to_fail.py` breaks a copy of the code; it raises nothing),
  so the `pm` replaces only that parenthetical (condition 5). The rest of the item is unchanged: a real alarm, the
  installed monitor, both directions, 90 s each.

  The wait is bounded so that it never holds the line. The main disk's warning clears once AP-57 or the monitor's
  clean-up frees room, which is itself a clearing. The scratch disk's pace warning opens and clears several times a day
  once the main one is closed. If neither has happened by the time items 2 to 5 are recorded, item 1 moves word for word
  to an observation Task (condition 5).

## Conditions

Role marks: **P** the `pm`, **C** the coordinator, **M** a fresh measuring `tester` (AP-63's pattern), **B** the build
record, **T/R** the step-2 tester and reviewer.

1. **(P, before any build) The install Task.** File it with `python3 tools/board.py new` as type Task, P1, EPIC-03,
   source `agent:decider`. Title: `The deploy installs the development-state exporter's units and restarts nothing`.
   Definition of Done, word for word:
   - [ ] `infra/prod-server/deploy` lists `agent-percent-devstate.service` and `agent-percent-devstate.timer` in
         `UNIT_FILES` and the timer in `TIMERS`, not in `BY_HAND`, and `NOT_YET_INSTALLED` is empty. A test replays a
         merge that adds them, taken first by the script before it, and shows that the next poll installs both files and
         switches the timer on once, recorded `units-installed`, and that a timer a person turned off afterwards stays
         off. Seen to fail against the lists without the two units.
   - [ ] A test shows that this change's own list of changed paths gives `nothing` from `changed()`. Seen to fail with
         one comment line added to `agent-percent-devstate.timer`, which must give `show`.
   - [ ] A unit rendered for test settings carries a markers folder of its own (`AGENT_PERCENT_DEV_STATE`) and a live
         render does not. The live deploy suite asserts that its test copy of the exporter ran once with result
         `success`, and its clean-up disables, stops and removes both devstate test units and their drop-in folder. An
         offline test asserts that the clean-up names both, and is seen to fail with each name removed, one at a time.
   - [ ] `infra/prod-server/README.md`, `docs/monitoring.md`, `tools/README.md` and `STATUS.md` say that the exporter
         runs as a timer, that its settings live in a drop-in nobody prints, and how to stop it for good.

   This Task carries the plan's C1 to C4 and C6. AP-47 keeps C5 and the measurements. The plan's text for C1 to C4,
   C6, "How the install reaches the live server" and "Leftovers" binds the Task's build, which needs no new plan stage
   beyond its own `/run` path. The Task follows AP-57's merge, or takes AP-57's branch text of `deploy` into account,
   as the pm ruled for AP-47 on 2026-12-21. AP-47 gets `blocked_by:` the new key until that key is merged.
2. **(C) The drop-in, before the install Task's merge.** Write the drop-in with the file tool: one file in the
   `agent-percent-devstate.service.d` folder of the live user unit folder, mode 600, holding `AGENT_PERCENT_DEV_REPO`,
   `AGENT_PERCENT_DEV_WORK` and `AGENT_PERCENT_HOST`. No command may print it: no `systemctl --user cat`,
   `systemctl --user show -p Environment`, `cat` or `grep` of it on the screen. Check it only with
   `stat -c %a <file, written as a literal>`, and later through `/dev-state` showing a known state. It is marked as
   touching a folder other than the ticket's.
3. **(P, at once) Reword AP-47** without weakening it:
   - Item 1: "the exporter's user timer installed by this ticket's work" becomes "the exporter's user timer installed
     by <new key>".
   - Item 5: "After the install" becomes "After <new key>'s install".
   - The pm's comment cites this record.
4. **(C, placing the install merge: heavy step H0)** A deploy is on the heavy list. Merge the install Task right after a
   thinking run of the live show ends, with no heavy slot held. Then, before the next thinking run, read the following
   read-only:
   - `systemctl --user list-timers agent-percent-devstate.timer`;
   - the deploy record for the merge: `units-installed` and group `nothing`;
   - one `/dev-state` answer on loopback.

   If the timer is not on, or `units-failed` appears, that is the install Task's bug and goes first. If the exporter
   misbehaves, run `systemctl --user disable --now agent-percent-devstate.timer` alone and file a Bug.
5. **(P) Item 1 waits, with its parenthetical replaced.** "(as the monitor's own mutation script raises one)" becomes
   "(one that the installed monitor opens and clears in its normal running; none is provoked on the server)".
   - The start of each lag is the `at` of the first `alarms-public.json` version whose set of lines changed: the
     monitor's own clock, not the watcher's poll.
   - The end is the first `/dev-state` answer with the same set, plus 10 s for the page's poll.
   - Pass needs one opening and one clearing, each under 90 s.
   - If both have not been seen when items 2 to 5 are recorded, the pm moves item 1, as reworded, word for word into a
     new observation Task blocked by AP-57. AP-47 then closes on items 2 to 5. The watcher keeps running for that Task.
6. **(C and M) Item 2: who does what (heavy step H2, one turn).** The checkers may not write to the live user manager
   (`tester.md` step 3; AP-63, ruling 2), so the work is split.
   - The coordinator does only the writes: `python3 -B runs/AP-47/evidence/timer_minute.py up <the tester's clone, a
     literal> 20` before the runs, `... up <clone> 120` for the last run, and `... down` at the end. The script installs
     `agent-percent-t47-devstate.*` from the commit's unit files, with `@CHECKOUT@` set to the measuring tester's clone
     and a drop-in naming that tester's scratch repository, work folder, markers folder and monitor folder.
   - The measuring tester, told that it holds the heavy slot, does everything else from its clone. It runs the test
     show with `LAB_NAME=agent-percent-lab-t47` on a port of its own, headless Chrome on `/lab`, `agent.py --ideas 0`
     and the `claude` stand-in, each started as `setsid bash -c 'echo $$ > <pid file>; <command>'` and stopped by its pid
     file. It then measures and writes `runs/AP-47/NN-measure.md`.
   - `down` counts every `agent-percent-t47-*` unit file, loaded unit and process, and exits 1 on any. The measuring
     tester repeats the count read-only with `systemctl --user list-unit-files 'agent-percent-t47-*'` and quotes it.
   - H2 starts right after a thinking run ends and is done, `down` included, before the next one. If it cannot finish
     in time, it is cut between two runs, cleaned up with `down`, and the remaining runs take the next turn the same
     way.
   - Item 4 part c's broken version (a stand-in without `-p` turns the page to "idle") is run here against the test
     show, never against the live page.
7. **(M) Items 1, 3, 4 and 5: read-only watchers.** These are light and detached: each runs as `setsid bash -c 'echo $$
   > <out>/<name>.pid; python3 -B <clone>/runs/AP-47/evidence/<name>.py > <out>/<name>.out 2>&1; echo $? >
   <out>/<name>.exit'`. `<out>` is a folder that outlives the session (not the session's scratch space), because item 4
   part b ends only when the session closes. A later measuring tester writes the record from `<out>`.
   - **Item 3** first shows, on the monitor's oneshot, whether `CPUUsageNSec` survives a run's exit. If it does not, it
     sums the "Consumed … CPU time" lines that `journalctl --user -u agent-percent-devstate.service` writes at each
     stop, filtered to those lines only. The record says which source was used.
   - **Item 4 part a** starts from the `since` of the marker that the coordinator writes anyway at `finish` step 2:
     `python3 tools/devstate.py begin AP-47 test tester`. The tester never writes the live markers.
   - **Item 4 part c**, live, uses only the correct form (`-p`). The script reads the work folder from the unit's
     settings into memory and never prints or writes it. Any error becomes a fixed word.
   - **Item 5** is one comparison that any checker repeats read-only.
8. **(B, M, T, R) The instruments stay put.** The evidence scripts are committed with their tests and with a
   `seen_to_fail.py` that follows the skill (exact text, asserted once, `python3 -B`, `PYTHONDONTWRITEBYTECODE=1`, base
   ref `base`). An observation counts only while the measured commit and the checked commit do not differ in
   `runs/AP-47/evidence/`, `tools/devstate.py`, the two devstate unit files and `devRender` in
   `services/web/live/index.html`.
9. **(C, heavy step H1) The install Task's live deploy suite** (`finish` step 1, because the branch changes `deploy`)
   takes one turn between two thinking runs. Afterwards, a read-only `systemctl --user list-unit-files` of the suite's
   test prefix shows no devstate unit. The other leftovers are equal in count and names to AP-74's six, as listed in
   `runs/AP-52/11-build.md`. Any new leftover fails the build.
10. **(All) No output carries a drop-in value.** This is compliance's first note, made binding. Scripts and failing
    tests print fixed words. Logs and exit-code files containing paths stay in `<out>` and are never committed. The
    second compliance look compares `/dev-state` and every committed evidence file with the kinds of value the drop-in
    holds.
11. **(T, R) What the step-2 checkers repeat.** Item 5 and the timer's state, read-only, in their own clones and
    turns. Items 1 to 4 they judge from the measuring tester's record and `<out>` files. The step-2 tester holds no
    heavy slot.

## Heavy steps

| Step | Who | Turn |
|---|---|---|
| H0: placing the install Task's merge and the deploy polls that follow | C | after a thinking run, done before the next |
| H1: the install Task's live deploy suite (`test_deploy_live.py`) | C | one turn |
| H2: item 2, with test timer units, test show, Chrome and agent | C writes and removes units, M measures | one turn, split only between runs |

Everything else is light: the offline tests, `test_deploy.py` (detached, exit code to a file), the watchers, the drop-in
and the checks.

## Commands set here, checked against the hooks and the agents' rules

- `private_data.py`: none of the commands is a `gh` command or a git command outside `GIT_COMMANDS`. None names the
  private list's folder, `.config/gh` or `hosts.yml`. The drop-in path is `.config/systemd/...`, which the
  `PRIVATE_LIST` pattern does not match (no wildcard after `.config/`). `setsid bash -c '…'` in the same form passed in
  AP-63.
- `show_checkout.py`: nothing set here edits the show's checkout. The test units point at the measuring tester's clone.
- `merge_email.py`: no merge command is set beyond `finish` step 6's own.
- `usage_guard.py`: judges usage, not commands.
- `tester.md` step 3: the tester only reads the live service, runs a show and a browser only with the heavy slot, stops
  processes by pid file, starts scripts with `set -eu`, and runs `devstate.py` only with `AGENT_PERCENT_DEV_STATE` in
  scratch. Every live write (the test units, `begin`, the drop-in, a `disable`) is the coordinator's.
- `pm.md`: filing and rewording tickets is its job. The decider sets the wording.

## Checked against the finish skill's first paragraph

- **Each DoD item has a check before its own ticket's merge:** yes, by ruling B and conditions 5 to 7. None is left to a
  run after AP-47's merge.
- **No proof only the builder can make:** fixed by condition 6. The coordinator does only the writes, and every
  measurement is a tester's.
- **Broken versions and a committed script:** yes, per item in the plan, plus condition 1's rows and condition 8.
- **Limits:** 90 s and 60 s, with what runs against them: interval, `AccuracySec=1s`, the slowest export 0.62 s, the
  lock, the 10 s poll, a clock step. Condition 5 replaces a poll-clock start with the monitor's own `at`.
- **Files read:** `units.json` and the unit files (AP-68's tests), `/dev-state`, `alarms-public.json`, `/proc`, and the
  unit's settings. Each unreadable file is treated as "not shown".
- **Figures:** the plan's CPU figure is an estimate, and no gate rests on it.
- **Shell form:** literals only, detached runs with exit files, pid files, marked steps.

## What would make me revisit

- `board.py ready` gains a way to merge a ticket that is not closed. A, as a recorded path, would then be worth weighing
  again.
- The install Task's deploy restarts anything, records `units-failed`, or rolls back.
- `CPUUsageNSec` and the journal both fail to give a per-run figure.
- No change of the alarm set is seen within 14 days of AP-57's merge, or AP-57 leaves the main disk above its warning
  level for good. Item 1 then needs a mechanism, and that goes to the maintainer.
- H2 does not fit between two thinking runs, even split by runs.
- AP-74 merges first and derives the suite's roles from `UNIT_FILES`. Condition 1's clean-up row then becomes a check
  of that derivation.

## Evidence

- `tools/board.py` lines 306–309: `ready` raises "is not in done" for any other column.
- `tools/devstate.py` line 165 defines `MONITOR_SILENT`. `alarms()` returns it for a stale file (line 521), so the
  sentence is the exporter's, not the monitor's.
- `infra/prod-server/deploy`:
  - `changed()` sends every `.service` or `.timer` under `infra/prod-server/` to `show`, and other paths there to
    `nothing`.
  - `install_units` names a test copy with `settings.unit(role)`.
  - The devstate timer has no `Unit=`, so a test-named timer starts only its own test-named service.
  - `render` adds the test environment after `[Service]`, which the devstate service has.
- `.claude/agents/tester.md` step 3: "Never run a command there that could start, stop or write".
- `grep` of `infra/monitor/monitor.py` and `deploy` for unit listings (`list-units`, `--failed`, `agent-percent-*`):
  none, so test-named units raise no live alarm by their names.
- `python3 tools/check_private.py files`: exit 0, with its warning that the private list is empty, so names are not
  checked by it. This record names no server path, user or host by hand.

## Decisions and open points

- Decided: B, the wait, the actor split for item 2, and heavy steps H0 to H2.
- Open, for the pm: the new key, the rewordings and AP-47's `blocked_by`.
- To the maintainer: nothing. No money, account, credential, licence or loosened gate.

## Workflow observations

- The skill has no path for a ticket whose subject is an install by the rolling deploy. "Split the install into a Task
  whose items are provable offline, then measure in the original ticket" could be written into `finish` as the
  standard answer.
- A DoD item named a live mechanism ("the monitor's own mutation script") that never existed on the server. The
  decider that writes follow-up wording could be required to name a mechanism that exists.
