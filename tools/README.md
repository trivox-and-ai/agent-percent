# `tools/` — scripts instead of context

What is deterministic is a script here, and the agent sees a one-line result (`docs/token-budget.md`, rule 1).
Each tool has `--help` and a `--self-test`.

- `board.py`: create, move, rank, validate and export tickets. Commands: `board/README.md`.
- `check_private.py`: refuses files, commits and texts that would publish something private, such as an address, a
  credential, a home path or a phone number. Run `python3 tools/check_private.py install` once in every clone that
  commits. It also creates the maintainer's private list, outside the repository: names, streets and other values that
  have no form to recognise. CI checks every pull request for all kinds but that list, which it never gets.
- `.claude/hooks/usage_guard.py`, not a tool to call: stops every session at 80% of a plan limit. Its file explains the two
  settings. `merge_email.py` beside it checks merges, and `private_data.py` checks every text that `gh` sends.

Tests are in `tests/`. `python3 -m unittest discover -s tools/tests` takes about 130 to 260 s on the shared server, longer
than a tool call's 120 s foreground limit: run it in the background. Planned: `runlog.py` (AP-3).
