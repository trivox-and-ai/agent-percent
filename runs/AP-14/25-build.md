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

Closes both findings of `23-review.md` and `24-test.md`, and sets what the hook on commands is for, as the maintainer
decided. This loosens one check: `docs/decisions/2026-12-14-what-the-command-hook-is-for.md`.

## What was done

**What all failures have in common:** the aim "no way around" cannot be met by reading a shell text.

- `gh`: a command the hook does not know is denied. Before, it counted as reading, so an alias sent text unchecked.
- `git`: an option that the shell puts together is denied, and so is keeping the skipping option in a variable.
- The hook's file, the reviewer and the tester name the boundary. It holds for this hook only.
- What the hook cannot do is now a requirement of AP-4 and AP-8.
- The `finish` skill no longer stops for the maintainer after three rounds.

## Evidence

- `evidence/boundary-tests-before.txt`: the new cases fail on the version before.
- `evidence/boundary-tests-after.txt`: all tests pass.

## Decisions and open points

- The retro was written before this build and is not repeated.
