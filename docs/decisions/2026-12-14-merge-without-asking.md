---
title: "Merge without asking once reviewer and tester agree"
status: decided
owner: the maintainer
last_updated: 2026-12-14
---

# Merge without asking once reviewer and tester agree

The maintainer is not asked about merges. A ticket's pull request is merged by the session that runs it when:

1. the latest review says `merge` and the latest test says `pass`, each written by its own agent with a fresh context;
2. nothing but records changed since the commit they checked;
3. the retro is settled, the ticket is in `done`, and CI is green.

`tools/board.py ready <KEY>` checks the first two and the closing; GitHub enforces CI.

**What still goes to the maintainer instead:** everything in `RULES.md` §4, so also a pull request that loosens a
rule, guard or gate; a `park`; and a ticket on which the two do not agree after three rounds.

A change that only adds or ranks tickets travels in the next ticket's pull request and is checked there.

This replaces the sentences about the maintainer approving each merge in
[the bootstrap exception](2026-12-14-bootstrap-exception.md),
[review and retro on every ticket](2026-12-14-review-and-retro-during-bootstrap.md) and
[`main` is protected](2026-12-14-protected-main.md); the rest of them stands.
