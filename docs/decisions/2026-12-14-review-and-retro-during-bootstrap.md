---
title: "Review and retro on every ticket from now on"
status: decided
owner: the maintainer
last_updated: 2026-12-14
---

# Review and retro on every ticket from now on

Asked for by the maintainer. From AP-11 on, every ticket built during the bootstrap gets an automatic review by one
agent and a retro by another, each with a fresh context, before the maintainer is asked to merge.

This narrows the [bootstrap exception](2026-12-14-bootstrap-exception.md): review and retro are no longer skipped;
the other stages still are. AP-11 was not on that exception's list and is built on the maintainer's direct request.

Until there is a deploy stage, review, retro and the move to `done` are all part of the ticket's own pull request, so
merging it closes the ticket. The maintainer still approves every merge.
