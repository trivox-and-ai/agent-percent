---
ticket: AP-57
stage: plan-decision
role: decider
result: approved-with-conditions
commit: ff4d32bedb27279943a5068f1b225d581b1f0051
model: opus
tokens_out: total 103269
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Approved, with eleven conditions. The plan is right about the gap: today nothing acts between the room `held()` needs
and the monitor's critical level, and nothing warns. It is also right to make one level for both. But it misses one
fact of the code, and that fact changes the order of the work:

**`show start` builds the lab image every time the show starts** (`services/runner/show`, lines 194 to 199). It is
fast today only because the build cache answers every step. The plan prunes the whole unused build cache, and the
cache older than a day, at the new room level. After such a prune, every start of the show runs a full build *while the
show is stopped*: a deploy of any show-group merge, the monitor's restart on a page failure, a server restart, and a
rollback too. A full build takes minutes. It needs the network and the pinned package versions of
`services/runner/lab/Dockerfile` (apt, three exact versions), so the outage grows and the start can fail. The loop
also feeds itself: each full start writes the cache again, falls below the room level, and the next round prunes it.
So condition 1: **`show start` skips the build when the image already carries the current lab tree's label. That
change is live on the show's checkout before any cache prune outside a critical runs on this server.**

Rulings on the plan's open choices:

1. **The stricter critical level: approved.** It tightens the need from 4368 to 4564 MB and removes the path where an
   admitted build sets off a critical.
2. **The 1 GB margin: approved as the starting value.** The 0.5 GB alternative is refused.
3. **Pruning the whole unused build cache: allowed** as the last step, only at the room level, under conditions 1 and 2.
4. **The old agent-tool version folder: not removed.** Not by hand and not by code.
5. **The sticky critical hold: accepted as a risk for this Task.** Its fix loosens a gate, so it goes to the
   maintainer (request R1 below). The disk sits at 89 % used, above the 85 % at which a hold ends. A critical today
   could not clear by itself.

**Order with AP-46: it holds, and it is stricter than the plan says.** Step 3 (the clean-up by hand) waits for
AP-46's live steps that can start the show, and for the change of condition 1 to be live.

**What the maintainer must do:** answer R1 when convenient. It does not block AP-57. R2 is filed only if the build's
numbers say so.

## The proposal

`runs/AP-57/01-plan.md` (planner, at 4180397, committed at ff4d32b). I read it with the ticket
(`board/backlog/002-AP-57.md`), `CLAUDE.md`, `RULES.md` (§3, §4, §6), `docs/workflow.md`,
`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`, `docs/decisions/2026-12-17-rolling-release.md` and
`runs/AP-46/07-plan-decision.md` (ruling 3). I also read `runs/AP-46/04-plan.md` (step 1 and the disk budget),
`runs/AP-46/08-pm.md`, and these code ranges: in `infra/prod-server/deploy`, `image()`, `critical_free_gb()`,
`held()`, `build()`, `deploy()` (lines 943 to 990), the marker functions and the lock; in `infra/monitor/monitor.py`,
`run()`, `round()`, `disk_level()`, `judge_disk()`, `act_on_disks()`, `clean()`, `own_daemon()`, the prunes and
`allows_build()`; in `infra/monitor/thresholds.toml`, all of it; in `services/runner/show`, the start's build; in
`infra/prod-server/show-checkout`, `build_lab`; and the lab's `Dockerfile`. The compliance look at the plan runs
in parallel and was not in my clone (see "For compliance" below).

## Measurement (read-only, decimal MB as `held()` counts)

| What | Value | Command |
|---|---|---|
| Time | 2026-12-17T14:09:14Z | `date -u` |
| Home filesystem | 39956 MB total, **4402 MB free**, 88.98 % used | `python3 -c` with `os.statvfs` of the home folder, `f_bavail * f_frsize` |
| Monitor's critical, percent rule | 3196 MB free (92 % used) | the same, `total × 0.08` |
| Lab image | 912278977 bytes, one tag (`latest`), **no `:previous` image now** | `docker image inspect --format '{{.Size}}' agent-percent-lab`, `docker image ls` |
| Build cache | 37 entries, 1.629 GB, 1.599 GB reclaimable, 0 in use | `docker system df` against the user's rootless socket |
| Images, containers, volumes | 2 images (914 MB), 1 running container (the lab), 0 volumes | same |
| Daemon | rootless, image store `overlayfs` (containerd) | `docker info --format '{{json .SecurityOptions}} {{.Driver}}'` |
| Pinned `python3` still in trixie | 3.13.5-1 listed (packages.debian.org); `dsda-doom` and `freedoom` not checked | a web read |

These figures agree with the plan's to within 2 MB. Under `held()` as it is, the margin is 34 MB. Under the tightened
need it would be −162 MB: **once the tightening is live, a lab build stays held until room is made.** That is why
step 3 or the monitor's first room clean-up must come before the first lab merge. AP-55's `blocked_by: AP-57`
already ensures it.

## Rulings

### 1. The need uses the monitor's stricter critical: approved

`max(critical_free_gb, total × (100 − critical_percent) / 100) + build_headroom_images × image`. The rule is the
monitor's own (`disk_level()`), so the need cannot sit below a level at which the monitor goes critical. This is a
tightening and needs nobody's word (`RULES.md` §4). One function computes it, and the deploy uses that function. A
monitor that is missing, unreadable, fails to import or raises gives a hold, as a missing monitor does today
(condition 4).

### 2. Margin 1 GB: approved as the starting value; the 0.5 GB alternative is refused

The margin decides when the clean-up runs and when the `room` alarm warns. It does not decide when the deploy holds.
1 GB is above the plan's rough cost of one lab build (0.6 to 0.9 GB), and that cost is the right yardstick. Lowering
the margin to fit whatever step 3 frees would hide a shortfall that the alarm and request R2 exist to show. The build
may raise the margin if a measured build costs more. Lowering it later needs a decider's record and a measured build
cost. The ticket's DoD "margin measured" is met by the growth series of plan §6 and by condition 3.

### 3. Pruning the whole unused build cache: allowed, last, at the room level only, under conditions 1 and 2

It is the user's own data, it can be rebuilt by definition, and it is the only large item that qualifies (1.6 GB of
3.7 GB). Without it, today's disk cannot reach need + margin. What the plan missed is the cost. The cache is what
makes `show start` cheap and safe today, and rollbacks too. So the prune is allowed only when the show no longer
depends on it (condition 1), and never while a build runs (condition 2). The plan's step 2 at the room level (cache
older than `build_cache_age`) has the same effect and falls under the same conditions. The existing prune at critical
(AP-40) has this weakness already. Condition 1 fixes that too, and it is named as a pre-existing finding, not
blamed on this plan.

What remains is that a lab build after a prune is a full build. It runs in the deploy before the show stops, so
viewers do not see it, but it needs the network and the pinned versions. `python3 3.13.5-1` was still listed on
2026-12-17. The other two were not checked. If they are gone, the build fails, the deploy records `build-failed`,
and every later lab-changing target fails the same way. That is a lab reproducibility issue the cache has been hiding,
not a reason to keep the cache forever. The `pm` weighs a ticket for it (see "For the coordinator").

### 4. The old agent-tool version folder: not removed

It belongs to the agent tool and its updater, not to the project. Its updater manages it and may write it again. The
running sessions on this machine are that tool, and removing a version under them is a risk this Task does not need
to take for about 300 MB. If step 3 falls short, R2 names the shortfall. It does not take this folder.

### 5. The sticky critical hold: accepted for this Task, request R1 to the maintainer

Confirmed in the code. `act_on_disks()` sets the hold at critical and lifts it only when the disk's level is `None`,
which means below 85 % used and no pace warning. On this disk that is about 5994 MB free. The disk has been above
85 % for days, and the plan expects 5.6 to 6.0 GB free after the clean-up, while condition 3's steady state gives
less. One critical, from the other project's writes for example, would then hold every lab build and every later
merge until a person acts. Ruling 1 keeps the deploy from causing it, but cannot keep everyone else from causing it.
Ending the hold earlier loosens a guard, so it goes to the maintainer (R1). This Task is not blocked on it.

### 6. Order with AP-46: holds, made stricter

The plan says no clean-up before AP-46's step 1, since it would turn a cache-hit build into a full one. Correct,
and it reaches further. AP-46's step 1 builds twice from the cache: `show-checkout`, then the labelled build of
`show start` *after the show stops* (`04-plan.md`, lines 54 to 56). Its rollback also counts on the cache (line 185).
Every later live step of AP-46 that restarts the show starts `show start` again. So step 3 waits until (a) AP-46 has
recorded every live step that can stop or start the show (steps 1 to 5 and any rollback of them), and (b) the change
of condition 1 is live on the show's checkout. Until (b), a prune turns the next start into a full build with the
show down.

### 7. Does the clean-up touch anything not the user's own, public, or in use?

- Not the user's own: no. Every prune goes through `own_daemon()` (the user's rootless socket, the daemon's data on
  this disk). The scratch step stays on the user's own root. The other project and the system are not touched.
  Check F stays.
- Public: no. Films, results and run records are not in any step. Never volumes, never `-a`, never `system prune`
  (check G).
- In use by the live lab: the running container and its tagged image are never pruned (`image prune` without `-a`
  removes dangling images only, and a running container's image is not dangling). The `:previous` image is tagged and
  stays (the rollback needs it). What *was* in use is the cache that the next `show start` relies on: condition 1.

### 8. Can a deploy and the clean-up race? Yes, as planned: condition 2

The plan's guard is "the `updating` marker exists, or the deploy's lock is held". But `deploy()` writes the
`updating` marker only in the switch, *after* `build()` returns (lines 984 and 716), so the marker does not cover the
build. Testing the lock and then pruning is a check-then-act: a deploy can take the lock a moment after the check,
and its build then runs beside a prune of up to 2 × 120 s. Testing an `flock` by taking it also makes a deploy that
polls in that moment end as `busy`. That is harmless (the next poll is 5 minutes later), but it must be the
designed behaviour, not an accident. And `make-room` runs *inside* a deploy that holds the lock, so it must not try to
take the lock again. A second `open` plus `flock` in a child process fails, and that child would then skip the
clean-up it was called for.

### 9. Is each part seen to fail? Mostly yes; two gaps

Checks A to L each name a broken version. That is the standard, and it is met, except for two things:

- check E tests a guard that does not cover the build (ruling 8), so it is rewritten (condition 2);
- no check catches the cache-dependent start (ruling 3), so condition 1 adds one.

`describe()` and `public_line()` look the kind up in a table (`monitor.py`, line 893), so a new kind `room` raises
`KeyError` unless it is added there. Check I must cover `describe()` and the brief too, not only the push text.

### 10. Can a tester repeat every check without the builder?

A to K: yes, from the committed tests and the `seen_to_fail` scripts. L, the measurements and `deploy room`: yes, as
light read-only commands, if the record gives them exactly, with the socket as
`unix:///run/user/$(id -u)/docker.sock`. In a non-login shell `$XDG_RUNTIME_DIR` was empty, and the plan's form
failed when the decider ran it. Step 3's clean-up runs once. The tester checks its result: `cleanup.log`, or the
`make-room` output in the record, against `docker system df` before and after. Measurement 2 (at 24 h or more) may
be taken by the tester (plan §6).

### 11. Heavy steps

- Heavy, or in the heavy slot: step 3, the clean-up by hand. A prune is not on the heavy list, but it changes what
  the next heavy job costs, so it takes the slot for its minute. Step 6, the deploy, is the rolling release's own
  deploy. The deploy of condition 1's change is also heavy, because it restarts the show, and it runs through the
  rolling release.
- Light: everything else. That includes the code, the tests (fake probes, no container), `deploy room`, the
  measurements and `docker system df -v`.

## Conditions

1. **`show start` does not rebuild an image it already has.** In `services/runner/show`, when the present
   `agent-percent-lab` image's `agent-percent.lab-tree` label equals the lab tree of `HEAD`, and that tree is not
   `none`, the start skips `docker build`. Otherwise it builds as today. The change is tested in `test_show.py` with a
   fake `docker`: label equal → no build call; label different, missing or `none` → build. It is seen to fail against
   a version that always builds. Delivery: the `pm` files it as its own small Task, ranked before AP-57, and AP-57's
   step 3 is `blocked_by` it until its merge is **live** on the show's checkout. The builder may instead carry it
   inside AP-57. Then step 3 waits for AP-57's own deploy, and the DoD's before and after figures come from the
   monitor's first room clean-up on the live server. Either way, **no cache prune outside a critical runs on this
   server while the live `show start` rebuilds on every start.** *(tester: the test and its mutation; on the server,
   the live checkout's `show` holds the skip before the clean-up's time in the record)*
2. **The room clean-up and a deploy exclude each other through the deploy's own lock, held for the whole clean-up.**
   The monitor takes the deploy's lock without waiting. If that fails, it skips the room clean-up for this round and
   logs it. It holds the lock until its last prune ends, and a deploy that polls in that time ends `busy`, as designed.
   `deploy` calls `make-room` while holding the lock and tells it so (a flag), and `make-room` then does not take the
   lock. The monitor finds the deploy's lock folder by the same rule the deploy uses (`AGENT_PERCENT_DEPLOY_STATE`,
   else the default), from one place. When the folder does not exist, no deploy is installed and the clean-up goes
   ahead. `make-room` and a monitor round never both write `state.json`: `make-room` takes the monitor's round lock,
   or it writes no state. Check E is rewritten for these cases, each seen to fail: another process holds the deploy
   lock → no prune; the monitor holds it → `deploy` returns busy; `make-room` with the flag under a held lock →
   prunes; the monitor's lock path differs from the deploy's → test fails. *(tester)*
3. **The margin is judged at the steady state, not only right after step 3.** Today the disk holds one lab image
   (no `:previous`). After the first lab deploy it holds two for good, the new one and `:previous`. The record
   computes the worst case, free after step 3 minus the lab image size less the shared base (119 MB), and compares it
   with need + margin. If the worst case falls short, request R2 is filed by the build with the numbers. It is not
   left until a hold happens. The first lab deploy (AP-55's) records free space before and after its build and the
   size of `:previous`. The `pm` adds that line to AP-55 (or AP-56). *(tester: recompute the worst case from the
   record's figures)*
4. **One function computes the need, and it fails closed.** `deploy` gets the need from the monitor's code
   (`build_need`). An import or a subprocess is the builder's choice; an import must not run anything at import time.
   Any failure to get it is a hold with its own plain line. Checks A and B, plus one where the monitor raises → hold,
   each seen to fail. *(tester)*
5. **The plan's step 3 runs in the heavy slot**, granted by the coordinator, only after ruling 6 (a) and (b) and with
   no lab-group deploy pending. Before and after: `statvfs`, `docker system df`, `docker system df -v` (counts and
   sizes only), and `deploy room`.
6. **A `room` warning that stays open files one request, not one per round or per lab build.** The `room` warning has
   `human: true`, and after every lab build it may open again for a while. The existing reopen and `seen_again`
   handling must hold for the new kind, and check H must show it. `describe()`, `public_line()` and the brief know the
   kind (ruling 9). *(tester)*
7. **The plan's margin of 1 GB is the starting value**, with the reasons of ruling 2 in `thresholds.toml`'s
   comment. Lowering it needs a decider's record.
8. **The agent tool's version folder is not touched**, and no new step looks outside the daemon and the scratch
   root (ruling 4). *(tester: the clean-up code and the record name no other path)*
9. **Records hold no home path, host name or user number.** Commands are written with `~` and `$(id -u)`, and `du` or
   `/proc` output is rewritten before it is committed. `cleanup.log` keeps kinds, counts and bytes, no paths, as
   today.
10. **The documents of plan "Documents the build also touches"**, plus `services/runner/README.md` if condition 1
    lands in AP-57. The line for AP-23's ticket is wanted: "the monitor's timer keeps room for a lab build (AP-57)".
    The MiB slip in `STATUS.md` is corrected. Earlier records are not rewritten.
11. **The ticket does not close without measurement 2** (plan §6) or, if it is used, the monitor's minute series,
    with the growth per day and the days the margin lasts. Both are computed by code from figures in the record.
    *(tester)*

Conditions for the tester: 1, 2, 3, 4, 6, 8 and 11.

## For compliance (what the decider would want checked)

- No home path, host name, public host name or user number in the plan, the build's records, the push or page texts,
  or the request text. The plan's `du` table names folders relative to `~`, which is fine. Its `/proc/*/exe` reading
  of the user's processes must not be committed raw.
- The request text that the outbox writes (fixed words and numbers) names "the other project" and nothing about it.
- The push body and the public line are fixed words and one number, with no probe text (check I).
- The clean-up deletes nothing public. Films, results, run records and the show's checkout stay out of every step.
- The new web read of a package listing sent nothing of the project.

## For the coordinator

- The `pm` files condition 1's Task (light build, change to `services/runner/show`, deploy group show). It checks
  that no open build changes `services/runner/show` at the same time (one-heavy decision: two builds on the same
  files are not run side by side).
- The `pm` weighs a ticket for the lab's reproducibility: pinned apt versions on a moving suite. A full rebuild fails
  if a version leaves the archive, and with it every later lab-changing deploy (ruling 3).
- The `pm` adds condition 3's line to AP-55 or AP-56.

## For the maintainer

**R1, to file now as `admin/requests/2026-12-17-disk-hold-end.md`:**

> **A disk hold of the monitor cannot end by itself on today's disk.** The resource monitor (AP-40) holds image builds
> and new films when the shared disk goes critical (92 % used or under 3 GB free). It lifts the hold only when the
> disk is back below its warning level of 85 % used, about 6 GB free. The disk has been between 85 % and 89 % used for
> days. Even after AP-57 frees the project's caches, it is expected to stay above 85 %. One critical, for example from
> another project's writes on the same disk, would therefore hold every lab build, and with it every later merge
> through the rolling release, until a person acts. Ending a hold sooner loosens a guard, so the decision is yours
> (`RULES.md` §4). Options: (a) the hold ends when free space is back above the room a lab build needs plus its margin
> (AP-57's level, about 5.6 GB today), which is still above critical; (b) the other project on the disk frees enough
> to bring the disk below 85 % (about 1.6 GB more); (c) the disk is enlarged (money); (d) keep it as it is and act by
> hand if it happens. Recommended: (a), with (b) when possible. Nothing is held now. (`runs/AP-57/03-plan-decision.md`,
> ruling 5)

**R2, filed only if condition 3 or step 3 falls short:** the plan's text "For the maintainer", with the numbers from
the build's record. Add to its options: "(e) answer R1 (a), which keeps a short margin from turning into a lasting
hold".

## What would make me revisit this

- Step 3 frees much less than 1.2 GB, because the cache shares snapshots with the image. Then the plan's estimate and
  condition 3's worst case are recomputed, and R2 goes out.
- A full lab build fails after a prune. Then the reproducibility ticket goes first, ahead of further cache prunes
  outside a critical.
- `show start` is found to start other images that rely on the cache. Then condition 1 is extended to them.
