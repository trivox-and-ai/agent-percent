---
title: "Three test levels with time limits"
status: decided
owner: the maintainer
last_updated: 2026-12-14
---

# Three test levels with time limits

Tests run at three levels: quick in hooks (10 seconds), on every push to a pull request (3 minutes), and the full
regression (30 minutes) before every release, nightly when `main` changed, and when CI or a shared tool changes.

A level over its limit is made faster first; a slow test may move to a later level but is never deleted to save time.
Tests of guards, gates, secrets and stream safety never leave the pull-request level. Only the exact commit that
passed the full regression is released.

The full policy is in ticket AP-12, which builds it and moves it to `docs/testing.md`.
