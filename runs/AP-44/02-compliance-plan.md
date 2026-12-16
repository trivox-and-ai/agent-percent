---
ticket: AP-44
stage: compliance-plan
role: compliance
result: clear
commit: 0476c4bb31cf3595760cc97b906c99d84fc65ce3
model: sonnet
tokens_out: total 22239
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The design reads only local git objects (blob ids and file content hashes) and writes nothing new. No secret, no
personal data, no outside data, no licence, no money. The loosening of the gate is the maintainer's recorded decision.

## What was done

Read AP-44, `runs/AP-44/01-plan.md`, the decision of 2026-12-16 and `tools/board.py` (`git`, `changed_since`, `ready`).

1. Touches: the git object database of the working clone (`merge-base`, `rev-parse`, `ls-tree`, `hash-object`) and the
   existing `changed_since`. Two documents and two one-line log entries (README, finish skill, STATUS, CHANGELOG).
2. Ends up: nowhere new. The result is a yes or no in the existing `ready` message and the names of refused files, which
   are repository paths already public. No network, no fetch, no log, no website or stream path added.
3. Minimal: it reads blob ids, not contents, and does not fetch. Nothing is kept.
4. Failure: no ref, no common commit or a git error returns `None`, and every change counts as before, so a failure
   refuses more and never less. Git is called with an argument list (no shell), and the paths are passed after `--` or as
   `rev:path` objects; the plan has no secret in arguments. Tests use throw-away repositories.

Licences and terms: nothing added. Money: none. Gate loosening: the maintainer decided it (admin session 2026-12-16), so
there is nothing to put in `admin/requests/`.

## Evidence

`tools/board.py` line 153 runs git as a list without a shell. The decision file names the revisit clause the plan cites.

## Decisions and open points

Notes, not blocks:
- Build: keep the compare against the working file, and pass a path that starts with `-` safely (`--` or `rev:path`);
  a test fixture must not contain real private values.
- The second look should check that the test repositories and evidence files show no absolute paths or addresses.
- The plan's choice that a path absent on both sides still refuses is the safe side.

## Workflow observations

None.
