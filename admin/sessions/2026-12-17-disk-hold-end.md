---
title: Admin session 2026-12-17, when a disk hold ends
status: active
owner: the maintainer
last_updated: 2026-12-17
---

# Admin session 2026-12-17: when a disk hold ends

- **The question:** `admin/requests/2026-12-17-disk-hold-end.md`, raised by the decider of AP-57's plan
  (`runs/AP-57/03-plan-decision.md`, ruling 5). The resource monitor (AP-40) holds image builds and new films when the
  shared disk goes critical, and lifts the hold only below 85 % used, which this disk does not reach. One critical would
  hold every lab build, and with it the rolling release, until a person acts.
- **The maintainer:** "Approve option (a) for the disk hold request".
- **What changes:** a hold ends when the free space is back above the room a lab build needs plus its margin (AP-57's
  level, about 5.6 GB today), which is still above critical. Ending a hold sooner loosens a guard (`RULES.md` §4), and
  this session is the maintainer's approval of that one loosening, no other.
- **Recorded in** `docs/decisions/2026-12-17-disk-hold-ends-at-room-level.md`. The `pm` places the change on the board.
- **The maintainer, same session:** "Consider cleanup that does not affect [the other project's] entities (cleanup only
  within this project)". The project's name is left out here on purpose. Every clean-up of this project, AP-57's and
  any later one, removes only what is provably this project's: its own images, containers, build cache and folders,
  selected by this project's names or labels. Anything that cannot be told apart from the other project's is left
  alone, and an unfiltered prune of the shared container daemon is not used. Asking the other project to free space,
  option (b) of the request, is dropped.
