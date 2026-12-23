---
ticket: AP-77
stage: test
role: tester
result: pass
commit: a62e64a956c866c84ed66f3d4eab982a4d009467
model: sonnet
tokens_out: total 119272
started: 2026-12-23
ended: 2026-12-23
---

## Summary

All five items hold: 30 cases, 30 as expected. The live deploy suite (H1) was **not run in this pass** (no heavy slot).
Its part of items 3 and 5 rests on record 09's run at `61b9b98`; since then only two README lines changed outside
`board/` and `runs/`.

## What was done

Read the ticket, `git diff base...HEAD` without `runs/`, record 09, `04-decision.md`, the build record `07`, the
relevant parts of `runs/AP-47/01-plan.md`, and `03-plan-decision.md`. The review records were not opened. No earlier
test record says `fail`. The cases were written before any was run. My script uses the committed test `World`
(throw-away origin and checkout, stand-ins for `systemctl` and `docker`) as the stage only; the assertions are mine,
the old script comes from `base`, and everything ran in a copy of my clone, one process at a time at `nice -n 10`.
No heavy slot: no container, browser, show or unit was started, and `test_deploy_live.py` was not run (its functions
were called with every `systemctl` and `run` replaced). The page in P1 and P2 was `serve.py` on a free loopback port
with the stand-in `docker` first on the path, stopped afterwards. No shell command set the home folder.

## Evidence

CI: the prompt names pull request 85 and no conclusion; I did not query it.

| # | Case | Expected | Happened |
|---|---|---|---|
| I1 | Item 1: base script, then the merge of this `deploy`, four polls | first deploys `nothing`; second installs both files, one `enable`; then quiet | as expected: `units-installed`, group `nothing`, one `enable`, no restart, start or stop |
| I2 | The same merge without the two list entries | nothing of the exporter installed | no devstate unit, no `enable` |
| I3 | Person runs `disable --now`; polls; a merge changes timer and service | stays off | off and inactive, one `enable` in all; that merge is group `show`, as item 2 says |
| I4 | New README sentence: exporter and deploy timer stopped, then `deploy install`; then disable again | both on again; then off stays | as stated: both on after `install`; off after three polls |
| I5 | `deploy install` twice | second changes nothing | both: units unchanged, no `daemon-reload` |
| I6 | Five polls at once, `enable` slowed by 4 s | one install | one `enable`, one `units-installed`, four exits "busy" (4), no traceback |
| I7 | `enable` fails once | `units-failed`, repaired at the next poll | as expected, no restart |
| I8 | `units.json` binary, empty, a list, 5 MB, 200000 brackets, odd characters, a folder; after a person's stop | no crash; switched on once more (documented) | all seven: exit 0, no traceback, one more `enable`, next poll quiet, under 2 s |
| I9 | Folder, FIFO, dangling link, link to an outside file where the service goes | unit restored, outside file untouched, no wait | all four, under 1 s |
| I10 | Both unit files empty in the commit | nothing installed or switched on | as expected |
| N1 | Item 2: `changed()` on the real `base..HEAD` diff (26 paths) | `nothing` | `('nothing', False, False)` |
| N2 | A comment line added to the timer; to the service | `show` | `show` for both, units changed |
| N3 | Paths with space, newline and accents under `services/runner/`; an unknown top file; a diff over the cap | more, never less | `show` for all three |
| T1 | Items 3 and 5: test render of all units | only page and exporter carry a markers folder, the same; no live unit name | as expected |
| T2 | Live render with `AGENT_PERCENT_DEV_STATE` set in the environment; old units against `base` | no markers line; ten units identical, two new | as expected |
| T3 | Test state path with space, either quote, percent, newline, carriage return, backslash | refused | refused for both units, all seven |
| T4 | Item 3: the suite's `clean()` with stand-ins | timer disabled, service stopped, both files and drop-in folders gone | as expected |
| T5 | Broken: each name out of `ROLES`, the timer out of the disable list, the service out of the stop list | T4 fails | all four fail T4 |
| T6 | The suite's exporter step on stubbed answers: good, failed, never ran, empty, restarted, timer off, no file, file in the results | only good passes | failed checks 0, 1, 1, 2, 1, 1, 2, 1 |
| T7 | `systemd-analyze --user verify` on the units with the checkout put in; then with a bad `Nice=` and timer value | good silent, bad named | exit 0, silent; both bad lines named (exit still 0) |
| D1 | Item 4: the four documents say timer, drop-in nobody prints, stop command | all three in all four | all present; the README's drop-in wording read by eye |
| D2 | The same search on `base` | fails | all absent in all four |
| D3 | Stale sentences ("AP-47 installs", "not yet installed", the file under the results) | none | none outside tests and broken versions; see notes 2 and 3 |
| D4 | `check_private.py files`, `commits base..HEAD`; `board.py validate`; AP-82 done, AP-47 blocked by AP-77 | exit 0; consistent | exit 0 (the private list is empty, so names are not checked); 83 tickets valid; consistent |
| P1 | Item 5: the rendered test exporter run twice, then the rendered test page's `/dev-state`; `results-check` around it | served file equals the exporter's; results unchanged | as expected; state `unknown` without settings; check exit 0; nothing named `dev-state` in the results |
| P2 | The same with the markers line out of the page unit | not served | `state` is null |
| P3 | `results-check` on a `dev-state.json` rewritten in the results | exit 1 | `changed: dev-state.json`, exit 1 |
| P4 | H1's run, without repeating it: code identity and the test units' journal (read-only) | same code; the test exporter's runs ended well | diff `61b9b98..HEAD` outside `board/`, `runs/`: two lines of `infra/prod-server/README.md`. Journal: 34 starts, 34 finishes, 0 failed, 09:43 to 09:55 UTC |
| E1 | Mode of the live drop-in, not opened | 600 | 600, regular file |
| E2 | `list-unit-files` of the live devstate units and of the suite's `t24` prefix (read-only) | none before the merge; no leftover devstate unit | none of either; no `t24` unit loaded |

P4 is evidence about record 09's run, not a run of the suite by me. Record 09 quotes both `results_check ok` lines and
step 3b's six passes; I did not see that output myself (the journal shows only that the unit ran).

### Conditions that name the tester

AP-77 has no plan decision of its own; `runs/AP-47/03-plan-decision.md` binds it. `runs/AP-77/04-decision.md` defines
the tester's mark but gives the tester no step in any of its conditions 1 to 6.

| Condition | Covered |
|---|---|
| 8 (the instruments stay put) | not run: it concerns AP-47's evidence scripts, which do not exist yet |
| 10 (no output carries a drop-in value) | the drop-in was never opened; my outputs and this record hold only its mode; D4 |
| 11 (item 5 and the timer's state, read-only) | not run: both need the installed timer, which arrives only by this merge (E2). It is AP-47's check |

Conditions 2 and 9 name the coordinator: E1, E2 and P4 look at their results.

## Decisions and open points

1. **The result relies on an earlier run for H1.** Items 3 and 5 name the live suite. It ran once, at `61b9b98`, with
   the code identical to this commit. If a test record must hold its own live run, this one does not.
2. `agent-percent-devstate.service`'s comment speaks of "the two settings below"; the READMEs name three (the page's
   host name too). The stale-comment item in `STATUS.md` names only the other half sentence of that comment. Changing
   the file restarts the show, so it could join that item. Not counted: comment only.
3. `STATUS.md`, `tools/README.md` and `docs/monitoring.md` say the stop command stops the exporter "for good" without
   the new caveat that `deploy install` undoes it. The infra README, which they point to or sit beside, says it.
4. Record 09's notes on H1's two failures outside this change (step 7's wait, the leftover count of 7 against
   condition 9's six) were not looked at again.
5. Not shown, and not claimed by this ticket: the live install and a fresh `/dev-state` from the installed timer
   (AP-47).
6. `python3 tools/check_private.py files` after writing this record: exit 0, with the empty-list warning.

## Workflow observations

- A change of two README lines after H1 sends the ticket through test again with no heavy slot. The process could say
  whether a heavy run carries over when the files it exercises are byte-identical.
