---
title: Admin session 2026-12-17, ticket statuses on the live board
status: active
owner: the maintainer
last_updated: 2026-12-17
---

# Admin session 2026-12-17: ticket statuses on the live board

- **The maintainer:** "Not sure: are statuses updated in the backlog when they are changed internally? If not it is a bug"
- **What was checked:** at 16:30 UTC four tickets (AP-25, AP-46, AP-54, AP-57) were in review on their own branches,
  each with an open pull request, while `main`, which the live page reads, still had all four in the backlog. A board
  move is committed on the ticket's branch, so `main` and the live board learn it only at the merge, when the ticket
  is already done. The live list never shows a ticket in progress or in review.
- **What follows:** the `pm` files it as a Bug and ranks it (`RULES.md` §3); the work in build goes on.
