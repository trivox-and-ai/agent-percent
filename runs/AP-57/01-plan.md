---
ticket: AP-57
stage: plan
role: planner
result: done
commit: 4180397a740918260bb30cc5ae81447ba8059919
model: opus
tokens_out: total 105112
started: 2026-12-17
ended: 2026-12-17
---

## Summary

The disk has **4404 MB free and a lab build needs 4368 MB**: 36 MB of margin (2026-12-17T14:03:30Z). The deploy is
not held today, but one more lab build or a few hundred MB written by anyone on the disk holds it. Of the 40 GB disk,
the project's user holds 3.7 GB; the rest is the system and the other project, which this Task does not touch.

The room is there to take: **1.6 GB of build cache, none of it in use**, rebuildable by definition. The monitor (AP-40)
already knows how to prune it, but only at disk critical (3 GB free), which is *below* the deploy's need. Between the
two levels nothing acts, and nothing warns. The plan closes that gap:

1. one level, **room for a lab build**, in `thresholds.toml`, read by both the deploy's `held()` and the monitor;
2. the monitor cleans the user's rebuildable data when free space falls below *need + margin*, once a minute on its
   existing timer, and the deploy asks for the same clean-up once before it would hold;
3. an alarm of its own (push, page line, request) when the clean-up cannot reach the margin, at least 1 GB before
   a hold;
4. `deploy room`, a read-only command that prints `held()`'s figures and answer, for the record and the last DoD item.

No new timer and no new unit: everything rides on the monitor's timer, which AP-46 installs and AP-23 already owns.

Read for this plan: `CLAUDE.md`, `RULES.md` (§3, §4, §6 and the heavy-slot rule), `docs/workflow.md`, the ticket,
`runs/AP-46/07-plan-decision.md` ruling 3, `runs/AP-46/04-plan.md` (disk budget), `held()`, `image()`, `build()` and
`critical_free_gb()` in `infra/prod-server/deploy`, `infra/monitor/monitor.py` (levels, `act_on_disks`, `clean`, the
prunes, alarms, `allows-build`), `thresholds.toml`, `docs/monitoring.md`, `infra/monitor/README.md`, the decision on
heavy and light work, and the shape of `runs/AP-53/01-plan.md`. Nothing was deleted, built or started.

## Measurement 1 (before the work), 2026-12-17

All read-only, as the project's user. The container commands go to the user's own rootless daemon through the socket
the monitor uses (`DOCKER_HOST=unix://$XDG_RUNTIME_DIR/docker.sock`, the same path `Probes.socket()` builds); the
deploy gets the same value from the user's environment file, which was not opened.

| What | Value | Command |
|---|---|---|
| Time | 2026-12-17T14:03:30Z | `date -u` |
| Home filesystem | 39956 MB total, **4404 MB free**, 88.98 % used | `python3 -c` with `os.statvfs(~)`, `f_bavail * f_frsize`, decimal MB as in `held()` |
| Same, as `df` | 38106 MiB, 4201 MiB available, 89 % | `df -B1M --output=size,used,avail,pcent ~` |
| Critical level of `held()` | 3000 MB (`critical_free_gb = 3`) | `thresholds.toml`, `critical_free_gb()` |
| Critical level of the monitor | 3196 MB: 92 % of 39956 MB is the stricter of its two rules | `disk_level()` |
| Lab image | 912278977 bytes (912 MB), built 29 hours earlier | `docker image inspect --format '{{.Size}}' agent-percent-lab` |
| **Build need, as `held()` computes it** | 3000 + 1.5 × 912 = **4368 MB** | `held()`: `critical_free_gb() * 10**9 + HEADROOM * size` |
| **Margin** | **36 MB** | free − need |
| Images | 2, 914 MB, 2 MB reclaimable (`debian` base, its layers shared) | `docker system df` |
| Containers | 1 running (the live lab), 8 kB | `docker system df`, `docker ps -a` |
| Volumes | none | `docker system df` |
| **Build cache** | **37 entries, 1629 MB, 1599 MB reclaimable, 0 in use**; last used 21 h to 2 days ago | `docker system df`, `docker system df -v` |
| Daemon data | 2207 MB: content blobs 460 MB, snapshots 1745 MB (image, container layer and cache share snapshots) | `du -x -B1M -d3 ~/.local/share/docker` |
| Home folder, whole | 3738 MB | `du -x -B1M -d1 ~` |
| `~/.local/share/docker` | 2208 MB | same |
| `~/.local/share/claude/versions` | 902 MB: three versions of the agent tool of about 300 MB each; one is not run by any process | `du`, `/proc/*/exe` of the user's processes |
| `~/.claude` | 274 MB (233 MB session transcripts) | `du` |
| `~/show` (the live show's checkout) | 163 MB, 152 MB of it `services/runner` (results and films) | `du` |
| `~/work` (development clones) | 91 MB | `du` |
| `~/.cache`, `~/.npm` | 4 MB, 1 MB | `du` |
| `/tmp` (tmpfs, not the deploy's disk) | 1385 MiB free of 1908 | `df` |

**A unit slip in the earlier records.** `runs/AP-46/04-plan.md` and `STATUS.md` give "4217 MB free". That figure is
`df -B1M`, which counts MiB: 4217 MiB is 4422 MB, above the 4368 MB `held()` needs, so the deploy was not held then
either. `held()` counts decimal bytes. The build corrects `STATUS.md` and writes every figure of this ticket in decimal
MB from `statvfs`.

**Earlier dated readings** (from records, `df -h`, 0.1 GiB steps, so only a rough guide): 4.8 GiB on 2026-12-15
17:27 UTC (`runs/AP-40/01-plan.md`), 4.8 GiB on 2026-12-16 07:23 (`runs/AP-40/08-plan-decision.md`), 4.7 GiB on
2026-12-16 about 08:57 (`runs/AP-40/19-deploy.md`), then a lab build about 29 h before this reading, then 4404 MB now.
They suggest that the disk hardly moves between builds and that **a lab build costs 0.6 to 0.9 GB** (image plus cache).
They are not good enough for the DoD's growth figure; that comes from two measurements in decimal MB (below).

## Why it fills, and why nothing acts

- `build()` tags the current image `:previous` before each lab build. After the build the disk holds two lab images and
  the new build cache; the image that was `:previous` before becomes dangling.
- The monitor prunes dangling images and the build cache older than a day, but only at **critical** (below 3196 MB
  free here). `held()` holds at **4368 MB**. Between the two, 1.2 GB wide, nothing frees room and no alarm is raised.
  The monitor's 85 % warning has been open since before AP-46 (89 % today), so it cannot carry this news.
- `held()` uses only `critical_free_gb` (3000 MB). The monitor also counts 92 % used, which is 3196 MB on this disk. A
  build admitted by `held()` with free space between need and need + 196 MB can push the disk below the monitor's
  critical. A critical hold lasts **until the disk is below 85 % used** (about 5994 MB free), which this disk may never
  reach: one admitted build could then hold every later lab build.

## The plan

### 1. One level for the room a lab build needs (`infra/monitor/thresholds.toml`)

Under `[filesystems.main]`, beside `critical_free_gb`:

```toml
build_headroom_images = 1.5   # a lab build needs free space above the critical level plus this many lab images (AP-24)
build_room_margin_gb = 1      # the monitor frees room, and warns, while free space is below that need plus this margin
```

`HEADROOM` in `deploy` is removed; `deploy` reads `build_headroom_images` as it reads `critical_free_gb` (fallback 1.5,
the current value). **The need becomes** `critical + build_headroom_images × image`, where `critical` is the
**stricter of the monitor's two rules**: `max(critical_free_gb, total × (100 − critical_percent) / 100)`. That is a
tightening (4368 → 4564 MB today, all figures measured): `held()` no longer admits a build that makes the monitor go
critical. One function computes the need, in `monitor.py` (`build_need(config, statvfs, image_bytes)`), and `deploy`
imports it from the monitor of its own checkout, as it already runs `monitor.py allows-build`. A missing or unreadable
monitor stays a hold, as today.

The margin of 1 GB is one lab build's cost (0.6 to 0.9 GB, above) with some room. The build replaces it by the measured
cost of a build if the deploy records show more, and writes why.

### 2. The clean-up runs by itself (`infra/monitor/monitor.py`)

In each round (the existing one-minute timer), after the disk is judged:

- **Cheap check first.** `statvfs` only. The lab image size is read with `docker image inspect` only when free space
  is below `critical + build_headroom_images × last known size + margin` (the last size kept in the state file), and at
  most every `every_minutes` (15). An unknown size counts as 1 GB, as `held()` does.
- **Below need + margin, and not critical:** run the existing `clean()` steps with the target *need + margin*
  instead of *critical + cleanup margin*, then one more step that only this level uses:
  1. dangling images (`image prune --force`, never `-a`): this takes the lab image that a build displaced from `:previous`;
  2. build cache older than `build_cache_age` (24 h);
  3. the user's old scratch folders (as today, `/tmp`, not this disk: it does nothing here and stays for `/tmp`);
  4. **new:** the whole build cache that is not in use (`builder prune --force`, no filter). Rebuildable; a lab build
     after it takes longer and fetches packages again. It runs only when 1 to 3 did not reach the target.
  Only on the user's own rootless daemon with its data on this disk (`own_daemon()`, unchanged). Never volumes, never
  `system prune`, never a tagged image, never a container, never a film or any file of the show's results.
- **Not while a lab build runs.** The round skips the room clean-up while the deploy's `updating` marker exists (the
  monitor already reads it for the page) or the deploy's lock is held. A prune never races a build.
- What was removed is logged as today: a kind, a count, bytes freed, no path (`cleanup.log`).

**At the deploy, once:** when `held()` would hold for room (not for a monitor hold), `deploy` runs `monitor.py
make-room` (new command: the same clean-up, its exit code says whether the target was reached) and asks `held()`
again. A second answer of "too little room" holds as today. This catches a disk that filled between two rounds.

### 3. The alarm before a hold

A new kind, `room` ("room for a lab build"), next to `disk`:

- **warning** when, after the clean-up, free space is still below *need + margin*. Free is then still above the need,
  so the alarm comes up to 1 GB **before** `held()` holds. It goes where every alarm goes: the session brief, the page
  line, the push (fixed words: title "Agent% room for a lab build: warning", body "{n} MB above the need, HH:MM UTC")
  and the request outbox for a person (`human: true`: the project has nothing more of its own to free).
- **critical** when free is below the need: the deploy holds lab builds now. Same channels.
- **cleared** when free is back above need + margin.
- Public line: "little room for a lab build: the project frees its own caches", and with `human`, "; a person is asked
  to look". No figure on the page, as for every other alarm.

The request text the outbox writes (fixed words plus numbers; filed by `monitor.py file-requests` as today) is the
"For the maintainer" text below, with the measured numbers filled in.

### 4. `deploy room` (read-only)

Prints, in decimal MB, the free space, the critical level and which rule set it, the lab image size, the headroom, the
need, the margin, the monitor's `allows-build` answer, and the line `held()` would print, or `no hold`. Exit 0 for no
hold, 3 for a hold, as the deploy's own codes. It changes nothing, takes no lock, starts nothing. It is the command
the DoD's last item runs "with the measured figures".

### 5. The build's steps on the server

| # | Step | Heavy? |
|---|---|---|
| 1 | Measurement 1 again at the start: the commands of the table above, the time, `deploy room` from the branch | light |
| 2 | Code and tests (below), all with fake probes and the existing `World` of `test_deploy.py`; mutations by the committed `seen_to_fail` scripts | light |
| 3 | **One clean-up now**, by hand with the new command: `monitor.py make-room` from the branch, against the user's daemon. Before and after: `df`, `statvfs`, `docker system df`. The record lists what went, with sizes. Expected: about 1.2 to 1.6 GB freed (cache snapshots shared with the image stay) | **sequenced: no image build may run.** It starts no container and builds nothing, but a prune during AP-46's step 1 would turn that cache-hit build into a full one. Run it only after the coordinator confirms that no build is running and AP-46's step 1 is done; the simplest way is to give this one step the heavy slot for a minute |
| 4 | `deploy room` after step 3 (the DoD's last item) | light |
| 5 | Measurement 2, at least 24 h after measurement 1, and the growth per day (below) | light |
| 6 | After merge, the deploy carries the new monitor and `deploy` to the show's checkout (a page-and-tools deploy, no lab build, so not held). The record takes the monitor's first `room` reading and `deploy room` from the show's checkout | deploying is heavy, but it is the rolling release's own deploy, not a step of this build |

Optional, for the decider: remove the agent tool's oldest version folder (about 313 MB) if no process runs it. It is
the user's, unused and re-downloadable, but the tool's own updater manages that folder. The plan does **not** automate
it and recommends it only if step 3 falls short of the margin.

Nothing else of the user's qualifies: the show's results and films (152 MB) are public content; the session
transcripts (233 MB) are not rebuildable; the clones and the state folders are small and in use.

### 6. Growth per day, and how long the margin lasts

The DoD needs two dated measurements. The build takes them so:

- **Measurement 1** is this plan's (2026-12-17T14:03:30Z, 4404 MB) or the build's step 1, whichever the build prefers;
  step 3's clean-up then splits the series, so the build takes its own measurement 1 **right after step 3** and
  measurement 2 **at least 24 h later**, with no lab build between (the deploy's records say whether one ran: the
  `image_mb` and `free_mb` fields).
- If AP-46 has installed the monitor by then, the minute readings in its state folder give the same figure over a
  longer span; the record states the first and last reading used.
- Growth per day = (free at 1 − free at 2) / days. Days the margin lasts = (free at 2 − need) / growth. If the
  growth is zero or negative, the record says so and gives instead the number of lab builds the margin takes
  without a clean-up (margin / measured cost of a build), since the clean-up restores the room after each build.

The build may not wait 24 h in one session: it records measurement 2 in its build record if the time has passed,
or the test stage takes it, and the ticket does not close without it.

## How each part is seen to fail

Every check below is first run against a broken version, applied by the committed `seen_to_fail.py` (monitor) or
`seen_to_fail_deploy.py` (deploy), and seen to fail.

| # | Check | Broken version it must catch |
|---|---|---|
| A | `held()` with free = need − 1 MB holds; need + 1 MB does not; need uses the monitor's stricter critical (percent rule on a 40 GB fake) | `held()` back to `critical_free_gb` only; headroom read as 1.0 |
| B | `deploy` and the monitor give the same need for the same fake disk and image | `deploy` keeps its own constant |
| C | Monitor round, free below need + margin, not critical: dangling images pruned first, aged cache next, whole cache last, and it stops once the target is reached | the room level never triggers; the whole-cache step runs first; it runs on with the target met |
| D | Free above need + margin: no prune, no `docker image inspect` more often than every 15 minutes | the image is inspected each minute |
| E | `updating` marker or deploy lock present: no prune | the guard removed |
| F | A daemon that is not the user's rootless one, or its data on another disk: nothing pruned, the step counted as skipped | `own_daemon()` bypassed |
| G | Never `-a`, never volumes, never `system prune`: every argument list sent to the fake daemon is checked | `image prune -a` |
| H | Clean-up short of the target: a `room` warning with push, page line and request; below need: `room` critical; back above: cleared, one message each way | the alarm removed; it fires only at the hold |
| I | Push and page texts are fixed words and one number (the existing message tests, extended to the new kind) | a probe's text in the body |
| J | `deploy` that would hold for room runs `make-room` once and then deploys when room was made; holds when it was not; never calls it for a monitor hold | the second `held()` call removed; `make-room` called in a loop |
| K | `deploy room` changes nothing: state folder, lock and records identical before and after, exit 0 or 3 | it writes `held.json` |
| L | On the server, light: `monitor.py room` (or `make-room --dry`) with a temporary copy of `thresholds.toml` whose margin is 100 GB reports "short" and exits 1; with the real file it reports the real margin. `deploy room` with a temporary config whose headroom is 100 images says held | proves the live level reads the file, without a full disk |

The existing `test_monitor.py`, `test_deploy.py` and both `seen_to_fail` scripts keep passing. Nothing in the tests
starts a container, the show, a browser or a build.

## Documents the build also touches

`docs/monitoring.md` (the levels table: a row for the room, and the clean-up steps), `infra/monitor/README.md`
(`make-room`, `room`), `infra/prod-server/README.md` (`deploy room`, the need now from `thresholds.toml`), the comments
of `thresholds.toml`, `STATUS.md` (the MiB slip in line 65, the new level, the measured margin) and the `deploy` and
`monitor.py` docstrings. A grep for `HEADROOM`, `4368` and `4217` across `STATUS.md`, `docs/`, `board/`, `infra/` and
the service READMEs, every hit updated or named as history (records are not rewritten).

## What stays for AP-23

Nothing new to install: no new timer, unit or file outside the repository. AP-23 already takes over the monitor's
timer (AP-46 F2); the room level and its clean-up come with it. The build adds one line to AP-23's ticket text only
if the decider wants it said: "the monitor's timer is what keeps room for a lab build (AP-57)".

## What this does not do

- It does not touch the other project's files, containers or services, or the system's data. On this disk they hold
  about 32 GB; the margin comes only from the project's user.
- It does not delete a film, a result, a run record or any published thing.
- It does not lower `critical_free_gb`, `critical_percent`, the headroom or the rule that a critical hold lasts until
  85 %: each would loosen a guard (`RULES.md` §4).
- It does not change how a lab image is built, or the `:previous` image the rollback needs.

## Risks and what would make me revisit this

- **The sticky critical hold.** If the disk ever goes critical, the monitor's hold lasts until 85 % used (about 5994 MB
  free). After the clean-up the disk is expected near 5.6 to 6.0 GB free: close. Point 1's tightening keeps a deploy
  from causing it; a write by the other project can still. If it happens, the `room` and `disk` alarms reach a person,
  and changing the end of the hold is a request (it loosens a gate).
- The clean-up frees less than expected because the cache shares snapshots with the image (the daemon uses the
  containerd store). Step 3 measures it; if the margin is not reached, the request below goes out.
- A full lab build without cache needs more than 1.5 images of room. If the deploy records show it, the headroom is
  raised (a tightening) in a recorded change.

## For the decider (open choices, with the one taken)

- **The need uses the monitor's stricter critical** (4564 MB instead of 4368 MB today). Taken: it is a tightening and
  removes the sticky-hold path. Alternative: keep 3000 MB and accept that a build may set off a critical.
- **Margin 1 GB.** Taken: one measured build's cost with room. Alternative: 0.5 GB, if step 3 frees less.
- **The whole unused build cache is a clean-up step**, only at this level and last. Taken: it is the only large
  rebuildable item; the cost is a slower next lab build.
- **The old agent-tool version** is not removed by default (managed by its own updater).
- **Step 3 is sequenced after AP-46's step 1**, and the plan asks for the heavy slot for that one step though it is not
  on the heavy list.

## For the maintainer (only if step 3 does not reach the margin)

Text for `admin/requests/<date>-disk-room-for-lab-builds.md`, numbers from the build's record:

> **The shared disk cannot keep room for a lab build.** After removing all of the project's rebuildable data (dangling
> images, the whole build cache, old scratch; sizes in `runs/AP-57/<record>`), the disk has <free> MB free. A lab build
> needs <need> MB (the monitor's critical level plus 1.5 lab images) and the margin is 1000 MB, so <missing> MB are
> missing. The project's user holds about 3.7 GB of the 40 GB disk; the rest is the system and the other project.
> Until this is answered, every merge that changes `services/runner/lab/` is held by the deploy, and with it every
> later merge (`runs/AP-46/07-plan-decision.md`, ruling 3). Options: (a) the other project frees space on this disk or
> moves out (no cost to this project); (b) the disk is enlarged (money); (c) lab builds move to the build PC of
> `admin/requests/2026-12-16-forge-build-pc.md`; (d) the margin or the headroom is lowered (loosens a guard). Nothing
> public was deleted. Recommended: (a), else (c).

## Blockers

None for the plan. No money, account, licence or rule change. The build's step 3 waits for AP-46's step 1 and needs
the coordinator's word that no image build is running; step 6 needs the monitor installed by AP-46.
