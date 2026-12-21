---
ticket: AP-68
stage: plan-decision
role: decider
result: approved-with-conditions
commit: bb6e392e824367e322b974e6bfdc0d63eba3717f
model: opus
tokens_out: total 140162
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Approved, with twelve conditions. The walk through the server's present state is true: I ran it on the repository's real
history, with the script of 1d985de in real child processes (Evidence). The plan's main point is also true. The obvious
fix (switch a timer on when its file was just written) would fail on this server, so the deploy needs a memory of what it
switched on.

Changed here:

- **The masked-unit part is cut** (item 5 of the plan's change, U17). The ticket does not ask for it, and it would let a
  link to `/dev/null` silence a unit with no word said.
- **The state file stays, with two fields instead of three.** `told` goes: the open alarm already says it.
- **27 cases become 20 rows.** What is dropped or folded is named in condition 4; every broken version but two is kept.
- **Two gaps are closed.** "The exit code is 1 in every failing run" is not true of the design as written (condition 2).
  The catch in `switch` can lose a reload (condition 3).

**What the maintainer must do:** nothing.

## The proposal

`runs/AP-68/01-plan.md`, as it is in the working tree. It differs from bb6e392 only in its `tokens_out` line. I read it
with the ticket, `02-compliance-plan.md` (clear), the first paragraph of `.claude/skills/finish/SKILL.md`, the decider
and plan parts of `docs/workflow.md`, `infra/prod-server/deploy`, the parts of `test_deploy.py`,
`seen_to_fail_deploy.py` and `README.md` the plan touches, the deploy and board status units, `ci.yml`, and AP-57's
change to `show`.

## The walk, checked

The server, read only: 1d985de is checked out and its `deploy` is unchanged; eight units are installed; the deploy and
monitor timers are enabled and active; the board status timer is `not-found`; there is no `failed` list and no open alarm.
`origin/main` is still 1d985de.

| The plan's claim | Found |
|---|---|
| Polls before the merge do nothing | true: `deploy` returns at `newest == head()`, before `install_units_needed` |
| Run 1 (old script) writes both files, reloads, enables nothing, group `nothing` | true, on the real difference and not only in a made-up commit |
| Run 2 (new script) sees files in place and a timer never switched on | true; the unit starts a new process from the checkout, so run 2 has the new script |
| Run 3 is quiet | true with a small stand-in for `settle_units` |
| Without the fix nothing happens in runs 2 and 3 | true: the control run ends with ten unit files and no `enable` |

**One path the plan does not name:** another merge may land before the fix. The old script then writes the two files at
that merge, so the fix meets "files in place, timer off" already in its own run 1. The walk still ends well (seen), but
the test has to cover it (condition 5).

The other code claims also hold. An `OSError` from `install_units` inside `switch` leaves the marker and no record, so
the next run restarts the show, and the one after tries again. The same commit by hand goes through `switch_and_check`,
which can put the live commit on the failed list.

## Rulings on the open points

1. **`units.json`: accepted, smaller.** Enabling every known timer at every poll needs no file but undoes a person's
   `disable --now` within five minutes. Nothing systemd keeps tells "never enabled" from "disabled". `on` is needed for
   that. `open` is needed because a failed reload of a unit without a timer would otherwise never be tried again. `told`
   is not needed (condition 1).
2. **`BY_HAND`: accepted.** One constant stops the first run, or a lost `units.json`, from switching on a monitor that
   the maintainer turned off.
3. **"Changes no file" means no file but `last-poll`: accepted.** The time of the poll is existing behaviour (L10) and
   the only sign that the timer lives. The reviewer and tester judge the item so.
4. **A unit that differs is written back at the next poll: accepted.** It reuses `install_units_needed` as it is, and it
   corrects a unit that an old script rendered. Installing only missing files would need a second comparison. The README
   names drop-ins for lasting changes.
5. **Masked units: refused, cut from this ticket.** `systemctl mask` refuses while the unit's file exists (the plan
   measured it), so a mask needs a file removed by hand first. The rule would touch four functions and make a quiet run
   call a masked deploy or monitor unit "in place". Today's behaviour stays: such a link is set aside and the unit
   written again. `disable --now` is the way to turn a timer off, and the README says so.
6. **A removed unit is neither disabled nor deleted: accepted**, README only. Cutting `on` to `TIMERS` when it is written
   stays.
7. **The 503: a comment on AP-57, accepted.** Its branch does skip the build when the image carries the wanted label. The
   comment says "carries a fix for the observed case", not "fixed". If AP-57 is not merged when AP-68 closes, the `pm`
   decides then whether those lines become a Bug of their own.

**Options weighed.** Enable at every poll (smallest, undoes a person's choice). Remove the early return only (repairs the
files, enables nothing, and brings the health check and its rollback into a repair). Run `deploy install` by hand (the
ticket forbids it, and the next timer would fail the same way). The plan's way, trimmed, is the smallest that meets
every item.

## Conditions (numbered; T = for the tester)

1. **`units.json` holds `on` and `open` only.** Whether a failure was already told is read from the open alarms: one of
   kind `units-failed` with this commit. The broken version for U10 removes that check.
2. **A run whose units are not in place at its end exits 1, however it ends.** `ls_remote` raises before the outcome of
   `settle_units` is used, and a hold returns 3; the deploy's unit counts 3 and 5 as success. A failed repair must win
   over held (3) and unreachable (5). Two cases, each with its own broken version. A repair that worked leaves 3 and 5 as
   they are.
3. **The catch in `switch` always reloads.** `install_units` can write some files and then raise, and then its "touched"
   answer is lost. After a caught error `daemon-reload` runs before any restart. U9 makes the *last* unit unwritable and
   asserts the order. The words printed name no error text and no path; U26 plants a path as well as a value.
4. **The cases.**
   - Cut: U17 (ruling 5) and U18 as a case of its own. U1's merge also carries the two `agent-percent-devstate` files,
     and U1 and U2 assert the exact set of installed files and the exact set of enabled timers.
   - Folded, each still its own subtest with its broken version: U10 into U6, U15 into U14, U23 into U4, U22 into the
     hold case of condition 2 (it keeps "called only when nothing is new").
   - U21 is done by adding `units.json` to the loops of `Damaged` and `Shapes`, plus the wrong types of `on`.
   - All others stay. No further cases are asked for beyond conditions 2 and 5.
5. **U2 has a second start:** one unrelated merge is taken by 1d985de's script first, then the fix arrives. The timer is on
   after the run that follows the fix.
6. **Existing tests.** Where the settled world changes an existing test, the build record names the test and the reason.
   No existing assertion is weakened; `Shapes` and `Install` pass as they are, but for `units.json` in the loops.
7. **No unit file changes, and the merge restarts nothing.** `git diff --name-only 1d985de HEAD` lists no `.service`,
   `.timer` or `.socket`, and no path outside the `NOTHING` list of `deploy`. If `main` has moved, the same holds against
   the commit that is live.
8. **The README** also gets the board status timer in its "To remove it" line, which names only two of the three. It
   promises no exact first minute for the board status: `OnBootSec=1min` is long past on a running server, so the first
   run may start at once.
9. **Placing the merge.** Nobody holds the heavy slot, no pause by the maintainer is in force, and the last deploy result
   is not `held`; the finish record states all three with the time. Nobody runs `deploy`, `deploy install` or
   `systemctl enable`, `start` or `daemon-reload` on the live units. If run 2 does not do its work, a Bug is filed.
10. **(T) The walk is proven end to end by the tester's own script, on real history.** Reading the build record or running
    the class `Units` does not count for this. In a scratch folder, with stubs for `systemctl` and `docker` on `PATH` and a
    test unit prefix (`World` of `test_deploy.py` may lend the page and stubs):
    1. make a bare copy of the tester's clone as origin, with `main` at 1d985de;
    2. clone it, mark it `test`, check out 1d985de detached, install its units, then delete the two board status files and
       write no `units.json`; assert eight unit files, and that the stub holds the board status timer as not enabled;
    3. move the origin's `main` to the branch's real HEAD;
    4. run `python3 -B <checkout>/infra/prod-server/deploy auto` four times, each as a **new process**, never by loading
       the module;
    5. after each run, print the exit code, the unit files, the new `systemctl` calls and the new records.

    Expected: run 1 `deployed`, group `nothing`, ten files, a reload, no `enable`; run 2 one `enable --now` of the board
    status timer and one `units-installed`; runs 3 and 4 no `systemctl` call and no record; no `restart`, `start` or `stop`
    in any run. **The control:** the same script with a HEAD whose `deploy` is 1d985de's must end with the timer off.
    Both outputs go into the test record in full.
11. **(T) The start is compared with the server on the day of the test**, read only: the commit checked out, the unit files
    present, `systemctl --user is-enabled` and `is-active` of the three timers. If it differs from step 2 (another merge
    came first), the tester runs the walk from the state found as well.
12. **(T) What the stubs cannot show is said.** The tester lists the claims that rest on the stub (a real `enable --now` and
    `daemon-reload` from inside the deploy's own unit) and points to AP-63's first item, which proves them live. No record
    of AP-68 says that the live board is repaired. The tester also applies the broken versions of U3, U4, U5 and of
    condition 2 by its own hand.

I ran the shape of condition 10 with the permissions a tester has: no hook refused it, and it takes seconds.

## Checked against the finish skill's first paragraph

- One row per case with its own broken version, as exact-text replacements in a committed script that runs with
  `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`: yes, the build adds the last two.
- What the guard stops, does not stop, and what covers the rest: stated. It allows a fixed list.
- Stubs count their failures; the kill is a real one (U20).
- Files read are fed bad bytes and shapes: yes, through condition 4.
- No item needs a deploy; the live proof is already AP-63's first item, word for word enough to be run there.
- No pass rests on an estimate. The 20 s limits are estimates, and a run past them counts as a failure and is tried again.

## Evidence

In a scratch clone outside the repository; real git history, a fake `systemctl`, each
run a new process. "Fix" is a stand-in of a dozen lines (memory of `on`, reload, `enable --now`), written only to
check the walk; it writes no record.

    the fix as main's head, from 1d985de with eight units
    run 1   exit 0   10 units   daemon-reload                                     deployed, group nothing
    run 2   exit 0   10 units   daemon-reload, enable --now board-status.timer    -
    run 3   exit 0   10 units   no call                                           -

    control: the branch with 1d985de's deploy
    run 1   exit 0   10 units   daemon-reload                                     deployed, group nothing
    run 2   exit 0   10 units   no call                                           -
    run 3   exit 0   10 units   no call                                           -

- In made-up commits: AP-61's merge from 10c8a4a's script leaves no unit after three polls (the plan's Evidence A). An
  unrelated merge first, then the fix, ends with the timer switched on in the run after the fix.
- `systemctl --root=<scratch> --global enable` accepts the board status timer and links it under `timers.target.wants`,
  so its `[Install]` part works.

## What would make me revisit

- The live state differs from the start of the walk at merge time in a way condition 11 does not cover.
- The real `enable --now` or `daemon-reload` fails or passes 20 s in run 2 (AP-63 would show it).
- A person turns a timer off and it comes back, or a ticket needs a unit removed by a merge.
