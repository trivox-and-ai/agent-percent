---
ticket: AP-14
stage: build
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Applies the proposals of the retro. The first closes a way to push past the git hooks with a git alias.

## What was done

- `.claude/hooks/private_data.py` denies setting a git alias or an included settings file, in a command or in the
  configuration, names what stays open, and gives the true reason when it runs out of time.
- The reviewer may not call a way around a guard a note because something later would catch it.
- The `finish` skill commits the records and checks that before the retro gets its clone.
- The maintainer is asked to fill the private list: `admin/requests/2026-12-14-private-list.md`.

## Evidence

- `evidence/retro-tests-before.txt`: the new cases fail on the version before.
- `evidence/tests-after.txt`: all tests pass.

## Decisions and open points

- The retro was written before this build and is not repeated.
