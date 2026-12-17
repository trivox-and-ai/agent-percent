---
ticket: AP-57
stage: plan
role: planner
result: done
commit: 2f2d6a57935327156a3ef995f0ae3808ed6166af
model: opus
tokens_out: total 102476
started: 2026-12-17
ended: 2026-12-17
---

## Summary

An addendum to `01-plan.md` and to the conditions of `03-plan-decision.md`, for the two Definition-of-Done items the
`pm` changed after the build started (`runs/AP-53/10-pm.md`). The build (`04-build.md`, up to f8ffee4) predates them.

1. **New item, the hold-end rule.** A hold of the monitor at disk critical ends when the main disk is not critical
   **and** its free space is at or above the room a lab build needs plus its margin (`build_need()` + margin, the
   level the build already computes). It no longer ends at the warning level. One change in `act_on_disks()`, the
   brief's line, two documents, and three tests, each seen to fail: against the old rule, against a version that
   lifts while critical, and against one that lifts at the need without the margin.
2. **Rewritten item, provably this project's.** The build already took the build cache out of every step and prunes
   images only by the project's label. This addendum withdraws the parts of the plan and of ruling 3 that the build
   overrode. It adds one gap the build left: AP-40's scratch step. That step picks folders under the agent tool's
   scratch root by owner and age only, so on a user shared with the other project it is not provably ours. It gets a
   name filter.

Nothing in this addendum is heavy. Step 3 (the one-off clean-up) and step 6 (the live deploy) stay heavy and are
unchanged. R2 still blocks the measured items and the close. It does not block building or testing the hold-end rule.

Read for this addendum: `CLAUDE.md`, `RULES.md`, the ticket, `runs/AP-57/01-04` and `10-11`, `runs/AP-53/10-pm.md`,
`docs/decisions/2026-12-17-disk-hold-ends-at-room-level.md`, both requests of 2026-12-17, and these parts of the code:
`act_on_disks()`, `write_hold()`, `keep_room()`, `room_figures()`, `build_need()`, `brief()`, `allows_build()`,
`round()`, `prune_images()`, `scratch_roots()` and `clean_scratch()` in `infra/monitor/monitor.py`; the `Hold` and
`Room` tests; `docs/monitoring.md` ("At disk critical"); `infra/monitor/README.md`; `thresholds.toml`.

## Delta 1: the hold ends at the room level, never while critical

### Today's code

`act_on_disks()` sets the hold when a holding filesystem (only `main` has `holds = true`) is critical. It lifts the
hold only when that filesystem's level is `None`, which means below 85 % used with no pace warning: about 6 GB free on
this disk. `brief()` says "held until the disk is below its warning level". `docs/monitoring.md` ("At disk critical",
item 1) says the same. `infra/monitor/README.md` says nothing about the end of a hold.

### The change (`infra/monitor/monitor.py`)

- A helper, `room_regained(state)`. It reads the main disk (`main_disk()`) and computes `room_figures(info, size)`
  with `size` = the last lab image size the room part kept in `state["room"]["image"]`, or `IMAGE_UNKNOWN` (1 GB,
  larger than today's 912 MB image, so the stricter answer). It returns True only when free ≥ target (need + margin).
  Any failure returns False: a disk that cannot be read, or a `build_need()` that raises. **It fails closed: the hold
  stays.**
- In `act_on_disks()`, the `elif` that lifts the hold becomes: no holding filesystem is critical **and**
  `room_regained(state)`. The critical test stays first and on its own, so no figure of the room can lift a hold
  while the disk is critical. That is the decision's "the stricter of the two applies".
- The warning level no longer ends a hold. Below 85 % used but under the room target (possible only if the lab image
  grows past about 1.3 GB on this disk) stays held. That only tightens. A pace warning alone does not keep a hold:
  the decision's rule is about free space and critical only (see "For the decider").
- The image size is not looked up again in this step. During a hold, no lab image is built, so the kept size cannot
  grow stale in the direction that matters. `keep_room()` returns early at critical and leaves it as it was.
- `brief()`: "image builds, pulls and new films are held until the disk has room for a lab build again (need plus
  margin), never while it is critical". The hold marker's text and `allows_build()` stay as they are.
- `thresholds.toml`: the comment on `build_room_margin_gb` gets one more sentence: the same level ends a hold of the
  monitor (`docs/decisions/2026-12-17-disk-hold-ends-at-room-level.md`). The warning and critical levels are not
  touched (a test already reads them from the file).

### Documents

- `docs/monitoring.md`, "At disk critical", item 1: "The hold ends when the disk is below its warning level" is replaced
  by: "The hold ends when the free space is back above the room a lab build needs plus its margin (the `room` level
  below), and never while the disk is critical; the warning and critical levels are unchanged (the decision)." The
  `room` row of the levels table gets "its level also ends a hold at critical".
- `infra/monitor/README.md`, section "Room for a lab build": one sentence with the same rule and the decision's path.
- `STATUS.md`, line 86: "(built in AP-57)" becomes the fact once it is committed. `last_updated` is bumped.
- Propagation (RULES §7): grep `warning level`, `below its warning`, `hold ends`, `hold lifts` across `STATUS.md`,
  `docs/`, `board/`, `infra/` and the service READMEs. Every hit about the hold's end is updated. The alarm clearing at
  the warning level (`docs/monitoring.md` line 45) is a different rule and stays. Records and the decision itself are
  not rewritten.

### How it is seen to fail

The `Hold` test `test_at_critical_builds_are_refused_until_below_warning` encodes the old rule and is rewritten, not
deleted. Each new case is applied to a broken copy by new rows in `infra/monitor/seen_to_fail.py` (ticket key AP-57).
The unchanged copy passes first, then each broken copy fails the case named.

| # | Case (fake disk and image, as the `Room` class sets them) | Broken version it must catch |
|---|---|---|
| M | Critical → held. Free between need + margin and the warning level's free space (on the `Room` class's 38 GB disk with a 1 GB image: need 4540 MB, target 5540 MB, 85 % used = 5700 MB free; e.g. 5620 MB) → **the hold ends**; marker gone; `allows-build` exits 0 | the old rule (`level is None` lifts) |
| N | A `thresholds.toml` copy with `build_headroom_images = 0` and `build_room_margin_gb = 0`, so the target equals the critical level; disk at exactly 92 % used, so free = target and the disk is critical → **still held** | the critical test removed from the lift (it lifts on room alone) |
| O | Free between the need and the target (e.g. 5000 MB) → still held; then above the target → lifted | the lift compares with the need, not need + margin |
| P | Critical, then the main disk cannot be read (statvfs fails) or the levels make `build_need()` raise → still held | `room_regained()` returns True on an error |
| Q | The brief at a hold says "room for a lab build" and not "warning level" | the old brief line |

The `Room` class's own cases, the AP-40 `Hold` cases that still hold (marker comes back, command line refuses), and the
existing mutation rows keep passing.

## Delta 2: only what is provably this project's

### What the build already did (recorded here so the plan matches the code)

- The **build cache is pruned by no step**: not the room level's whole-cache step (plan §2 item 4), not the aged-cache
  step (plan §2 item 2), not AP-40's step at critical. **Ruling 3 of `03-plan-decision.md`, which allowed the
  whole-cache prune, is withdrawn by the rewritten DoD item.** The cache has no label and cannot be told apart from the
  other project's. Check C's "whole cache last" now reads: dangling images with the project's label, then nothing. The
  build's rows "prune without the project's label", "`image prune -a`" and "the build cache pruned again" cover it.
- Images: `image prune --force --filter label=agent-percent.project=1` only. A look-alike dangling image of the other
  project in the fake daemon is never taken (seen to fail).
- Condition 1 (`show start` skips the build when the image carries HEAD's lab tree) stays built and tested. Its reason
  (a cache prune) is gone, but it still saves a full build after any cache loss. Condition 5's heavy-slot step 3 now
  prunes only labelled dangling images.

### The gap: AP-40's scratch step (`clean_scratch`)

`scratch_roots = ["/tmp/claude-{uid}"]` is the agent tool's scratch root for the whole user. Candidates are the
folders two levels down whose newest file is older than a day. They are selected by owner, mode and age, **not by this
project's name**. Every session of the user writes there, the other project's too if it runs as the same user, as the
maintainer's direction assumes for the container daemon. So the step is not provably this project's. It runs only at
critical (the room level does not use it), and on `/tmp`, which is the scratch filesystem, not the deploy's disk.

- Change: a level `scratch_names` in `[cleanup]` of `thresholds.toml`, a list of name patterns for the first level
  below the root. This project's session folders are named after the working directory and end in `-agent-percent` or
  carry `-agent-percent-` (one per clone). A folder whose name matches no pattern is skipped whole and counted as
  skipped. Files and folders of the agent tool itself at that level (not any project's) are skipped too.
  `CONFIG_SHAPE` gains the key, so a missing key is a configuration error, not "everything".
- The record and the log never print a folder name: it contains a home path. `cleanup.log` keeps kinds, counts and
  bytes, as now.
- Case R: an old folder under a root entry that looks like another project's (fake name, e.g. `-x-other-project`) and
  an old one under `-x-agent-percent` → only the second is removed. Broken versions: the name filter removed; a pattern
  `*` in the levels file (the file test). Both seen to fail.
- If the builder finds that the name cannot be relied on (for example, a clone path without the project's name), the
  scratch step is taken out instead, as the cache was. That is a tightening, and the record says which.

## What is heavy

- **Nothing in this addendum.** The code, the tests (fake probes, no daemon, no container) and `seen_to_fail.py`
  (several minutes of CPU, run in the background, not on the heavy list) are light. The builder runs no prune, no
  build, no show and no container, and touches neither the live show's checkout, service, timers or results nor the
  container daemon. The only daemon commands are read-only listings (`docker system df`, `docker image ls`,
  `docker image inspect`), and only if a figure is re-measured.
- **Still heavy, unchanged:** step 3, the one-off `make-room` before and after (heavy slot, after AP-46's live steps
  and after this change is live; it now frees only labelled dangling images, so about nothing). Step 6, the rolling
  release's deploy, which carries the new hold rule to the show's checkout. No new heavy step.

## What stays blocked on R2

`admin/requests/2026-12-17-disk-room-for-lab-builds.md` is open. The disk is 138 MB below the need and 1138 MB below
need + margin (measurement 1), and the project can prove nothing large to be its own. Until it is answered:

- DoD item 2 (free above the need by a measured margin, days it lasts) cannot be met. Measurement 2 can be taken, but
  the honest answer stays "no days".
- DoD item 5 (`held()` reports no hold for a lab-changing target): today it reports a hold.
- DoD item 1's "after" figures are taken, but cannot show the room.
- The ticket's close and AP-55's merge wait (`blocks: AP-55`).
- **The hold-end rule is built and tested now**, but on today's disk it cannot end a hold by itself either. Its level
  (5565 MB) is above the free space (4427 MB). R1 (a) makes the end *reachable*; R2 provides the room it needs. The
  record says so, and the `room` alarm already tells a person.

Not blocked by R2: Delta 1 and Delta 2, their tests and mutations, the documents, and measurement 2.

## Conditions of `03-plan-decision.md`, as they now stand

| # | Now |
|---|---|
| 1 | Built. Its purpose shifts from "before a cache prune" to "a cache loss costs no outage". Still live before step 3 |
| 2 | Built. Unchanged |
| 3 | The worst case is recomputed with no cache freed. R2 is filed (done) |
| 4, 6, 7, 8, 9, 10 | Built. Unchanged. 10 gains the documents of Delta 1 |
| 5 | Step 3 stays in the heavy slot. It now prunes labelled dangling images only |
| 11 | Unchanged: no close without measurement 2 |
| ruling 3 | **Withdrawn**: no cache prune at any level |
| ruling 5 | Superseded by the maintainer's answer to R1 (option a) and Delta 1 |

## For the decider (open choices, with the one taken)

- **A pace warning does not keep a hold.** Taken: the decision names free space and critical only, and keeping pace in
  the rule would make the hold sticky again after a fast fill. Alternative (tighter): the hold also waits for the pace
  warning to clear.
- **The warning level no longer ends a hold on its own.** Taken: the decision replaces it, and the room target is the
  stricter level whenever it is higher. Alternative: either level ends it. That would loosen beyond option (a), so it
  is not offered.
- **The image size for the end of a hold is the last kept one, or 1 GB.** Taken: no lab build runs during a hold.
  Alternative: one `docker image inspect` per round during a hold (a 15-minute pace, as the room part has).
- **Scratch by name, or no scratch step.** Taken: by name, with the fallback above.

## Blockers

None for building this addendum after compliance and the decider look at it. R2 blocks the close, not the build.
