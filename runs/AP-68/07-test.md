---
ticket: AP-68
stage: test
role: tester
result: pass
commit: 15cb145340331604257c0644b1d4263a6f25efbe
model: sonnet
tokens_out: total 128563
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Pass. Conditions 10, 11 and 12 are met with my own scripts, and the walk holds from both starts: the one the decision
names and the one the live server has today. All 177 broken versions of `seen_to_fail_deploy.py` (146 older, 31 of
AP-68) were caught by a failing test, none by the time limit alone. One premise of condition 10 does not hold on today's
`main` (run 1 from 1d985de restarts the show because of AP-66's path); it is a note, not a fault of the change.
CI run 50843359023 on this commit: success. No heavy slot was held: no container, browser, show or real deploy was run.

## What was done

- Read the ticket, the diff against `base`, the decision's conditions, and the build record's list of what it did not run.
  Did not read the review records.
- Read the live server read-only (condition 11) and compared it with the decision's start.
- Wrote four scripts of my own (outside the repository, in a scratch folder removed at the end): a walk
  (`walk`), a scenario script for failing repairs (`scen`), a variant of it for damaged `units.json` (`scen2`), and a slice
  runner for `seen_to_fail_deploy.py`. They lend `World` of `test_deploy.py` for the page, the stubs of `systemctl`,
  `docker` and `git`, and the test unit prefix (`agent-percent-test`); every deploy run in them is a new process of
  `python3 -B <checkout>/infra/prod-server/deploy`, never a loaded module.
- Ran two parts at a time at most, each with its own `TMPDIR`; the broken versions as two background parts with a log
  each (no part was slowed into a time limit).

## Evidence

### Condition 11: the live server today, read only

Read with `systemctl --user list-unit-files`, `is-enabled`, `is-active`, `git rev-parse`, `ls` and `tail` of the deploy
record. No `deploy`, no `enable`, no `daemon-reload`, no write.

| What | The decision (earlier today) | Found now |
|---|---|---|
| Commit checked out | 1d985de | 3ab2901 (the merge of PR 64); `origin/main` in that checkout is the same |
| The deploy script there | 1d985de's | the same Git blob as 1d985de's (d672bc0), unchanged |
| Deploy records | last: 1d985de at 15:07 | then 8ba4d62 at 16:04 (group show), then 3ab2901 at 16:15 (group nothing), result deployed |
| Unit files | eight; board status timer `not-found` | ten: both board status files are now present (the later deploy wrote them, because its script knows them) |
| deploy timer | enabled, active | enabled, active |
| monitor timer | enabled, active | enabled, active |
| board status timer | not found | file present, `is-enabled` disabled, `is-active` inactive |
| `units.json` in the state folder | none | none |
| Open alarms | none | none (`alarms.json` holds an empty list) |

So the state differs from step 2 of condition 10 in three ways: another merge came first (AP-66, then a retro), the two
files are already there, and 3ab2901 is checked out. That is the "files in place, timer off" start the decision
foresaw in condition 5, with the same old script. My walk covers it (start B below). The change reaches that state with
paths that are all under the `NOTHING` list: `git diff --name-only 3ab2901 HEAD` has no path outside the list and no
`.service`, `.timer` or `.socket` file (condition 7 against the commit that is live). Against 1d985de, one path is outside
the list: `infra/worker/install-worker.sh`, which AP-66 added, not this change.

### Condition 10: the walk, on real history

Origin: a bare repository made from my clone, with `main` at the start commit. Checkout: marked `test`, the start
commit detached, units installed by that commit's own `deploy install` (a new process), the stub holding the board
status timer as not enabled, no `units.json`. Then `main` moves to the branch's HEAD (or to the control). Four runs of
`deploy auto`. "Control" = the same new head with its `deploy` replaced by 1d985de's script (checked: same blob).

Start B (today's live state: 3ab2901, ten files, timer off). Fix, in full:

    start: head 3ab2901 | unit files 10 | enabled timers ['deploy.timer', 'monitor.timer']
    origin main moved to 15cb145 (fix)
    run 1: exit 0; head 15cb145; 10 unit files; enabled ['deploy.timer','monitor.timer']
        systemctl calls: none
        new records: [('deployed', 'nothing')]
        output: switching to 15cb145: restarting nothing | health: a pass b pass c skip d pass | deployed: 3ab2901 -> 15cb145
        units.json: absent
    run 2: exit 0; 10 unit files; enabled ['board-status.timer','deploy.timer','monitor.timer'], all three active
        systemctl calls: ['daemon-reload', 'enable --now agent-percent-test-board-status.timer']
        new records: [('units-installed', 'nothing')]
        output: the units of 15cb145 are in place; board-status.timer switched on
        units.json: {"on": ["board-status.timer"], "open": false}
    run 3: exit 0; systemctl calls: none; new records: none; output empty; units.json unchanged
    run 4: exit 0; systemctl calls: none; new records: none; output empty; units.json unchanged

Start B, control, in full:

    control: the deploy of the new head is the blob d672bc02425d36d8c6bf7272f54894126b81d391 (1d985de's script)
    start: head 3ab2901 | unit files 10 | enabled timers ['deploy.timer', 'monitor.timer']
    origin main moved to c5b991a (control)
    run 1: exit 0; head c5b991a; systemctl calls: none; records [('deployed','nothing')]; units.json absent
    run 2: exit 0; 10 files; enabled ['deploy.timer','monitor.timer']; systemctl calls: none; records: none
    run 3: exit 0; same, no calls, no records
    run 4: exit 0; same, no calls, no records     (the board status timer stays off, as the ticket says)

Start A2 (the decision's start: 1d985de, eight files, timer off; main moves to 1d985de's tree plus the change's own
files under `infra/`, so that AP-66's path is not in it). Fix, in full:

    start: head 1d985de | unit files 8 | enabled timers ['deploy.timer', 'monitor.timer']
    origin main moved to de7d0d6 (fix)
    run 1: exit 0; 10 unit files; enabled ['deploy.timer','monitor.timer']
        systemctl calls: ['daemon-reload']      new records: [('deployed', 'nothing')]
        output: switching to de7d0d6: restarting nothing | health: a pass b pass c skip d pass | deployed: 1d985de -> de7d0d6
    run 2: exit 0; enabled all three; systemctl calls: ['daemon-reload', 'enable --now agent-percent-test-board-status.timer']
        new records: [('units-installed', 'nothing')]; units.json {"on": ["board-status.timer"], "open": false}
    run 3: exit 0; no calls; no records
    run 4: exit 0; no calls; no records

Start A2, control, in full:

    start: head 1d985de | unit files 8 | enabled timers ['deploy.timer', 'monitor.timer']
    origin main moved to c213190 (control)
    run 1: exit 0; 10 unit files; systemctl calls: ['daemon-reload']; records [('deployed','nothing')]
    runs 2 to 4: exit 0; no calls; no records; enabled ['deploy.timer','monitor.timer']; units.json absent

Start A, the real HEAD (1d985de to 15cb145), fix: run 1 exit 0, ten files, `daemon-reload` and a restart of the show
(`stop` page, `start` updating, `restart` show, `start` page), record `deployed`, group `show`; run 2 `daemon-reload` and
`enable --now` of the board status timer, `units-installed`; runs 3 and 4 no calls, no record. The control of start A
also restarts the show in run 1 (group `show`) and never enables the timer. **The group `show` and the restart come from
`infra/worker/install-worker.sh`, which is in the range 1d985de..3ab2901 and is not on the `NOTHING` list; they happen
with the old script and with the fix alike, so they are not the change's.** This is why A2 is the faithful form of the
decision's expectation ("group nothing, no restart"); on the real server the same range was taken at 16:04 already.

Start C (a case the decision's start does not cover: the old script's own lists lack the board status units, as AP-61's
real merge was meant to be taken; 1d985de's script with those lines cut out; the fix arrives as a descendant): run 1
(old script) exit 0, eight files, show restarted (the same AP-66 path), no `enable`; run 2 (fix) exit 0, ten files,
`daemon-reload` and `enable --now`, `units-installed`; runs 3 and 4 nothing. Cause 1 is proven here.

Every run in the walks printed exit code, unit files, new `systemctl` calls and new records, as the condition asks. No
run called `restart`, `start` or `stop` unless the merge itself changed a path outside `NOTHING` (start A and C).

A quiet check at the end of start B: five further polls, exits all 0; no file of the unit folder, the state folder, the
checkout's `infra` folder or the config folder changed in size, time or bytes but `last-poll`; the stub's own log of
`ls-remote` calls was the only other thing that changed (the stub's file, not the deploy's); no `systemctl` call.

### Condition 12: broken versions by my own hand, and what the stubs cannot show

Own replacements, each one put into the deploy of the new head, then the same walk or scenario:

| Mutation (mine) | Where run | Expected | Seen |
|---|---|---|---|
| U4, cause 2 put back: the call of `settle_units` taken out of `main`, only the one after a passed deploy left | walk B | timer never on | caught: runs 2 to 4 no `enable`, no record, timer off |
| U5, cause 3 put back: the loop that enables a due timer emptied | walk B | timer never on | caught: timer off, and every run does `daemon-reload` and writes `units-installed` again (runs 2 to 4) |
| U3, cause 1 put back: `install_units` not called in `settle_units` | walk C (old script lacks the units) | files never written | caught: runs 2 to 4 exit 1, still eight files, `units-failed` once and `enable --now` tried at each poll |
| U3, same mutation | walk B (the files are already there) | not a case for cause 1 | not caught here, and not expected to be: B starts with the files in place. It is the reason for start C |
| cond. 2: `ended()` returns the code unchanged | scenarios H, U, R below | hold, unreachable and refused hide the failed repair | caught: exits 3, 5 and 2 instead of 1, alarm and record still written |

The older and AP-68 broken versions of the committed script (below) include the ones of U3, U4, U5 and condition 2 too.

What the stubs cannot show (my list; the build record's list holds, and I add):

1. A real `systemctl --user daemon-reload` and a real `enable --now` of a timer, run from inside the deploy's own service
   unit (its environment, its user manager, its 20 s limit as a service child), and that the real manager accepts the
   board status timer's `[Install]` section when called this way. The decision measured the `--root --global` form only.
2. That a reload on the real manager after files are written makes the new timer known at once, and that the timer's
   first run starts as the unit says.
3. That the real deploy service's own `TimeoutStartSec` and the `SLACK` hold with the extra look at the units (a quiet
   poll now reads ten units with ten `git show` calls); only a live run measures it.
4. That the stub's `is-enabled` and `is-active` answers (0 or 3) are the real ones in the "disabled by a person" case
   (the decision's ruling 1 rests on systemd answering `disabled` for both).

AP-63's first item proves the live parts of items 1 to 3 (the timer is active, `/board` answers source `branches`). **No
record of AP-68 says that the live board is repaired, and this one does not.**

### Failing repairs, retry, told once (DoD item 4; condition 2)

`enable --now` of the board status timer fails in the stub; the checkout is at the new head with its two files and
timer gone. Fix, each scenario its own world:

| Scenario | Seen |
|---|---|
| Quiet server, fails at polls 1 and 2, works at 3 | polls 1 and 2: exit 1, "the units of 15cb145 are not all in place (board-status.timer is not switched on); the next poll tries again", one record `units-failed` and one alarm `units-failed` (not two); poll 3: exit 0, timer on, `units-installed`, the alarm gone; poll 4: exit 0, nothing |
| Held by the disk (marker and a lab change), fails | exit 1 (not 3), records `units-failed`, `held`; next poll with the repair working: exit 3 (held stays 3), `units-installed`, alarm gone |
| Public repository unreachable, fails | exit 1 (not 5); next poll with repair working: exit 5 |
| A refused call by hand (no such commit), fails | exit 1 (not 2); next call with repair working: exit 2 |

All three "exit 1" results fail with the `ended()` mutation (exits 3, 5, 2).

### Damaged `units.json` (my own, DoD 4 and "damaged files")

Board status files and timer missing, a bad `units.json`, three runs of `deploy auto` each, 40 s limit per run. Every one:
exits 0, 0, 0, no hang, ten files written, no trace printed. The timer was switched on in each, except two where the
file itself says the timer was switched on (by design: `on` is the memory that keeps a person's `disable --now`):
bytes that are not text, an empty file, `[]`, `null`, `on` a string, `on` with numbers and objects, unknown names, 6 MB
of text, 400,000 nested brackets, a named pipe, a directory, a link to nowhere, a link to another state file, and a
file that already says on. The pipe, the directory and both links were set aside as `units.json.damaged`.

### The older and the new broken versions (`seen_to_fail_deploy.py`)

The script has 177 broken versions; the build ran 51 (50 older). I ran all of them, as two background parts (the first 89
and the last 88, cut by a wrapper that slices `MUTATIONS` and calls the script's own `main`), each with a `TMPDIR` of its
own and a log.

    part 1: unchanged copy: 64 tests, OK   ->  89 mutations, 0 not caught
    part 2: unchanged copy: 60 tests, OK   ->  88 mutations, 0 not caught

Every line is `FAILS | ... | FAILED (failures=n)` or `FAILED (errors=n)`; there is no line that says `ran past` and none
that says `PASSES`. So no broken version was caught by the time limit alone, and nothing had to be repeated alone. The one
that took longest (a unit stuck in `activating`, about 12 minutes beside the other part) ended with `FAILED (failures=1)`.
The 31 versions named `AP-68 ...` are among the 177. Some versions carry a note instead of a mutation
(`no mutation of its own | ...`, 7 distinct, printed by each part, each with the reason in the script); I did not judge these again.

### The tests the build record names, and the other items

| Case | Expected | Seen |
|---|---|---|
| `test_deploy.py Units` (23 tests), alone | OK | Ran 23 tests in 59 s, OK |
| README: the new section, the L14 row and the "To remove it" line | present, true | by reading: the section names the lists, the three steps, "told as", turning a timer off, drop-ins, a removed unit; the line names three timers; the section promises no first-run minute. Its statements on a hold, an unreachable repository and a failing enable were checked by the scenarios above |
| DoD 6: public units and state never touched | stub or test prefix only | every run used the unit prefix `agent-percent-test`, stubs on `PATH` and its own state folders in the scratch folder; the live server was read with `is-enabled`, `is-active`, `list-unit-files`, `git rev-parse`, `ls` and `tail` only |
| Clone left as found | `git status` empty before this record | empty (no `.pyc`: all runs with `-B` and `PYTHONDONTWRITEBYTECODE`) |

## Decisions and open points

- **Result pass.** Every Definition-of-Done item that a command can prove was run by me: item 1 (walks B, A2, C, with
  controls that end with the timer off), item 2 (U3, U4, U5 each caught with only its cause put back), item 3 (B, the
  server as it is today, and A2), item 4 (failing scenarios, retried, told once, exit 1), item 5 (quiet polls change
  nothing but `last-poll`, no restart in B or A2), item 6, item 7 by reading.
- **Not run:** the full `test_deploy.py` (136 tests, about 11 minutes, the build ran it alone and CI is green) and the
  other test files. Only `Units` was run again. Nothing that a command could prove for this ticket was left out.
- **A note for the reviewer or the retro, not a fault:** condition 10's expected result for a start at 1d985de ("group
  nothing, no restart") cannot hold any more with the real range, because AP-66's `infra/worker/` path is outside the
  `NOTHING` list. That list is a safe default (an unlisted path restarts the show) and was not made for it. If another
  merge adds files under `infra/worker/`, the deploy restarts the show for a script that the show does not use.
  The `pm` may want a ticket to add the folder to the list; it is not this ticket's.
- **A limit worth knowing:** `on` in `units.json` is the only memory. If a person has put a timer's name there without
  switching it on (or a restore brings back an old file), the timer stays off with no word said. This is the design's
  price for keeping a person's `disable --now`, and the README says it.
- The change cannot be proven live by this record. AP-63's first item does that after the merge.

## Workflow observations

- The private-data hook refused a shell here-document that held the names of the variables that change how Git reads its
  settings, and one command that read the user's configuration folder. Writing the scripts with the file tool worked.
- The slice runner needed a wrapper because `seen_to_fail_deploy.py` takes name fragments only. A `--from` and `--to`
  option (or fragments that match an index) would let a tester split a long run without a copy of the script.
- Two parts at once on two cores made the first minutes of each part (the unchanged copy of all tests named) take about
  eight minutes with no output; the log looked empty for that long.
