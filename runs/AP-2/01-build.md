---
ticket: AP-2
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

`tools/board.py` creates, moves, ranks, validates and exports tickets, and CI runs its tests and validates the
board. Built under the bootstrap exception (`STATUS.md`, 2026-12-14): no separate review or test stage ran.

## What was done

- The tool, standard library only, and 16 tests that run the real command against a throwaway board.
- The first CI workflow.
- Two ticket titles with an unquoted colon, which is invalid YAML, were fixed. `validate` found them.

## Evidence

- `evidence/tests-before-refusals.txt`: the tool without its refusals; the five tests of those refusals fail.
- `evidence/tests-after-refusals.txt`: the same tests with the refusals in place; all pass.
- AP-2 was moved through the columns with the tool itself.

## Decisions and open points

- `rank` is not in the Definition of Done by name, but the ticket's Problem names wrong ranks and
  `board/README.md` had promised the command.
- `move` does not check that stages are done in order; that is the stage guard, AP-3.
- Two clones that create tickets at the same time can pick the same key. `validate` reports it after the merge.

## Workflow observations

- Token counts are empty: an interactive session does not give them to the agent. AP-3 should fill them by script.
