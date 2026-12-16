---
title: Read-only checks while the usage guard pauses the line
status: open
kind: loosening a guard
raised_by: the admin session of 2026-12-16
blocks: nothing; until it is answered, a pause blocks every command, reads included
created: 2026-12-16
answered:
---

## What is needed

A decision of the maintainer: may the usage guard (`.claude/hooks/usage_guard.py`) let a short list of read-only
commands through while it pauses the line?

## Why

On 2026-12-16 the guard paused the line at 81% of the five-hour limit, as it should. The maintainer then asked whether
the speedrun agent on the live page had paused too. The guard blocked every command, so the coordinating session could
not look; the maintainer had to run `pgrep` themselves. A pause should stop spending, not stop the line from answering
whether it is safe.

## Proposal

While paused, allow only commands that read and spend no model tokens: process lists (`pgrep`, `ps`), the last lines
of the show's story log, `curl` of the local page's answer code, `git status` and `git log`. Everything else stays
blocked. An agent's own model call is a token spend whatever it runs, so the coordinating session's own turn still
costs tokens: the list is kept short and the guard says how much of the limit the answers used.

## If the answer is no

Nothing changes; the maintainer checks with `!` commands during a pause.
