---
title: "ADR-001: one public repository for everything"
status: accepted
owner: the maintainer
last_updated: 2026-12-14
---

# ADR-001: one public repository for everything

## Context

The project exists to be inspected: the agents' code, the rules they follow, the backlog and the record of
how each ticket went. The baseline it descends from used a private hub, a separate workflow plugin and one
repository per system, because it had private data, several people and a company boundary. None of those
exist here.

## Options

1. **One public repository** holding rules, skills, agents, services, board and kitchen.
2. A private hub plus public code repositories as submodules.
3. A workflow plugin repository plus a product repository.

## Decision

Option 1. The workflow lives in `.claude/` of this repository rather than in a plugin, so an agent on either
server gets it by cloning.

## Consequences

- Everything written here is published: the rules about secrets and personal data are absolute (`RULES.md` §1).
- Board and kitchen churn shares history with code. If that becomes noise, the board moves out; that is a new
  ADR.
- The workflow cannot be reused elsewhere without extracting it. Accepted: reuse is not a goal yet.
