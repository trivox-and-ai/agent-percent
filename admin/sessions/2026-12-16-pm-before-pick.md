---
title: Admin session 2026-12-16, the pm re-prioritises before each new ticket
status: active
owner: the maintainer
last_updated: 2026-12-16
---

# Admin session 2026-12-16: the pm re-prioritises before each new ticket

- **Asked:** how tickets are prioritised today. The answer: rank in `board/backlog/` is the order, the `pm` agent keeps
  it with the rules of `docs/workflow.md` ("Choosing the next ticket"), and the session that runs the line takes the
  top unblocked ticket. The `pm` ran only after the maintainer's feedback, after a merge or when a ticket no longer
  fit, so a pick could rest on a rank set before the last merges, plans and new tickets.
- **The maintainer's words:** "When picking up new ticket PM agent should consider using (re-)prioritization
  mechanism".
- **Decided:** before every new ticket is picked, the `pm` agent re-prioritises the board in a clone of `main`: it
  reads every open ticket, the open requests and the latest records, reranks by the rules of "Choosing the next
  ticket", and names the ticket to take. The line takes that ticket, if it is unblocked, or the next unblocked one in
  the new rank. A ticket already in progress is not part of a pick. The `pm`'s record of a pick goes into the kitchen of the ticket it
  names, as `runs/<KEY>/NN-pm.md`. When nothing changed since its last run (no merge, no new or changed ticket, no
  feedback, no request), its order stands and it is not run again.
- **Changed:** `.claude/rules/RULES.md` §3, `docs/workflow.md` ("Choosing the next ticket"), `.claude/agents/pm.md`,
  `.claude/skills/finish/SKILL.md` step 8. This adds a step and loosens nothing.
