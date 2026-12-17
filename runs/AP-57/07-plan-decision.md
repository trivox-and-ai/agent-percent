---
ticket: AP-57
stage: plan-decision
role: decider
result: approved-with-conditions
commit: ca0b401b2724b73bf8034a95f2e01d221cf3e6af
model: opus
tokens_out: total 107747
started: 2026-12-17
ended: 2026-12-17
---

## Summary

The addendum `05-plan.md` is approved with seven conditions. Two of its choices are changed:

1. **A pace warning keeps the hold.** The planner left it out. In the code, the monitor computes a pace warning only
   below 85 % used (`judge_disk()`), and there the old rule already kept the hold on it. Dropping it would loosen the
   guard in a case the maintainer was never shown. Keeping it costs nothing in the 85 to 92 % band that request R1 was
   about.
2. **The scratch filter matches exact names, not patterns.** `*-agent-percent` and `-agent-percent-` are refused. They
   match any folder whose path happens to end that way, a clone of this public repository by the other project
   included. Only names derived from the exact checkout paths the project lists for itself count. Otherwise the
   scratch step is taken out.

The image size choice (the last kept size, else 1 GB) is approved. So is the withdrawal of ruling 3 of
`03-plan-decision.md`: this record confirms it, and 03 is not rewritten. While R2 is open, everything in the addendum
may be built, tested and committed. The close and the merge wait, as condition 11 of 03 already says.

## The proposal

`runs/AP-57/05-plan.md` (planner, committed at ca0b401), a delta on `01-plan.md` and on `03-plan-decision.md`, after
the build `04-build.md`. I read these with it: `CLAUDE.md`, `RULES.md` (§3, §4, §7), `docs/workflow.md`,
`.claude/hooks/` (none of them refuses what the conditions ask: no edit of the show's checkout, no read of the private
list, no merge), the ticket `board/in-progress/001-AP-57.md`, `docs/decisions/2026-12-17-disk-hold-ends-at-room-level.md`,
`admin/requests/2026-12-17-disk-hold-end.md` (answered, option (a)), `admin/requests/2026-12-17-disk-room-for-lab-builds.md`
(R2, open), `runs/AP-57/03`, `04`, `10` and `11`, and these code ranges. In `infra/monitor/monitor.py`: `build_need()`,
`CONFIG_SHAPE`, `load_config()`, `disk_level()`, `judge_disk()`, `act_on_disks()`, `write_hold()`, `main_disk()`,
`lab_image_size()`, `room_figures()`, `keep_room()`, `clean()`, `prune_images()`, `scratch_roots()`, `safe()` and
`clean_scratch()`. In `infra/prod-server/deploy`: `room()` and `held()`. Also `infra/monitor/thresholds.toml` and
`docs/monitoring.md` (lines 36 to 66). Nothing was run but reads and one listing of the first-level names under the
user's scratch root (not written here). Compliance looks at the addendum in parallel; I did not see its record.

## Rulings

### 1. A pace warning keeps the hold (the tighter alternative; the planner's choice is overruled)

Today a hold lifts when the main disk's level is `None`, which means below 85 % used **and** no pace warning. Three
facts of the code decide this ruling:

- `judge_disk()` computes the pace only when `disk_level()` is `None`, below the warning level. Between 85 and 92 %
  used, `pace` is always False. Keeping the pace in the rule therefore changes nothing in the band where the disk has
  sat for days, the band R1 was about.
- Below 85 %, a pace warning means the disk is filling fast enough to reach critical within 24 hours. The old rule
  held there. Lifting a hold then admits a lab build (1.5 images) into a disk that is already racing toward critical.
  That is the case the guard exists for.
- The pace cannot make the hold sticky. Its points cover only the last `pace_hours` (6). It needs `used` above the
  oldest point, so once growth stops, or after a drop, it clears by itself within six hours at most.

R1 and the decision put the old rule to the maintainer as "lifts only below the warning level of 85 % used". The pace
was not mentioned. The maintainer approved a level of free space, not the removal of the pace. With the pace kept,
the only state in which the new rule lifts a hold that the old rule kept is: not critical, free at or above need plus
margin, no pace warning. That is exactly option (a). Every other state is equal or tighter. Dropping the pace would
loosen beyond (a), and that is the maintainer's call (`RULES.md` §4), not ours.

### 2. The warning level no longer ends a hold on its own: approved

That is the decision's text, and the room target is the stricter level whenever it is higher. The planner rightly did
not offer "either level ends it".

### 3. The image size for the end of a hold is the last kept one, else 1 GB: approved

- No lab image is built while the hold stands, so the kept size cannot grow stale in that time.
- The monitor's lift is not the last gate. The deploy's `held()` asks `allows-build` and then computes the need again
  with the image size it measures itself (`room()`, 1 GB when there is no image). A lift that understates the image
  can therefore never admit a build without room. At worst it understates the margin for one round.
- One `docker image inspect` per 15 minutes during a hold would be harmless, but it would add a daemon call to a path
  that has to work when the disk is full. It buys nothing that the deploy's own check does not already give.

Condition 3 states this in the record, so the reasoning can be checked.

### 4. The scratch-folder name filter: patterns are not proof; exact names from the project's own checkouts are

The agent tool names each first-level folder under `/tmp/claude-{uid}` after the session's working directory, with
the separators replaced by `-`. The question is whether a name proves the folder is this project's, when another
project may run as the same user.

- **A suffix or substring pattern does not.** `*-agent-percent` matches any working directory whose last part is
  `agent-percent`, wherever it lies. `-agent-percent-` matches any path that contains those words. This repository is
  public, so the other project may well hold a clone of it under its own directory. Its sessions there would match,
  and their scratch would be removed. A pattern proves that a string ends a certain way, not who owns the folder.
- **An exact name derived from a path that the project itself names is proof of the same strength as the image
  label.** The label `agent-percent.project=1` is a string the project puts on what it builds. A checkout path in the
  project's own levels file is a place the project puts its work. The match is equality of the whole first-level
  name with the name derived from such a path. If the derivation rule is wrong or incomplete, nothing matches and
  the step skips. The mapping fails closed, which is a tightening.
- **The fallback stays.** If the builder cannot pin the derivation down with a test against the tool's observed
  naming, or finds that the project's sessions start outside the listed checkouts, the scratch step is taken out at
  critical, as the cache step was, and the record says which.

`parts.checkouts` (`~/work/agent-percent*`) is a glob for read-only measurement. It must not be reused for deletion.

### 5. Withdrawing ruling 3 of `03-plan-decision.md`: right, and confirmed here

Ruling 3 allowed the whole unused build cache to be pruned at the room level. It rested on "it is the user's own data".
After it, the maintainer directed that clean-up stays within this project, and the `pm` rewrote the DoD item to match
(`runs/AP-53/10-pm.md`): what cannot be told apart from the other project's is left alone, and no unfiltered prune of
the shared daemon is used. The cache carries no label. A decider's ruling does not outrank the maintainer's direction,
so ruling 3 falls. It is superseded by this record, not edited in 03. The build had already followed the direction.
The cache is pruned by no step, and AP-40's aged-cache prune at critical is also gone. That is a tightening, endorsed
here. Images are pruned only by the project's label. The cache prune comes back only if the maintainer answers R2 with
option (b). Then it needs a new plan addendum and a new decision: ruling 3 does not revive by itself. Condition 1 of
03 (`show start` skips an unneeded build) stays built and tested. Its reason is now "a cache loss costs no outage".
Ruling 5 of 03 is superseded by the answer to R1 and by ruling 1 above.

### 6. What may be built now, while R2 is open

- **Now:** Delta 1 and Delta 2 under the conditions below, with their tests, the `seen_to_fail.py` rows, the
  documents, `STATUS.md`, and a commit on the branch. The compliance look at the change, the review and the tester's
  light cases may run on that commit. Measurement 2 may be taken once 24 hours have passed since measurement 1.
- **Not now:** the close and the merge. The merge completes the close (`docs/workflow.md`). DoD item 2 (the margin
  measured and lasting) and item 5 (`held()` reports no hold) cannot be met before R2 is answered, and condition 11 of
  03 holds. Step 3 (the one-off `make-room`) and step 6 (the live deploy) stay heavy and keep their order from 03.
  Step 3 will free about nothing. It is still run, for the record's after-figures, once this change is live.
- On today's disk, the new hold-end level (about 5.6 to 5.7 GB free) is above the free space (4.4 GB). The rule makes
  the end of a hold reachable, but R2 is what provides the room. The record says so, as the addendum already plans.

## Conditions

1. **The hold ends only when all of these hold in the same round:** the main disk has a finding this round; the
   finding is not critical; it carries no pace warning (ruling 1); and `room_regained(state)` is True.
   `room_regained` fails closed on any error, as planned. It also judges its own `statvfs` reading with
   `disk_level()` and returns False when that reading is critical, so two readings a moment apart cannot disagree in
   the lifting direction. The critical test stays first and stands on its own. *(tester)*
2. **Seen to fail, case by case.** The plan's cases M, N, O, P and Q, plus:
   - **S:** held; below 85 % used, free at or above the target, and a pace warning → still held. Then the pace clears
     → lifted. Broken version: the pace ignored in the lift.
   - **T:** held; no `disk:main` finding this round (its probe fails), while `room_regained`'s own reading succeeds
     above the target → still held. Broken version: a lift without the finding.

   `test_at_critical_builds_are_refused_until_below_warning` is rewritten, not deleted. Every case gets a row in
   `infra/monitor/seen_to_fail.py` under AP-57. The unchanged copy passes first, then each broken copy fails its named
   case. The `Room` cases and AP-40's remaining `Hold` cases keep passing. *(tester)*
3. **The image size is the last kept size, else `IMAGE_UNKNOWN`, with no daemon call during a hold** (ruling 3). The
   build record names the deploy's `held()` as the second gate, which measures the image itself, and names the deploy
   test that shows `held()` still refuses when the monitor allows a build but free space is below the need for the
   measured image. If no such test exists, one is added and seen to fail. *(tester)*
4. **The scratch step selects only by exact name** (ruling 4):
   - A new level, `scratch_checkouts` in `[cleanup]`, lists the project's own checkout paths exactly, with `~`
     expanded at run time. `load_config()` refuses a missing key, a non-list, and any entry with `*`, `?` or `[`.
     An empty list means the step removes nothing, never "everything".
   - A first-level folder under a scratch root is a candidate only if its whole name equals the name derived from one
     listed path that exists as a folder. Every other entry at that level, the agent tool's own files and folders
     included, is skipped and counted.
   - The owner, mode, device, link and age checks of AP-40 stay as they are.
   - **Case R:** old folders named like `-x-other-project`, `-x-other-agent-percent` and `-x-work-agent-percent-fork`
     are all kept; an old folder whose name equals the derived name is removed; a fresh one with that name is kept.
   - Broken versions, each seen to fail: the filter removed; a suffix or substring match in place of equality; a
     wildcard accepted by `load_config()`.
   - No folder name, derived name or path is printed to a record, `cleanup.log` or any output. The levels file holds
     `~`-paths only.
   - The fallback of ruling 4, if taken, removes the step at critical. Its test then shows that no scratch folder is
     removed at all.

   *(tester)*
5. **Documents and propagation:**
   - As the addendum plans, plus the scratch row of `docs/monitoring.md`'s levels table (line 37, "cleans up old
     scratch") and the scratch clean-up text in `infra/monitor/README.md`, both saying "this project's own, by exact
     folder name".
   - The hold-end text says that a pace warning also keeps the hold.
   - The build record notes that ruling 3 of 03 is withdrawn by this record. Earlier records and the decision are not
     rewritten.
   - The `thresholds.toml` comment for `scratch_checkouts` gives its reason in one line.
6. **Nothing heavy, nothing live.** The builder runs no prune, no build, no show and no container. It touches neither
   the show's checkout, service, timers or results nor the container daemon, and uses only read-only daemon listings.
   Records, tests and logs carry no host name, home path or user number. Commands are written with `~` and `$(id -u)`.
   *(tester: the committed diff and records)*
7. **Order with R2** (ruling 6). Build, test and commit now. No close and no merge until R2 is answered, measurement 2
   is in the record, and DoD items 1, 2 and 5 are met or the `pm` has rewritten them. Conditions 1, 2, 4, 5 and 11 of
   03 stand. Condition 3 of 03 stands with "no cache freed", as the addendum says.

Conditions for the tester: 1, 2, 3, 4 and 6.

## For compliance (what the decider would want checked)

- The new `scratch_checkouts` value is a `~`-path and nothing more: no expanded home path, no user number.
- The derived scratch names never reach a record, a log, a push or the brief.
- The brief's new hold line is fixed words with no probe text.

## For the coordinator

- AP-52's ticket has no `blocked_by`. If its plan changes `services/runner/lab/`, the `pm` weighs blocking it on AP-57
  as AP-55 is. A lab merge into today's 59 MB margin under the old need could itself set off a critical.
- If R2 stays open long, the `pm` may weigh splitting the hold-end rule and the scratch filter into a ticket that can
  merge on its own. That is a board choice, not part of this decision.

## What would make me revisit this

- The agent tool changes how it names scratch folders, or the project's sessions are found to start in folders that
  are not listed. Then the fallback (no scratch step) applies.
- A hold is seen to persist more than six hours after growth stopped. That would mean the pace works differently than
  ruling 1 reads it, and ruling 1 is looked at again.
- The maintainer answers R2 with (b). Then a new addendum and a new decision cover the cache prune, with condition 1
  of 03 live first.
