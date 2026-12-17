---
ticket: AP-57
stage: build
role: developer
result: done
commit:
model: sonnet
tokens_out: total not recorded
started: 2026-12-17
ended: 2026-12-17
---

## Summary

All the code, tests and documents are built; nothing was pruned, built or started on the server, and the live show's
checkout, service, timers, container and results were not touched. The measured part of the Definition of Done that
needs the heavy slot (steps 3 and 6, measurement 2) is left for later and listed below.

**A direction came in during the build** (the maintainer, through the coordinator): the clean-up must touch only what is
provably this project's, because the user's container daemon may also hold the other project's images, cache and
files. The build follows it, and it changes the answer of the plan:

- images are pruned only with `--filter label=agent-percent.project=1` (the label every image of the project's own builds
  carries), never without it, never `-a`;
- the **build cache is not pruned by any step**, at the room level or at disk critical: it has no label and cannot be
  told from the other project's. This takes out the plan's whole-cache step and AP-40's older "cache older than a day"
  step (a tightening; recorded here for the retro);
- scratch folders stay as AP-40 had them, and the room level does not use them (it is `/tmp`, another disk);
- a test puts a look-alike dangling image of the other project in the fake daemon and sees that no prune takes it.

**What the project alone can free is therefore about nothing today** (measurement below), so the margin is short by about
1.1 GB and request `admin/requests/2026-12-17-disk-room-for-lab-builds.md` (R2) is filed with the numbers.

## What was built

| Part | Where |
|---|---|
| Condition 1: `show start` skips `docker build` when the image's `agent-percent.lab-tree` label equals the lab tree of HEAD (not `none`); tests with a fake `docker` and a throw-away repository; four mutations | `services/runner/show`, `test_show.py`, `seen_to_fail_show.py` |
| One function for the need, failing closed: `build_need(config, total, image_bytes)`; the deploy loads the monitor of its own checkout as a module (no bytecode written) and calls it; any error is a hold with its own words ("could not be worked out") | `infra/monitor/monitor.py`, `infra/prod-server/deploy` (`room()`, `held()`) |
| Levels `build_headroom_images` (1.5) and `build_room_margin_gb` (1) with reasons; `HEADROOM` removed; need uses the stricter critical level | `infra/monitor/thresholds.toml` |
| Clean-up under the deploy's lock, held for the whole clean-up, taken without waiting; skipped and counted when a deploy holds it; no deploy folder means no deploy; the folder is found by the deploy's own rule (`deploy_state_folder`, a test keeps the two equal); `make-room --locked` is called by the deploy while it holds the lock, and writes no state file | `monitor.py` (`deploy_lock`, `keep_room`, `make_room`) |
| The `room` alarm: push (fixed words, one number), page line, brief, request outbox (`human: true`), `describe()`, `public_line()`, `action()`, state shape; one request per condition with "seen again" | `monitor.py` |
| `deploy room` (read-only, exit 0/3) and `monitor.py room` | `deploy`, `monitor.py` |
| Deploy bound: `MAKE_ROOM_SECONDS` 420 in `WORST_CASE`, unit 4200 to 4620 s; monitor unit 300 to 600 s (a round that cleans up for room runs one image look and up to three prunes, now one) | `agent-percent-deploy.service`, `agent-percent-monitor.service` |
| Documents: `docs/monitoring.md`, `infra/monitor/README.md`, `infra/prod-server/README.md`, `services/runner/README.md`, `STATUS.md` (the MiB slip corrected), AP-23's ticket gets its line | see the commit |

## Measurement 1 (before the work), 2026-12-17T14:18Z

Read only, as the project's user, against the user's own daemon (`DOCKER_HOST=unix:///run/user/$(id -u)/docker.sock`).
Decimal MB, as `held()` counts. The output holds sizes and kinds only.

| What | Value | Command |
|---|---|---|
| Free space of the disk the deploy builds on | 4427 MB of 39956 MB | `python3 -c` with `os.statvfs` of the home folder, `f_bavail * f_frsize` |
| Lab image | 912279084 bytes | `docker image inspect --format '{{.Size}}' agent-percent-lab` |
| Critical level | 3196 MB, the percentage rule (92 % used) beats the absolute 3000 MB | `monitor.py room` |
| Need under the old rule | 3000 + 1.5 x 912 = 4368 MB: margin +59 MB | the old `held()` |
| **Need under the new rule** | 3196 + 1368 = **4565 MB**: free is **138 MB below it** | `python3 infra/monitor/monitor.py room`, `python3 infra/prod-server/deploy room` |
| Need plus margin (target of the clean-up) | 5565 MB: short by **1138 MB** | same |
| Images | 2 (the lab image and an untagged base layer of 119 MB); 1.984 MB reclaimable | `docker system df`, `docker image ls -a` |
| Dangling images with the project's label | **0** | `docker image ls --filter dangling=true --filter label=agent-percent.project=1` |
| Build cache | 37 entries, 1629 MB, 1599 MB reclaimable, none in use; no label or project field on an entry | `docker system df`, `docker system df -v` |

The earlier "4217 MB free" of the records and `STATUS.md` was `df -B1M` (MiB); it is corrected in `STATUS.md`. Earlier
records are not rewritten.

**What the project alone can free:** 0 MB of images today (no dangling image of its own), and the 1599 MB of cache is
not provably its own, so it is not pruned. The margin is short by 1138 MB. Worst case after the first lab deploy (two
lab images stay for good, `:previous` and the new one): free after the clean-up, minus the lab image less the shared
base, is lower again; the figure comes from AP-55's first lab deploy (condition 3: its record takes free space before and
after its build and the size of `:previous`).

## Checks, each seen to fail

Every check has its broken version applied by a committed script, the exact text asserted to occur once, the copy
unchanged first passing the tests named, then the broken copy failing them.

- `python3 infra/monitor/seen_to_fail.py AP-57` (monitor): 28 rows, 0 not caught (the rows are in the script: need ignores the percentage rule, headroom read as one image,
  default for a missing level, room level never cleans, image looked at every round, lock not checked / not taken /
  let go early, `make-room` takes the lock again, the flag not passed on, the lock folder differs, `make-room` writes
  state, `room` prunes, the daemon not checked, **prune without the project's label**, `image prune -a`, **the build cache
  pruned again**, no alarm, alarm only at the hold, no person asked, critical disk closes the alarm, a probe's text in
  the push body, no public line, `describe()` without the kind, state shape, levels file value, image unknown, unit
  time).
- `python3 infra/prod-server/seen_to_fail_deploy.py AP-57` (deploy): 14 rows (the old fixed level, headroom one image,
  percentage rule ignored, the deploy's own need, an unworkable need lets the build go, the second `held()` removed, the
  clean-up asked three times, asked for a monitor hold, `--locked` not said, `deploy room` writes a record, always no
  hold, the monitor not taking the lock, another lock folder, the unit's time).
- `python3 services/runner/seen_to_fail_show.py`: 4 rows (always builds, any label skips, tree `none` skips, a missing
  image skips): all fail as they must.

Quoted failures (from the runs): `FAILS | AP-57 other project: the prune without the project's label |
Room.test_the_other_projects_entries_are_never_removed_not_even_a_look_alike ... | FAILED`, `FAILS | AP-57 other
project: the build cache pruned again | ... | FAILED (failures=1)`, `FAILS | AP-57 cond. 2: the deploy's lock not taken |
Room.test_the_clean_up_holds_the_deploys_lock_until_its_last_prune_ends ... | FAILED (failures=2)`; the unchanged copy
passes first (`unchanged copy: 11 tests, OK` for the deploy's rows). Summary lines: `chosen mutations, 0 not caught` for the
monitor, `14 mutations, 0 not caught` for the deploy, `4 mutations, 0 not caught` for `show`.

The first run of the monitor's rows reported one row as not caught (the `--locked` flag not passed on) and two rows whose
tests did not yet exist (an error for a missing test, not a failure of the code). The tests were written, the three rows
rerun: all fail on their own (`chosen mutations, 0 not caught`). The two rows of AP-40 that named the removed cache
step were rewritten (the aged-cache row removed, the film-deletion row now names the remaining step list) and rerun.

## Tests run (all pass)

| Suite | Result |
|---|---|
| `services/runner/test_show.py` | 166 tests, OK (13 in `Start`, 4 new) |
| `infra/monitor/test_monitor.py` | 98 tests, OK (the new `Room` class has 25; the two replaced AP-40 expectations are named in the commit) |
| `infra/prod-server/test_deploy.py`, `test_checks.py`, `test_readme_commands.py`, `test_show_checkout.py` | 195 tests, OK (the new `Room` class of the deploy has 11) |
| `python3 tools/check_private.py files` | exit 0 (its private list is empty on this server, so names are not checked by it) |

## Left for the heavy slot and for later

None of these ran; none may run before the conditions in brackets.

1. **Step 3, the one-off clean-up** (heavy slot; after AP-46's live steps and after this change is live through the
   rolling release). Run: `python3 infra/prod-server/deploy room` and `python3 infra/monitor/monitor.py room` before;
   `docker system df` and `docker system df -v` (counts and sizes only) before and after;
   `python3 infra/monitor/monitor.py make-room` (without `--locked`, it takes the deploy's lock itself; it prunes only
   dangling images with the project's label); the same `room` commands after. Expected from measurement 1: it frees
   about nothing, and the record says so.
2. **Step 6**, after merge: the monitor's first `room` reading from its state folder (`monitor.py brief`) and `deploy room`
   from the show's checkout, once the rolling release carries this change. Condition 1 (the `show` skip) must be live on
   the show's checkout before any cache prune outside a critical, and none is now coded at all.
3. **Measurement 2**, at least 24 hours after measurement 1 (14:18Z, 4427 MB free): the same two commands, the growth
   per day = (4427 - free at 2) / days, and days the margin lasts = (free at 2 - need) / growth; with no growth the
   number of lab builds the margin takes. Condition 11: the ticket does not close without it. Since the free space is
   already below the need, the honest answer today is "no days: the margin is not there".
4. **R2** is filed (`admin/requests/2026-12-17-disk-room-for-lab-builds.md`); the maintainer's answer decides between the
   other project making room, a word to prune the whole cache, a build computer, or a larger disk. A follow-up Task is
   worth weighing for the `pm`: give the lab's builds a cache of their own (a named builder or a local cache folder
   under the project's own directory), which could then be pruned with certainty.
5. The `pm` adds condition 3's line to AP-55 (the first lab deploy records free space before and after its build and the
   size of `:previous`).

## Decisions and open points

- The need uses the stricter critical (4565 MB now); at disk critical the room alarm stays as it was and the disk alarm
  speaks, so no second request is filed for one cause.
- The monitor never prunes the build cache any more (a tightening of AP-40's step). The retro should say whether to keep
  it so.
- `deploy` and the monitor share the need by import: the deploy loads `monitor.py` from its own checkout; a monitor that
  cannot be loaded or raises is a hold with its own words.
- No home path, host name or user number is in this record or the committed output; commands use `~` and `$(id -u)`.
