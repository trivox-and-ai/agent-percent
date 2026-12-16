---
title: The ready check ignores files that are the same as on main
status: decided
owner: the maintainer
last_updated: 2026-12-16
---

# The ready check ignores files that are the same as on main

**Decided by:** the maintainer, admin session 2026-12-16 (`admin/sessions/2026-12-16-ready-and-main.md`). This loosens a
gate (`RULES.md` §4), so it is the maintainer's decision; it is built as AP-44.

## Decision

`tools/board.py ready` refuses a ticket when a file changed after its latest compliance look, review or test. From
now on a changed file does not count when its content at the ticket's head is the same as on `main` (the commit of
`main` the branch last merged), because then the ticket itself does not change it: `main`'s own pull request checked
it. Every other change still counts as before, and so does a change to the ticket's Definition of Done.

## Why

GitHub merges only a branch that is up to date with `main`. Each update of a ticket branch from `main` otherwise
forces a new round of checks for files the ticket does not touch; for AP-22 that was one whole round.

## What would make us revisit

A ticket merged with a change that its checks never saw, or a way found to make a file equal to `main` that `main`'s
checks did not cover.
