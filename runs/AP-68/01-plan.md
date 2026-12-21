---
ticket: AP-68
stage: plan
role: developer
result: done
commit: c4afa4fa68ea9da74d825d9aba5da2555097d656
model: opus
tokens_out: total 167292
started: 2026-12-21
ended: 2026-12-21
---

## Summary

One new function in `deploy`, `settle_units`, installs missing or different units of the known list and switches each new
timer on **once**. It runs at the start of every run, before the "nothing new" return, and after a deploy that passed.
It has no health check, no restart and no rollback. A small state file remembers which timers were switched on, so a
timer that a person turned off stays off. The server repairs itself in the second run after the merge, about 10 minutes
after it at most when no other deploy is running. Nothing on the server is done by hand.

## What was done

Read: the ticket; `infra/prod-server/deploy` and the matching parts of `test_deploy.py` and `seen_to_fail_deploy.py`;
`infra/prod-server/README.md`; the board status and deploy units; `runs/AP-61/06-plan-decision.md` (condition 8);
`docs/workflow.md` (stage 6); `.claude/skills/finish/SKILL.md`, whose first paragraph this plan is checked against at the
end; `ci.yml`; the `deploy` diff of `agent/AP-57-disk-room`. The present behaviour was reproduced in a scratch clone
with the existing stubs. No repository file but this record was written.

### The trap in the obvious fix

"Switch a timer on when this run wrote its file" fails on the server as it is. Today's script already lists the board
status units, so when it takes this fix it **writes both files, reloads, and enables nothing**. The new script then
finds the files in place and the timer off, which looks the same as a timer someone turned off. This was reproduced
(Evidence, B). So the deploy has to remember what it switched on.

### The change in `deploy`

1. **`settle_units(settings, state)`**, for the checked-out commit `head()`. It does nothing when `head()` is none or in
   the `failed` list.
   - It reads `units.json` in the state folder: `on` (timers already switched on once), `open` (work begun and not
     finished), `told` (the commit whose failure was already recorded).
   - *Due* timers are those in `TIMERS` that are not in `BY_HAND`, not in `on`, not masked, and carried by the commit.
     `BY_HAND = ("deploy.timer", "monitor.timer")`: `deploy install` enabled these two before this file existed, so the
     automatic path never switches them on.
   - Quiet case: no unit missing or different (`install_units_needed`), nothing due, not `open`, `on` unchanged. It
     returns at once, with no `systemctl` call and no write.
   - Otherwise, in this order: write `open: true`; `install_units`; `daemon-reload`; `enable --now` for each due timer,
     adding it to `on` when that succeeds; ask `install_units_needed` again; write `units.json`.
   - It catches `OSError` and `RuntimeError` itself, so a failed repair never stops the deploy of a new merge.
   - Its `systemctl` calls get 20 s each (`SETTLE_SECONDS`): 40 s with one new timer, 80 s for both places it runs in,
     inside `SLACK` (300 s). `WORST_CASE` and `TimeoutStartSec` stay as they are. If a run is ended half-way, `open`
     makes the next run finish the work.
2. **`deploy()`** calls it first. When there is nothing new (`auto`), or the target is already checked out (by hand), its
   outcome is the run's outcome. Being first, it also works while `main`'s newest commit is failed, held by the disk or
   unreachable.
3. **`switch_and_check()`** calls it after `record()`, only when the health check passed. A unit that could not be
   written then shows in the exit code of the same run.
4. **`switch()`** catches an `OSError` from `install_units`, says so and goes on. Today that error ends the run with no
   record. For a *show* change it also leaves the marker, so the next run restarts the show, and the cycle repeats.
5. **`masked(path)`**: true when the unit's path is a link to exactly `/dev/null`. `install_units`,
   `install_units_needed`, the due list and `install` skip such a unit. Today the deploy moves that link aside and writes
   the unit back, which undoes the mask. A link to nowhere or any other shape is still set aside and written again.
6. **`install`** still enables every timer, because a person asked for it. It leaves a masked one alone and says so, and
   it writes the enabled ones into `on`. It gets `state` as an argument.
7. **Words**: results `units-installed` and `units-failed`; one alarm kind, `units-failed`. The record keeps its fixed
   keys: group `nothing`, nothing restarted, before = target = after.

No `.service`, `.timer` or `.socket` file is changed. A change to one under `infra/prod-server/` would make this merge
restart the show.

### Which run does what

The deploy timer fires every 5 minutes (`OnCalendar=*:0/5`, `AccuracySec=10s`). The 13 deploys of group `nothing` on
record took 0 to 2 s.

**The server now.** 1d985de is checked out, eight units are installed, the deploy and monitor timers are enabled and
active, and the board status units are missing (read today).

| Run | Script in memory | What happens |
|---|---|---|
| every run until the merge | 1d985de | returns at "nothing new"; the units stay missing |
| run 1, at most 5 min 10 s after the merge | 1d985de | the diff is script, tests, documents, board and records: group `nothing`, no restart. Writes the two board status files, reloads, checks out the fix, records `deployed`. The timer is still off |
| run 2, the next tick | the fix | nothing new; no `units.json`, so the board status timer is due. Reload, `enable --now`, `on: [board-status.timer]`, one record `units-installed` |
| run 3 and later | the fix | the quiet case: no `systemctl` call, no write but `last-poll` |

The bound is about 10 min 20 s from the merge to an active timer, plus the length of a deploy that is running when the
merge lands (at most 4200 s, L1). The board status itself first runs about a minute later (`OnActiveSec=1min`). If the
health check of run 1 fails, today's rule applies: the commit goes on the failed list and the fix arrives with the next
merge.

**A later merge that adds a unit and timer.** Run 1 (the script before the merge) deploys it with its old list. Run 2
(the merged script) finds the files missing, installs them, reloads and enables the timer. Run 3 is quiet. The merge
itself still restarts the show once when its units are under `infra/prod-server/` (existing rule L2); run 2 restarts
nothing.

### Which units, and what a person did

- **Only the known lists**: files from `UNIT_FILES`, timers from `TIMERS`. Never a glob, and never what lies in the unit
  folder. `NOT_YET_INSTALLED` stays untouched (AP-47). A new service that no timer starts is installed, not enabled.
- **Turned off on purpose**: systemd answers `disabled` both for a timer never enabled and for one a person disabled.
  `on` tells them apart. Not in `on` means the deploy never switched it on, so it does. In `on` means it once did, so
  whatever the timer is now is a person's choice and it is not touched. `disable --now` and `stop` both hold.
- **Masked**: left alone, whatever `on` says. `systemctl mask` refuses while the unit's own file exists (measured), so
  the README names `disable --now` as the way to turn a timer off.
- **`units.json` lost or damaged** counts as missing. The board status timer would then be switched on once more, with a
  record and a line in the output, so not silently. `BY_HAND` timers stay as they are.
- **A unit edited by hand** is written back at the next poll. Today that happens at the next merge. A lasting change
  belongs in a drop-in (`systemctl --user edit`), which the deploy never touches; the README says so.
- **Removed by a merge**: as today, the installed file stays and may keep running. The deploy does not disable or delete
  it, and the README says that such a merge needs its own step. Its name leaves `on` at the first run of the new list, so
  the same timer added again later is switched on again.

### When it fails

- Failures: a file that cannot be written, a reload or an `enable --now` that does not return 0, a unit still missing.
- Output, on the error stream: "the units of <short> are not all in place; the next poll tries again", with the unit
  names from the fixed lists. Never raw `systemctl` text.
- One `units-failed` record and one alarm per commit (`told`), not one per poll. `brief` shows the alarm. Success
  removes it and writes `units-installed`.
- The exit code is 1 in every failing run, so the deploy's unit shows as failed until it works.
- Every poll tries again, with no limit: at most three short calls every 5 minutes.
- It never adds a commit to `failed` and never calls `rollback` or `restart`. After a passed deploy the `deployed` record
  stays, because the code is live, and `units-failed` follows it in the same run.

### What a difference in units alone gives today

- `auto`: nothing. It returns before asking.
- By hand on the same commit: the diff is empty, so the group is `nothing` and nothing restarts. But the run goes through
  `switch_and_check`, so a health check that fails for another reason puts the **live** commit on the failed list and
  rolls back. That is why the fix does not simply remove the early return, and why the same-commit call by hand now ends
  in `settle_units`.

### AP-57, in either merge order

- AP-57 changes the imports, the constants, `held()` and the functions beside it, the `if lab:` part of `deploy()`, and
  adds the command `room`. This plan changes the lines above `if lab:`, `switch`, the end of `switch_and_check`,
  `install`, the unit functions and the word lists. No line is shared, and `room` never calls `deploy()`. In
  `seen_to_fail_deploy.py` the new entries go beside the install entries, not at the end where AP-57 adds its own.
- **AP-68 first**: AP-57 changes the deploy's unit file, so its merge restarts the show (as it would today). Its unit is
  written by `switch`; the next poll is quiet.
- **AP-57 first**: its larger `WORST_CASE` stays as it is; this plan touches neither number.
- Whichever merges second merges `main` in, runs `test_deploy.py` and both sets of broken versions, and is checked again.

### Files

`infra/prod-server/deploy`, `test_deploy.py`, `seen_to_fail_deploy.py`, `README.md` and, if a command is added there, the
list in `test_readme_commands.py`; `.github/workflows/ci.yml` (`fetch-depth: 0` in the `deploy` job, because the tests
read old scripts from the history); `STATUS.md`, `CHANGELOG.md`; the ticket and its records.

### The tests

A class `Units` in `test_deploy.py`, with the existing throw-away world.

- **Old scripts** are the real ones: `git show <commit>:infra/prod-server/deploy` for 10c8a4a (before AP-61) and 1d985de.
  A missing commit fails the test; it does not skip it. The script of broken versions works on a copy without history, so
  it names the real clone in one environment variable.
- **Each run is a new process in effect**: the module is loaded again from the checkout before every `auto`.
- **The `systemctl` stub** learns `enable --now`, `disable --now`, `stop`, `is-enabled` and `is-active` for timers, with
  state in the world's folder. As measured on the real one, `enable` fails on a masked or absent unit. A failure is
  switched on per verb and unit, and the call log shows how often it fired; each test asserts that count.
- **Worlds start settled** (units in place, `units.json` written) unless a test asks otherwise, so the existing poll tests
  keep their meaning.

One row per case. "Broken version" is an exact-text replacement in `seen_to_fail_deploy.py`.

| # | Case | Broken version that must fail it |
|---|---|---|
| U1 | From the 10c8a4a script, a merge brings the two units and the new script; after run 2 both files are installed and the timer is enabled and active | the merged script is 1d985de's, whole |
| U2 | From exactly today's state (asserted first: 1d985de's script, eight units, two timers on, board status missing), the fix arrives; run 1 leaves the timer off, run 2 switches it on | the merged script is 1d985de's, whole |
| U3 | Cause 1: after a run whose list lacked the units, the next run installs the files | `settle_units` does not call `install_units` |
| U4 | Cause 2: nothing new on `main`, one unit file missing, a quiet poll repairs it | `settle_units` is called after the "nothing new" return |
| U5 | Cause 3: files in place, timer never switched on; the next run enables it | the `enable --now` loop removed |
| U6 | `enable` fails: exit 1, one `units-failed` record and one alarm over three polls, `failed` list and `HEAD` unchanged; then it works, the timer is on and the alarm is gone | the result of `enable` ignored |
| U7 | The same with `daemon-reload` failing | the result of the reload ignored |
| U8 | The unit folder cannot be written, in a quiet run: as U6 | the caught error counted as success |
| U9 | The unit folder cannot be written while a *show* merge is taken: one restart of the show, `deployed` then `units-failed`, exit 1, no rollback; the next polls restart nothing | the catch in `switch` removed |
| U10 | One record per commit, not per poll | `told` not written |
| U11 | 20 quiet polls: no `systemctl` call, no restart, every file the same (bytes and times) except `last-poll` | the quiet return removed |
| U12 | A repair restarts nothing: the count of `restart`, `start` and `stop` calls stays 0 | `restart(settings, "show")` added to `settle_units` |
| U13 | A repair while the health check would fail (page answers wrongly): repaired, no rollback, not on the failed list | the same-commit path sent back through `switch_and_check` |
| U14 | `disable --now` on the board status timer: still off after 3 polls and after a new merge | `on` ignored |
| U15 | `stop` alone: still stopped after 3 polls | `on` ignored |
| U16 | The monitor's timer off and no `units.json`: stays off | `BY_HAND` empty |
| U17 | A masked timer: the link is still there after a poll, after a merge and after `install`; not enabled, no failure | `masked` answers false |
| U18 | An unknown unit file of the project in the unit folder, and one beside the scripts but in no list: neither enabled nor changed | the due list built by a glob |
| U19 | A merge removes a unit and its timer: polls stay quiet, the file stays; added again later, the timer is switched on | `on` not cut to `TIMERS` |
| U20 | Killed (SIGKILL, a real child process) at the reload after a new service was written: the next run reloads | `open` written only at the end |
| U21 | `units.json` as undecodable bytes, a JSON list, `on` as a number, a folder, a pipe, a link to nowhere: read as missing, no crash, no wait | one version per shape: the type check of `on` removed; `state.read` replaced by a plain read |
| U22 | A held lab build and a unit missing: the unit is repaired and the hold is still answered with 3 | `settle_units` called only when nothing is new |
| U23 | `main`'s newest commit is on the failed list: the good commit's units are repaired | the same version as U4 |
| U24 | The checked-out commit itself is on the failed list: nothing is installed or enabled | the check of the failed list removed |
| U25 | Every unit name in the stub's log starts with the test prefix, the stub is the `systemctl` that `PATH` finds, and every written file is under the test's folder | `settle_units` builds names with the public prefix |
| U26 | No planted private value in any output of U6 to U9 (error text planted in the stub) | the caught error printed |
| U27 | Every timer in `TIMERS` has `[Install]` with `WantedBy=timers.target`; without it `enable` would not survive a restart of the server | the line removed from one timer file |

Existing tests that must stay green unchanged in meaning: `Shapes` (a link to nowhere is still written again), `Install`,
`Records`, `Rollback`.

**What can run against the limits.** One switch-on per timer: a lost or damaged `units.json` (U21), a removed and
returned timer (U19), two runs at once (the lock, held before `settle_units`; existing test). One record per commit: a
long failure (U10). No clock is read for any decision. Files read: `units.json` (U21), the installed units (existing
`Shapes` test), the lists `failed` and `alarms.json` (existing tests).

**As a guard on switching timers on.** It stops: a disabled, stopped or masked known timer coming back, and an unlisted
one being enabled. It does not stop: a timer turned off by hand *before* the deploy first switched it on, or after
`units.json` was lost. What covers that: the record and the output line, and `BY_HAND` for the two that exist today.

### Each Definition-of-Done item

The tester runs these in its own clone (full history), with stubs only and no heavy slot:

- `python3 -B infra/prod-server/test_deploy.py Units`
- `python3 -B infra/prod-server/seen_to_fail_deploy.py AP-68` (every new entry carries `AP-68` in its name)
- `python3 -B infra/prod-server/test_deploy.py`, detached, with its exit code in a file: three of its classes alone took
  178 s here

| Item | Met by | Seen to fail |
|---|---|---|
| 1 a merge with a service and timer ends installed, enabled and active, from the old script | U1 | with 1d985de's script as the merged one |
| 2 each cause has its own case | U3, U4, U5 | each with only its own cause put back |
| 3 the server's present state is repaired | U2 | with 1d985de's script as the merged one |
| 4 a failure is said, recorded, never a clean success, and tried again | U6 to U10 | one version each |
| 5 a quiet run changes and restarts nothing; a repair restarts nothing | U11, U12, U13 | one version each |
| 6 no test touches the public units or state | U25 | the public prefix |
| 7 the README | "How a unit that a merge adds gets installed and enabled": which run, in how many minutes, how to turn a timer off for good, drop-ins, a removed unit, the failure words; a row L14 in the limits table. The reviewer compares it with U1, U14, U17 and U19 | not a behaviour; no broken version |

Item 5 says "changes no file". Every poll already writes the time of the poll into `last-poll` (README, L10). This plan
reads the item as "no other file" (open choice 3).

The live proof (timer active, `/board` answers `branches`) is AP-63's first item already, so no item here waits for a
deploy.

### The merge

Placed as condition 8 of AP-61's plan decision says: nobody holds the heavy slot, no pause by the maintainer is in force,
and the last deploy result is not `held`. This merge should restart nothing. Nobody runs `deploy`, `deploy install` or
`systemctl enable` on the live units. If run 2 does not do its work, that is a new Bug.

### The 503 for 180 seconds: not in this ticket

It is a different fault (what happens between the stop of the page and its start), its proof needs the lab image and the
heavy slot, and this merge restarts nothing, so it cannot meet it.

It may not need a new ticket either. **AP-57's branch already carries a fix for the observed case**: its `show start`
does not build an image that already has the wanted `lab-tree` label. On 1d985de the lab had not changed, so with that
code there would have been no build while the page was down. When the lab does change, the deploy builds before the stop
already. What stays open is a missing image (removed, or never built).

Proposal for the `pm`: a comment on AP-57 that says so. Should AP-57 wait long for its answer, move those lines of `show`
and their test into a small Bug of their own.

## Evidence

Scratch clone at 1d985de, the existing `World` with its stubs, the module loaded again before each run:

    A. AP-61's merge, taken by the script of 10c8a4a
    run 1   board units: []   enable calls: []   show restarts: 1 more   deployed, group show
    run 2   board units: []   enable calls: []   nothing more
    run 3   board units: []   enable calls: []   nothing more

    B. today's state, then a merge that changes only `deploy`, taken by the script of 1d985de
    run 1   board units: service and timer written   enable calls: []   reloads: 1   restarts: 0   deployed, group nothing
    run 2   the same files                            enable calls: []   nothing more

- Read-only on the server: deploy and monitor timers `enabled` and `active`; board status timer `not-found`; systemd 259.
- Real `systemctl --root=<scratch folder>`: `is-enabled` answers `disabled` before the first `enable` and again after
  `disable`; `enable` on a link to `/dev/null` fails with exit 1; `mask` fails with exit 1 while the unit's file exists.
- Durations from the deploy's own log: 13 deploys of group `nothing`, 0 to 2 s; the deploy of 1d985de, 421 s with 180 s of
  the stand-in.
- `git show` of one file: 5.2 ms, so ten units cost a quiet poll about 52 ms. The test with 1000 polls grows by about 52 s
  (calculated). CI's `deploy` job took 3 min 26 s on 1d985de, with a limit of 12 min.
- Not measured, estimates: the time of a real `daemon-reload` and `enable --now` (20 s are allowed for each). No
  Definition-of-Done item rests on it; a run past the limit counts as a failure and is tried again.

## Decisions and open points

For the decider:

1. **`units.json` as the memory of what was switched on** (proposed). Without it, the server's state after run 1 cannot be
   told from a timer a person disabled. The alternative is to enable every known timer at every poll, which is smaller but
   undoes a person's choice.
2. **`BY_HAND`**: the automatic path never switches on the deploy's and the monitor's timers (proposed). The alternative
   is to treat them like the rest, which would switch the monitor on once if it were turned off before run 2.
3. **"Changes no file"** read as "no file but `last-poll`". If the item is meant literally, the poll's time stamp has to go,
   and that is a change to L10.
4. **A hand-edited unit is written back within 5 minutes**, not at the next merge (proposed, so that a unit rendered by an
   old script is corrected too). The alternative is that a quiet run installs only missing files.
5. **A masked unit stays masked, also for `deploy install`** (proposed). Today both undo the mask.
6. **A removed unit is not disabled or deleted** (proposed: README only). If automatic removal is wanted, it is a ticket
   of its own.
7. **The 503**: a comment on AP-57 instead of a new ticket (proposed).

Checked against the first paragraph of `.claude/skills/finish/SKILL.md`:

- What the guard stops, does not stop, and what covers the rest: stated. It allows a known list and denies the rest.
- One row per case with its own broken version, as exact-text replacements in a committed script: the table. U1 and U2
  replace the whole script by 1d985de's, which needs a small addition to that script. The script has to run its tests
  with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`; today it does not, so the build adds both.
- Faked steps count how often they fired; the kill is a real SIGKILL (U20).
- Limits, what runs against them, and every file read with bad bytes and other shapes: listed.
- Every Definition-of-Done item has a check the tester can run in its own clone. None needs a deploy; the live proof is
  already AP-63's.
- Figures are measured or marked as calculated or estimated.
- The plan runs no command on the server; the merge is taken by the timer.

Privacy: the new output holds fixed words, unit names of the public list and short commits. `units.json` holds unit names
and one commit hash, and it stays in the private state folder.

## Workflow observations

- AP-61's checks covered `deploy install` but not the path a merge really takes. A test that starts from the script on the
  server would have shown it. U1 can serve every later ticket that adds a unit.
- The obvious fix would have passed a test with new files and failed on the server. Reproducing the present state first
  showed that.
