---
title: A disk hold of the monitor cannot end by itself on today's disk
status: answered
kind: loosening a guard
raised_by: the decider of AP-57's plan (`runs/AP-57/03-plan-decision.md`, ruling 5)
blocks: nothing now; nothing is held
created: 2026-12-17
answered: 2026-12-17
---

## What is needed

**A disk hold of the monitor cannot end by itself on today's disk.** The resource monitor (AP-40) holds image builds
and new films when the shared disk goes critical (92 % used or under 3 GB free). It lifts the hold only when the
disk is back below its warning level of 85 % used, about 6 GB free. The disk has been between 85 % and 89 % used for
days. Even after AP-57 frees the project's caches, it is expected to stay above 85 %. One critical, for example from
another project's writes on the same disk, would therefore hold every lab build, and with it every later merge
through the rolling release, until a person acts. Ending a hold sooner loosens a guard, so the decision is yours
(`RULES.md` §4). Options: (a) the hold ends when free space is back above the room a lab build needs plus its margin
(AP-57's level, about 5.6 GB today), which is still above critical; (b) the other project on the disk frees enough
to bring the disk below 85 % (about 1.6 GB more); (c) the disk is enlarged (money); (d) keep it as it is and act by
hand if it happens. Recommended: (a), with (b) when possible. Nothing is held now. (`runs/AP-57/03-plan-decision.md`,
ruling 5)

## Answer

The maintainer, admin session 2026-12-17 (`admin/sessions/2026-12-17-disk-hold-end.md`): "Approve option (a) for the
disk hold request". A hold of the monitor ends when the free space is back above the room a lab build needs plus its
margin (AP-57's level), which is still above critical. Recorded in `docs/decisions/2026-12-17-disk-hold-ends-at-room-level.md`;
the `pm` puts it on the board.
