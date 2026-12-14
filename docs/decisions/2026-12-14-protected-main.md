---
title: "main is protected"
status: decided
owner: the maintainer
last_updated: 2026-12-14
---

# `main` is protected

Nothing reaches `main` except through a pull request that is up to date with it and has the CI check `board` green.
This holds for administrators too; force pushes and deleting the branch are refused.

**Why:** the maintainer wants a clear work history, fewer ways to cut corners, and a fixed place for agents to review.

No GitHub approval is required: pull requests are opened from the maintainer's account, and GitHub does not let an
author approve their own. The maintainer's approval is the merge itself.

Switching the protection off or removing a check loosens a gate and is the maintainer's decision.
