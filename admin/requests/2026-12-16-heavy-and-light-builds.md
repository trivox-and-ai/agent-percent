---
title: One heavy build at a time, light builds beside it
status: answered
kind: loosening a rule
raised_by: the retro of AP-48
blocks: nothing; until it is answered the line keeps one heavy job at a time and starts no third build
created: 2026-12-16
answered: 2026-12-16, yes (`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`)
---

## What is needed

A decision of the maintainer: does "one heavy job at a time (real docker, a show, a deploy, a browser run), light work
beside it (plans, checks, retros, the pm, builds that start no container)" replace "One ticket in build at a time until
there is a reason for more" in `docs/workflow.md`, "Choosing the next ticket"?

## Why

On 2026-12-16 the pm's first pick under the rule of `admin/sessions/2026-12-16-pm-before-pick.md` took AP-48 (light)
beside AP-24 (heavy), and both were built at the same time. That followed the way the line has run since the move to
the server, but no document allows it, and allowing two builds at once loosens a stated limit, which is the
maintainer's to decide (`RULES.md` §4). Evidence: `runs/AP-48/01-pm.md`, `runs/AP-48/03-review-board.md`,
`runs/AP-48/retro.md` proposal 2.

## If yes

The answer is recorded as a dated decision in `docs/decisions/`, `docs/workflow.md` and the pm agent name the heavy and
light kinds, and `STATUS.md` points to the decision instead of stating the rule itself.
