---
title: Rolling release - every merge goes live by itself
status: decided
owner: the maintainer
last_updated: 2026-12-17
---

# Rolling release: every merge goes live by itself

**Decided by:** the maintainer, admin session 2026-12-17 (`admin/sessions/2026-12-17-cv-lab-and-rolling-release.md`):
"Deploys should be regular, we have a rolling release strategy. We need it in the workflow now".

## Decision

- There are no release candidates and no release trains. Every change merged into `main` goes to the live page by
  itself, through the deploy of AP-24 (`infra/prod-server/deploy auto`, a timer every five minutes, health check and
  rollback), stage 12 of `docs/workflow.md`.
- A merge is not finished until it is live: a ticket whose deploy fails or rolls back is reopened, as the workflow
  says.
- Until the deploy is installed on the live show (AP-46), nothing merged reaches viewers, so installing it is the first
  heavy job after the one in build when this was decided.

## What it changes

- AP-46 is the next heavy build, and its plan runs now.
- AP-35 asked what a release is; this answers it. The `pm` rewrites AP-35, AP-37 and AP-38 to fit a rolling release.
