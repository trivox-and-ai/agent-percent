---
title: "Compliance has a veto, security is audited"
status: decided
owner: the maintainer
last_updated: 2026-12-14
---

# Compliance has a veto, security is audited

No personal data and no credential is ever part of this project: not in files, history, commit addresses, pull
requests, logs, the website or the stream.

A compliance agent checks the design of every fix and feature before it is built and the result before it is merged,
and can stop either. Security best practices are written down and the whole system is audited regularly and before
each release.

This adds a third condition to [merging without asking](2026-12-14-merge-without-asking.md): reviewer, tester and
compliance all agree. It is built in AP-15
(email addresses), AP-14 (agent and scan) and AP-16 (audit), ahead of the other open tickets.
