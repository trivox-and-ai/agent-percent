---
ticket: AP-24
stage: review
role: reviewer
result: merge
commit: 7b25d255eb3fb2dadf4fe6664ed61faa32ad1200
model: claude-sonnet-5-5
tokens_out: total 44524
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Merge. Every Definition-of-Done item has proof I could check; the install item now claims only what a stand-in manager
can show, by the decider's move (`21-decision.md`, section b), with the clause word for word in AP-49. No blocking finding.

commit: 7b25d255eb3fb2dadf4fe6664ed61faa32ad1200

## What was done

Read the ticket, the diff against `base`, the build record, the decision `21-decision.md` and the pm record `22-pm.md`.
Code has not changed since b7942b8 (round 3); commits since 5f0d06a touch only board and `runs/`.

## Evidence

DoD items, with proof:
- One command, on main only, restarts only what changed: `test_deploy.py` ran 92 tests, all OK, on this commit. The
  mutation run showed "no ancestor check" and "always restarting the show" caught.
- No credential to read the repo: ls-remote and fetch without a credential, test with a credential in the remote URL (test in suite).
- Runs by itself within ten minutes: `agent-percent-deploy.timer` at `*:0/5`; a merge during a deploy is taken at the next tick.
- Push from the server stays blocked: no push code; README records it.
- `public-check`, `downtime`, `results-check` used, tested in the suite and in the README.
- Only the lab named by the settings is touched: test names, mutation list holds it.
- Hold of the monitor: no build and no pull, plain words; tests with a pretended hold. Mutations in `seen_to_fail_deploy.py`.
- Install: idempotent test with a stubbed `systemctl`, and install mutations. The real-manager clause is AP-49's (see the diff of `board/backlog/033-AP-49.md`).
- Page "updating" stand-in, socket unit holding the port, live runs by the builder (not counted by me).
- Idea wait and "cut off by an update": covered by suite tests.
- Health parts and rollback: covered by suite tests; the suite ran green.
- Record with no host, address, login or path: the fixtures SECRET_HOST, SECRET_IP, SECRET_LOGIN, SECRET_HOME, SECRET_LINE are checked in the suite.
- `docs/workflow.md` row 12, `finish` step 6, the foreman README: changed as the item asks.

What I ran:
- `python3 infra/prod-server/test_deploy.py`: 92 tests OK in 522 s.
- `python3 infra/monitor/test_monitor.py`: 73 OK. `python3 infra/prod-server/test_readme_commands.py`: 4 OK.
- `python3 tools/board.py validate`: board is valid, 51 tickets.
- `seen_to_fail_deploy.py`: stopped after about 15 minutes; 12 mutations reported, all caught, none survived. The
  other mutations I did not re-run; the earlier rounds' checks and the builder's record state 105 of 105.
- Grep of the diff for paths, addresses, tokens: only test fixtures built from split strings. No private data found.
- Tried to run `deploy` with a changed home to see it refuse a commit with no settings: the hook refused a command that
  names such a variable, so I did not run it. The suite covers that path.
- Not run: `test_deploy_live.py` (needs the real manager and the daemon; the live show runs there; forbidden to checkers).
  Not required by an item after the move.
- No outside page is needed by any item.

## Decisions and open points

The install item's wording differs from the version round 3 judged, by the decider's move recorded in `21-decision.md`.
I checked the move: the clause is in AP-49 word for word and AP-24 claims less. That is a move, not a loosening.

## Findings

Blocking: none.

Notes:
1. `.github/workflows/ci.yml` (deploy job, `timeout-minutes: 12`): `test_deploy.py` took 8 min 42 s here. On a slower
   runner it could near the limit. Raise the limit or split if CI flakes.
2. `infra/prod-server/test_deploy_live.py` (564 lines) is run by nobody but the builder; nothing in CI runs it. Fine
   under the ticket, but it is evidence only for the builder's machine.

Changed files with no item needing them: none found. The `monitor.py` and `seen_to_fail.py` changes (marker honoured),
`services/runner/*` and `.claude/settings.json` serve the restart, hold and alarm-at-session-start items.

## Workflow observations

Four rounds went on one clause that no checker could prove here; the move rule solved it at round 4.
