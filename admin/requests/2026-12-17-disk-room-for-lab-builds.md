---
title: The shared disk cannot keep room for a lab build with the project's own data alone
status: open
kind: server
raised_by: the developer of AP-57 (`runs/AP-57/04-build.md`), by condition 3 of `runs/AP-57/03-plan-decision.md`
blocks: AP-55
created: 2026-12-17
answered:
---

## What is needed

Choose how the disk gets the room a lab build needs. The numbers are from 2026-12-17 and are in `runs/AP-57/04-build.md`.
Options:

- (a) The other project on this server frees space on the shared disk, or moves out. No cost to this project.
- (b) Allow the project to prune the container daemon's whole unused build cache (1.6 GB today). The cache has no
  label, so it cannot be told apart from the other project's: pruning it is the one step that the project refuses to
  take without your word. The cost is that the next lab build is a full build.
- (c) Lab builds move to a build computer of their own (`admin/requests/2026-12-16-forge-build-pc.md`).
- (d) The disk is enlarged (money).
- (e) Lower the margin or the headroom (loosens a guard; not recommended).

Recommended: (a), else (b) together with R1 (`admin/requests/2026-12-17-disk-hold-end.md`, option (a)).

## Why

A lab build needs free space above the stricter of the monitor's two critical levels plus 1.5 lab images: 4565 MB on
today's disk. The disk had 4426 MB free (measured, decimal MB), 139 MB short. The project's own data that it can prove
to be its own and remove is nothing today: no dangling image carries the project's label. The only large item, the
build cache (1629 MB, 1599 MB reclaimable), cannot be told apart from the other project's, so no step of the monitor or
the deploy prunes it. Until there is room, the deploy holds every change of `services/runner/lab/`, and with it every
later merge (`runs/AP-46/07-plan-decision.md`, ruling 3). The `room` alarm of the monitor says so before the hold.
Nothing public was deleted.

## Cost

(a) a person's time on the other side; (b) none, and slower lab builds; (c) the cost of that request; (d) money.

## Cheapest alternative

(b), after your word. If the answer is no, the deploy holds lab changes until the disk has room, page-only and
document merges still go live, and the alarm stays open.

## Update 2026-12-18: measurement 2

The disk lost 182 MB in a day with no lab build (4427 MB free on 2026-12-17 at 14:18 UTC, 4245 MB on 2026-12-18 at
14:19 UTC). Free space is 320 MB below what a lab build needs, and at this rate it reaches the critical level in about
6 days, around 2026-12-24, with no build at all. This project's own folders do not explain the loss
(`runs/AP-57/15-measurement-2.md`).

## Answer

(written in the admin dialogue; never by the agent that raised the request)
