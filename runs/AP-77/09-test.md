---
ticket: AP-77
stage: test
role: tester
result: pass
commit: 61b9b9849c97ba1fcdd7de19f7d746a4b1ec619d
model: sonnet
tokens_out: total 178674
started: 2026-12-23
ended: 2026-12-23
---

## Summary

All five items hold: 38 cases, 36 as expected. The two that failed are checks of the live suite (H1) outside this
change: a race in AP-24's step 7 (inferred from the journal, not reproduced) and AP-74's known leftovers. H1 itself
exits 1, and its leftover count is 7, not the six that condition 9 names (note 1).

## What was done

Read the ticket, `git diff base...HEAD` without `runs/`, `runs/AP-77/01`, `04`, `06`, `07`, `runs/AP-47/01-plan.md` and
`03-plan-decision.md`. No earlier test record of this ticket; the review records were not read. The cases were written
before any was run. My scripts use the committed test `World` (throw-away origin and checkout, stand-ins for
`systemctl` and `docker`) as the stage only; the assertions are mine. The old script is taken from `base`, and each poll
is a fresh process. Everything ran in my clone or copies of it. No shell command set the home folder.

**Heavy slot.** Held, as the caller said. At 09:39 UTC another agent's `test_pool.py` was running; at 09:43 none was.
H1 started at 09:43:19 UTC, load 2.37 3.30 3.71, once, and ended before 09:56 UTC. No other suite ran beside it.
Nothing was installed live; no live unit, results or markers folder was written.

**After H1** I removed the two test board-status units that my own run had left (AP-74's known leftover): disabled the
test timer, deleted both unit files, reloaded the user manager. Afterwards no `agent-percent-t24-*` unit file or loaded
unit exists, and the three live timers are still listed.

## Evidence

CI: the prompt names pull request 85 and no conclusion; I did not query it.

| # | Case | Expected | Happened |
|---|---|---|---|
| A1 | Item 1: base script takes the merge, then four polls | first poll deploys `nothing`; next installs both files, one `enable`; then quiet | as expected: `daemon-reload`, `enable --now` of the test timer, `units-installed`; polls 3 and 4 made no call; no restart |
| A2 | The same merge with the two units out of the lists | no devstate file, no `enable` | as expected |
| A3 | Person runs `disable --now`; polls; merges change the timer, then the service | stays off | stays off; one `enable` in all. Those merges restart the show, as item 2 says they must |
| A4 | Person's `disable --now`, then `deploy install` | observed | `install` switches the devstate timer on again, as it does the other three (note 2) |
| A5 | Five polls at once, `enable` slowed by 4 s | one install | one `enable`, one `units-installed`; four runs ended "busy" |
| A6 | `enable` hangs | bounded, `units-failed`, repaired later | with the limit set to 2 s: ended after 2.3 s, `units-failed`, no restart; next poll `units-installed` |
| A7 | `units.json` binary, empty, a list, wrong types, odd characters, 5 MB, 200000 brackets, a folder; after a person's disable | no crash; switched on once more (the documented rule) | all eight: exit 0, no traceback, one more `enable`, next poll quiet |
| A8 | Folder, full folder, FIFO, dangling link, link to an outside file where the unit goes | unit restored, outside file untouched, no wait | all five: restored within 0.5 s, outside untouched |
| A9 | Both unit files empty in the commit | nothing installed or switched on | as expected |
| A10 | `systemd-analyze --user verify` on the live render; then with a bad `Nice=` and `OnUnitActiveSec=` | good is silent, bad is named | exit 0 and no message; both bad lines named |
| B1 | Item 2: `changed()` on the real diff `base..HEAD` (23 paths) | `nothing` | `('nothing', False, False)` |
| B2 | One comment line added to the timer; the service; `serve.py`; `tools/devstate.py` | `show`, `show`, `page`, `nothing` | as expected |
| C1 | Items 3 and 5: test and live renders of all units | only page and exporter name a markers folder, the same one; a live render none, also with the variable set in the deploy's environment | as expected |
| C2 | Live render of the ten old units, old script against new | identical, so the live install adds two files and rewrites none | identical; only the two devstate units are new |
| C3 | Test state path with space, either quote, percent, newline, carriage return, backslash | refused | refused for both units, all seven |
| C4 | Unit names in every test render | no live name | none |
| C5 | The rendered `ExecStart` and environment of the test exporter, then of the test page; `/dev-state` asked | the page serves the exporter's file; results unchanged | served file equals the exporter's; nothing named `dev-state` in results; `results-check` exit 0 |
| C5n | The same with the line taken out of the page unit | not served | `state` is null |
| C5r | `results-check` on a `dev-state.json` that changed between before and after | exit 1 | `changed: dev-state.json`, exit 1. My first form of this case added a new file only, which the check allows; that was my case's error |
| C6 | Export with no settings (README: the page says not known) | `unknown` | `unknown`, "The state of development is not known right now." |
| M1 | Broken: service out of `UNIT_FILES`; timer out of `TIMERS`; timer in `BY_HAND`; every poll enables | the committed test fails | 4 of 4 caught; unchanged copy passes |
| M2 | Broken: own-paths test with a comment line's path added and `nothing` still expected | fails | caught |
| M3 | Broken: each devstate name out of `ROLES`, the timer out of the disable list, the service out of the stop list, no test markers line for the exporter | fails, one at a time | 5 of 5 caught |
| M4 | Broken: page markers line missing; page line in a live render | fails | 2 of 2 caught |
| C10 | The suite's exporter step on stubbed answers: good, failed run, never ran, empty, restarted, timer off, no file | only good passes | as expected (0, 1, 1, 2, 1, 1, 2 failed checks) |
| D1 | Item 4: the four documents say timer, drop-in nobody prints, stop command | all three in all four | all twelve present; read in the diff as well |
| D2 | The same search on `base` | fails | drop-in and stop command absent in all four |
| D3 | Stale sentences ("AP-47 installs", "not yet installed", the file under results) | none outside tests | none; the two hits in `tools/tests/` are a broken version and an assertion that it is absent |
| D4 | `check_private.py files` and `commits base..HEAD`; `board.py validate` | exit 0 | exit 0 (the private list is empty, so names are not checked); 83 tickets valid |
| D5 | Added lines of the diff and H1's output searched for home paths, the host name and drop-in settings with values | none | none. The account name matches only as a common word of the repository; no path form |
| E1 | Mode of the live drop-in, `stat` only, never opened | 600 | 600, regular file |
| E2 | Live unit files named devstate, before the merge | none | none |
| H1a | Live suite, step 3b | test exporter ran by its timer, `success`, own folder, timer on, nothing in results | all six PASS (`Result=success ExecMainStatus=0 NRestarts=0`) |
| H1b | Steps 5 and 6 with the test timer on | each `results_check` `ok` | show deploy `"results_check": "ok"`, page deploy `"results_check": "ok"`; timer on, nothing in results, at both |
| H1c | Step 7, the monitor restarts a hung page | PASS | **FAIL** "without it: the monitor restarted the show and the page came back" (note 3) |
| H1d | Step 13, leftovers | AP-74's six | **FAIL** "no leftover": 2 unit files and 2 loaded units (board-status), 3 labelled images, 0 else: 7 (note 1) |
| H1e | All other steps, live show and lab before and after | PASS, unchanged | 56 PASS and the 2 FAIL above; live unit and lab unchanged; no call named the public lab; suite exit 1 |
| H1f | Test units listed after H1 | no devstate unit | only the board-status service and timer; no devstate unit |

### Conditions that name the tester

From `runs/AP-47/03-plan-decision.md`, the latest plan decision that binds this ticket:

| Condition | Covered |
|---|---|
| 2 (drop-in, never printed) | E1; the content was not read. A known state on `/dev-state` needs the live install, which comes after the merge |
| 8 (the instruments stay put) | not run: it concerns AP-47's evidence scripts, which do not exist yet |
| 9 (live suite H1) | H1a to H1f, with note 1 on the count |
| 10 (no output carries a drop-in value) | D5 |
| 11 (what AP-47's checkers repeat) | not run for this ticket: the live timer is not installed before the merge (E2) |

`runs/AP-77/04-decision.md`, conditions 3, 4 and 6 (the two `results_check ok` lines): C1, C5, H1a, H1b.

## Decisions and open points

1. **The leftover count.** The third labelled image is `agent-percent-lab-tst52:latest`, created 2026-12-22 10:40 UTC,
   a day before this run; the suite counts every image with the lab's label. The other two are the live lab's `latest`
   and `previous`. So this run left exactly AP-74's two units and no new thing, and no devstate unit. Condition 9 says
   "equal in count and names", which by the letter is 6 and was 7. The image was left in place: it is not mine.
2. **`deploy install` switches a stopped exporter on again** (A4). This is how `install` treats every timer, and the
   polls keep a person's stop, which is what item 1 asks. But the README says "to stop it for good" and, a few
   paragraphs above, "Run it again after any change to `~/show.env`" without saying that this undoes the stop. One
   sentence would close it. Not counted as a failure.
3. **Step 7 is a race in the suite, by the evidence I have.** `remedy()` is not touched by this branch. The test
   monitor's log says it restarted the show at 09:49. In the test units' journal the new page answered at 09:49:10.4,
   the show's oneshot finished at 09:49:11.5, and step 8 was already deploying by 09:49:15.3. The check leaves its loop
   on the first "page" answer and then reads `ActiveEnterTimestampMonotonic`, which still holds the old value while the
   unit is activating; a poll in that second fails. The hung page was replaced (PASS). Not reproduced: the slot was for
   one run. It deserves a bug ticket.
4. Not shown, and not claimed by this ticket: the live install (H0) and a fresh `/dev-state` from the installed timer
   (AP-47).
5. `python3 tools/check_private.py files` after writing this record: exit 0, with the empty-list warning.

## Workflow observations

- The live suite's margin at the disk check was 0.12 GB; a little more use of the disk would have held the run.
- Two failures that are not the ticket's make H1's exit code useless as a signal; AP-74's fix and the step 7 wait would
  restore it.
