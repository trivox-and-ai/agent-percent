---
title: May the monitor clear this project's old build cache and old tool versions by itself?
status: open
kind: rule-loosening
raised_by: the pm (`runs/AP-69/01-pm.md`), from AP-57's clean-up record
blocks: AP-57
created: 2026-12-21
answered:
---

## What is needed

Say yes or no: may the resource monitor, without asking each time, remove from the shared server

1. entries of this project's own build cache that the current lab image does not use, and
2. old versions of the agent's command-line tool that no running session uses,

when the disk's free space falls below the room a lab build needs?

## Why

AP-57 has to keep that room without a hand step. On 2026-12-21 you allowed both deletions once ("Yes, please delete unused
build cache and older Claude Code versions"), and that freed about 2 GB. The answer was read as covering that one time. The
room is thin again: after the next lab build free space was 403 MB below the need plus AP-57's margin, and each update
of the tool takes about 320 MB.

Your direction "Cleanup only within this project" stays. The container daemon runs as this project's own user, so its
build cache is this project's; the earlier statement that it cannot be told apart was wrong.

The cache of the current image is kept. Clearing all of it on 2026-12-21 made the next restart of the show build the lab
image from nothing, and the page was away for three minutes.

## Cost

No money. One answer. A cleared entry may make a later lab build slower.

## Cheapest alternative

If the answer is no, the monitor only raises its alarm, and each clean-up is asked for. AP-57's item on room without a hand
step then has to change, and a lab change can hold the releases until someone answers.

## Answer

(written in the admin dialogue; never by the agent that raised the request)
