# `tools/` — scripts instead of context

What is deterministic is a script here, and the agent sees a one-line result (`docs/token-budget.md`, rule 1).
Each tool has `--help` and a `--self-test`.

- `board.py`: create, move, rank, validate and export tickets. Commands: `board/README.md`.
- `check_private.py`: refuses files, commits and texts that would publish something private, such as an address, a
  credential, a home path or a phone number. Run `python3 tools/check_private.py install` once in every clone that
  commits. It also creates the maintainer's private list, outside the repository: names, streets and other values that
  have no form to recognise. CI checks every pull request for all kinds but that list, which it never gets.
- `devstate.py`: the development system's state for the page and the Agentic Lab (AP-25). `begin <KEY> <stage> <role>`
  before a stage agent starts and `end <KEY> <stage>` after it (a run record of that stage also ends it); `export`
  writes `services/runner/results/dev-state.json` beside it, which the page reads at `/dev-state`. It says whether
  development works (which agent, ticket and stage, the next steps and the expected one), rests, waits for tokens or is
  not known, lists every agent, and carries the monitor's alarm lines. Only enums, keys, times, fixed sentences and
  checked text reach the file; its output is fixed words. It runs from the show's own checkout of `main`, like the
  monitor, and reads the development repository and the sessions' work folder from two settings of its user unit
  (`infra/prod-server/agent-percent-devstate.{service,timer}`, every 20 s; installed by AP-47). A refused or failing
  `begin` or `end` never stops a stage.
- `check_ci_tests.py`: CI accounts for every committed test file (AP-62). Every tracked `test_*.py` must be run by
  `.github/workflows/ci.yml` on a line of an exact form, or listed with a reason in `.github/ci-not-run.txt`; a workflow
  key that can hide a red step (`continue-on-error:`, `if:`, `shell:`) fails it too. `--table` prints each test file and
  the job and step that run it. Adding an entry to the not-run list loosens a gate and needs the admin dialogue. It has
  no `--self-test`: CI runs its tests (`tests/test_check_ci_tests.py`) by name. `tests/seen_to_fail_ci_tests.py` puts
  each broken version of its plan into a copy of the tree and sees the tests fail (run by hand, about two minutes).
- `.claude/hooks/usage_guard.py`, not a tool to call: stops every session at 80% of a plan limit. Its file explains the two
  settings. `merge_email.py` beside it checks merges, and `private_data.py` checks every text that `gh` sends.

Tests are in `tests/`. `python3 -m unittest discover -s tools/tests` takes about 130 to 260 s on the shared server, longer
than a tool call's 120 s foreground limit: run it in the background. Planned: `runlog.py` (AP-3).
