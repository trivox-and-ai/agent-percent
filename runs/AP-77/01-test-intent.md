---
ticket: AP-77
stage: test-intent
role: tester
result: done
commit: f38ad1f
model: sonnet
tokens_out: total 41461
started: 2026-12-22
ended: 2026-12-22
---

## Summary

For each of the four Definition-of-Done items: what must be proven, the kind of proof, a broken version that must be
seen to fail, and what the build must expose. Three items are proven offline. One part of item 3, the live suite's
assertion, is a heavy step (H1) that the coordinator places. Item 4 is proven by reading, plus one mechanical check.
Nothing is built; no command was run beyond reading.

## What was done

Read AP-77, `runs/AP-47/01-plan.md` (C1 to C4, C6, "How the install reaches the live server", "Leftovers"),
`03-plan-decision.md` (conditions 1, 2, 4, 9, 10) and `04-pm.md`, and the current `deploy` lists, `changed()`,
`render()`, `test_deploy.py` case names and `test_deploy_live.py` `clean()`/`ROLES`.

## Evidence

Intent, per item. "Broken version" means a committed `seen_to_fail` script that follows the skill: exact text, asserted
once, `python3 -B`, base ref `base`. Without it the check does not count.

| # | Must be proven | Kind | Broken version that must fail | Build must expose |
|---|---|---|---|---|
| 1a | Both devstate units are in `UNIT_FILES` with the right paths. The timer is in `TIMERS` and not in `BY_HAND`. `NOT_YET_INSTALLED` is `{}` (and keeps its comment). | Offline unit test (extends the AP-61 static case: twelve unit files, four timers, every unit file of the folders installed, every timer enabled) | Lists without the two units; timer put into `BY_HAND`; one devstate entry left in `NOT_YET_INSTALLED`. Each must fail a named test. | The lists as module constants that the test imports. |
| 1b | Replay of the old script: base commit taken first by the script before this change, then a merge that adds the units. The next poll writes both files, runs `daemon-reload`, switches the timer on once, records `units-installed`, and nothing restarts. | Offline replay in the style of the U3 case (fake systemctl, fixed state folder), asserting the `systemctl` call list, the two files' content, `units.json` and the record's word | Same replay against lists lacking the units: no file, no `enable`, no `units-installed`. | The fake `systemctl` call log; the record read back from the state folder. |
| 1c | A timer a person turned off afterwards stays off. After `disable --now` by hand, a second poll, then a third poll with a changed unit file, never run `enable` again (`units.json` remembers the first switch-on). Also a lost `units.json` does not switch it on again, if the plan's C3 makes it so; state the chosen behaviour and test it. | Offline, same harness | A `settle_units` that enables on every poll, or the timer in `BY_HAND` whose lost-state rule differs; the test must name which. | The count of `enable` calls for the devstate timer: exactly 1 in the first poll, 0 afterwards. |
| 1d | Run twice: the same poll twice records `units-installed` once and writes nothing the second time. | Offline, same harness | Not applicable (idempotence); seen to fail by removing the "already installed" comparison. | Same call log. |
| 2a | This change's own diff gives `nothing` from `changed()`. | Offline test over a real temporary git repository: the base tree and the change's tree (the actual diff of the branch, not a hand-made list; also a fixed list as a second case), calling `changed()`. Expect group `nothing`; `units` true is allowed and expected. | One comment line added to `agent-percent-devstate.timer` and committed in the temporary repository must give `show`. The test asserts this in the same file, so that the check is seen to fail inside the suite and not only in a script. | `changed(before, target)` unchanged in signature. Note: a build that edits any file outside the `nothing` prefixes (for example `services/`) would turn the group to `page` or `show`; the test must fail then. |
| 3a | For test settings the rendered devstate service carries `Environment=AGENT_PERCENT_DEV_STATE=<test state folder>/dev`; a live render (`settings.live_paths()` true) does not. Also the test-renamed names: `render()`'s unit-name regex must cover `devstate`, or a test copy would name the live unit. | Offline: render the unit text for test and for live settings and compare the lines; the test copy's `Unit=`-less timer starts only its own service | Remove the `Environment` line for test settings (test fails); add it for live (test fails); leave `devstate` out of the name regex (a test copy names a live unit). | `render()` output; the names the test copy gets. |
| 3b | The live deploy suite asserts that its test copy of the exporter ran once with result `success`, and its clean-up disables, stops and removes both devstate test units and the drop-in folder. | Two proofs. Offline: a test that reads `test_deploy_live.py`'s `ROLES` and `clean()` and asserts that both `devstate.service` and `devstate.timer` are named (disable for the timer, stop, unlink, `.d` folder). Live: the suite itself (heavy step H1, condition 9), run by the coordinator, then a read-only `list-unit-files` of the test prefix showing no devstate unit and leftovers equal to AP-74's six as in `runs/AP-52/11-build.md`. | Offline: remove `devstate.service` from `ROLES`, then `devstate.timer`, one at a time; each must fail. Live: a test copy whose environment line points at a folder that cannot be written must make the live assertion fail, if it can be had without a heavy run; otherwise name it as not proven live. | `ROLES` and `clean()` readable by the test without running the suite; the assertion's `systemctl show` fields (`NRestarts`, `Result`, `ExecMainStatus`, run count) named in the suite's output as fixed words. Live suite output must carry no drop-in value (condition 10). |
| 3c | The test copy never takes the live exporter's lock nor reads the live markers. | Offline: the rendered text names no live path; with `AGENT_PERCENT_DEV_STATE` set to a scratch folder, `tools/devstate.py` run once touches only that folder. | Render without the line: the test must show the live folder named. | Same as 3a. |
| 4 | `infra/prod-server/README.md`, `docs/monitoring.md`, `tools/README.md` and `STATUS.md` say that the exporter runs as a timer, that its settings live in a drop-in that nobody prints, and how to stop it for good (`systemctl --user disable --now agent-percent-devstate.timer`, kept off by `units.json`). | By reading, plus mechanical checks: grep each of the four files for the three statements; `test_readme_commands.py` for any command shown; `python3 tools/check_private.py files`; no drop-in value or path of the live drop-in in any file. Stale lines ("not yet installed", "AP-47 installs") must be gone (grep the term across `STATUS.md`, `docs/`, `board/`, service READMEs, rule 7). | Delete the stop-for-good sentence in one file; the grep must name that file. | Fixed wording the grep can find (the unit name and the word "drop-in"). |

Cases for wrong or odd input that the build's tests must include (offline, same harness):

- A unit file of the commit missing or unreadable while the lists name it: `units-failed`, no timer switched on, the
  old units kept (as U24 does for a failed commit).
- A damaged or foreign-shaped installed devstate unit or `units.json`: written again or set aside as the other units
  are (cases at lines 2058 and 2211 cover other units; the devstate pair needs one row).
- The unit folder not writable: `units-failed`, no crash (U8, U9 pattern).
- The same poll twice, and two polls in parallel under the lock: one install.
- A timer turned off by hand, then a merge that edits the timer file: file rewritten, timer stays off.
- Test settings with a state folder holding a space or quote: `Refused`, as for the other test lines.

Conditions of the plan decision that name the tester or bind the test:

| Condition | Covered by |
|---|---|
| 1 (the Task's four items) | rows 1 to 4 above |
| 2 (drop-in, written by the coordinator, never printed) | not testable offline; the step-2 tester checks only `stat -c %a` of the literal path and a known state on `/dev-state`; marked as outside the ticket's folder |
| 4 (placing the merge, H0) | the coordinator's; the step-2 tester has no check beyond reading the record after the merge |
| 9 (live suite H1) | row 3b; only with the heavy slot said free |
| 10 (no output carries a drop-in value) | every test prints fixed words; the step-2 tester greps the committed files and the suite's output for the kinds of value the drop-in holds |
| 8 (instruments stay put, seen_to_fail committed) | one `seen_to_fail` script for rows 1 to 3 |

Not provable before the merge, and therefore not claimed for this Task: that the installed timer on the live server
produces a fresh `/dev-state` answer (AP-47's measurement). The Task's own live evidence is the live suite's test copy
(row 3b) only.

## Decisions and open points

- AP-57's open branch also changes `deploy`. The build follows AP-57's merge or takes its text into account; the tests
  for the lists must be written against the merged text, and the AP-61 static case's counts (twelve and four) must be
  recomputed then.
- The test copy's unit-name regex in `render()` lists show, page, updating, deploy, monitor, board-status and not
  devstate. The build must add it or the test copy names a live unit; row 3a asserts this.
- If AP-74 merges first and derives `ROLES` from `UNIT_FILES`, row 3b's offline check becomes a check of that
  derivation, as the decision says.
- Whether a lost `units.json` re-enables the timer is not stated in the ticket; the plan's C3 says "kept". The build
  states the rule and row 1c tests it.

## Workflow observations

The ticket's items are word for word from the decision, so no rewording was needed. Item 3's live assertion cannot be
run by a tester without the heavy slot; it needs the coordinator's H1.
