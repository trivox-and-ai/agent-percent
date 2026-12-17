---
title: A disk hold ends when there is room for a lab build again
status: decided
owner: the maintainer
last_updated: 2026-12-17
---

# A disk hold ends when there is room for a lab build again

**Decided by:** the maintainer, admin session 2026-12-17 (`admin/sessions/2026-12-17-disk-hold-end.md`): "Approve
option (a) for the disk hold request" (`admin/requests/2026-12-17-disk-hold-end.md`).

## Decision

- A hold of the resource monitor (AP-40), which stops image builds and new films when the shared disk goes critical
  (92 % used or under 3 GB free), ends when the free space is back above the room a lab build needs plus its margin,
  the level AP-57 introduces (about 5.6 GB free today). That level is still above critical.
- It replaces "the hold lifts only below the warning level of 85 % used" for this hold. The warning and the critical
  levels themselves are unchanged.
- If AP-57's level is ever lower than the critical level plus a margin, the stricter of the two applies: a hold never
  ends while the disk is critical.

## Why

The shared disk has stayed between 85 % and 89 % used for days, and is expected to stay above 85 % after AP-57 frees the
project's caches. Under the old rule one critical, for example from another project's writes on the same disk, would
hold every lab build, and with it every later merge through the rolling release
(`docs/decisions/2026-12-17-rolling-release.md`), until a person acts. Ending at the room level keeps the guard's purpose
(no build that pushes the disk into critical) without a hold that cannot end.

## What it changes

- The monitor's hold rule (`act_on_disks()`); the `pm` decides whether AP-57 carries it or a ticket of its own.
- Option (b) of the request, the other project freeing space, is dropped: the maintainer's direction in the same session
  is that clean-up stays within this project. Every clean-up removes only what is provably this project's (its own
  images, containers, build cache and folders, selected by this project's names or labels); what cannot be told apart
  from the other project's is left alone, and no unfiltered prune of the shared container daemon is used.
