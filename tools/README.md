# `tools/` — scripts instead of context

What is deterministic is a script here, and the agent sees a one-line result (`docs/token-budget.md`, rule 1).
Each tool has `--help` and a `--self-test`.

- `board.py`: create, move, rank, validate and export tickets. Commands: `board/README.md`.
- `check_emails.py`: refuses commits that would publish a personal address. Run `python3 tools/check_emails.py install`
  once in every clone that commits; CI checks every pull request.
- `.claude/hooks/usage_guard.py`, not a tool to call: stops every session at 80% of a plan limit. Its file explains the two
  settings. `merge_email.py` beside it checks merges.

Tests are in `tests/`. Planned: `runlog.py` (AP-3).
