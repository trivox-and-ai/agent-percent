---
title: Admin session 2026-12-16, the ready check and files from main
status: active
owner: the maintainer
last_updated: 2026-12-16
---

# Admin session 2026-12-16: the ready check and files from main

- **Seen:** GitHub merges a pull request only when its branch is up to date with `main`. Bringing AP-22 up to date
  merged in rule and agent files that their own pull requests (#10, #11) had already checked, and `tools/board.py
  ready` then refused AP-22 because those files changed after its checks. That cost a whole new round of compliance,
  review and test for a change the ticket does not make.
- **Decided, loosening a gate:** the ready check does not count a file that changed after a check when the file is the
  same as on `main`, because then the ticket does not change it and `main`'s own checks cover it. Proposed by the
  coordinating session, accepted by the maintainer ("Good suggestion, let's apply that"). See
  `docs/decisions/2026-12-16-ready-ignores-files-from-main.md`; built as AP-44.
- **Direction given:** keep the development line running as an endless loop for as long as possible.
