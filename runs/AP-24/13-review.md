---
ticket: AP-24
stage: review
role: reviewer
result: merge
commit: f811f37ff3d655059c5da56499a1824a57043407
model: sonnet
tokens_out: total 35885
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The deploy, its units, the stand-in page, the health check, the rollback, the record and the docs are in and match the
ticket. I ran the stubbed suites and the board check myself; all pass. The live-manager run was not repeated by me, but
no production code changed after the commit it ran on. No blocking finding.

## What was done

Read the ticket, the diff against `base`, and `runs/AP-24/11-build.md`. Ran the tests. Checked each item against the code
and the build record's evidence.

## Definition of Done

| Item | Proof |
|---|---|
| One command, default newest `main`, refuses non-`main`, restarts only what changed | `infra/prod-server/deploy`; `test_deploy.py` (84 tests OK, run by me, 319 s); build record: 105 of 105 mutations caught (not re-run by me) |
| No credential to read the repository | `deploy` line 206: `credential.helper=` empty and `core.askPass=/bin/false` on network calls; line 380 refuses an address that carries a name or a credential; tests for both |
| By itself within ten minutes; a merge during a deploy is taken after it ends | `agent-percent-deploy.timer` (five minutes), lock tests `ByItself.*` in `test_deploy.py` |
| Push from the server waits for the login | No push code added; the request `admin/requests/2026-12-14-foreman-github-login.md` is named in the infra README |
| `public-check`, `downtime`, `results-check`, `show-checkout` hints | Build record table and the README; test deploy record shows their output |
| Only the lab named by the show's settings | `Names.*` tests; live suite refuses any call that names `agent-percent-lab`; the live show's unit and lab were unchanged before and after every run (build record) |
| Disk hold: no build, no pull; prune of own images after success | `Hold.*` stubbed tests; labelled prune only, never `-a`; the build record says live step 12 checked it on the real daemon |
| `deploy install`, idempotent, real user manager, seen to fail | Stubbed `Install.*` here; live run 5 on the real user manager with test names (build record); the steps are written in `infra/prod-server/README.md` |
| The page says "being updated" and returns by itself | `services/web/live/updating.py` (stand-in), `serve.py` and `index.html` changes; socket unit holds the port; live run: 0 failed samples at every switch (build record) |
| An idea is never lost silently: wait up to a limit, otherwise cut off, with the reason | `test_deploy.py` cases for within and past the limit; mutations caught per the build record; `services/runner/agent/agent.py` and `services/runner/show` changes |
| Health check of four parts, each seen to fail | `deploy` health code; the tests fail each part; the mutation list covers each |
| Rollback by itself, never retries the failed commit, shows as an alarm | `Rollback.*` tests; `deploy brief` is added to the SessionStart hook in `.claude/settings.json` |
| One public record per deploy with no private values; a test value of each kind is refused | `test_deploy.py` private-value cases (login, host, path); `SECRET_LOGIN` case; the record is held to a fixed set of fields |
| `docs/workflow.md`, the `finish` skill and the foreman README say how stage 12 runs | Diff of all three; they agree with each other |

## Evidence

- `python3 -m unittest test_deploy` in `infra/prod-server`: 84 tests, OK, 319 s. CI timeout for the new job is 12 minutes, so it fits.
- `python3 -m unittest test_monitor` in `infra/monitor`: 73 tests, OK.
- `python3 tools/board.py validate`: board is valid, 51 tickets.
- Diff since the commit of the last live run (83d883e) outside `runs`, `board` and `admin`: only `infra/prod-server/test_deploy.py`, `infra/prod-server/test_deploy_live.py` (test-only), `docs/workflow.md` and `STATUS.md` from the merge of main. `deploy` and `services/` are unchanged, so the live run still counts for that code. The run was on the same machine.
- Grep of the added lines for home paths, tokens, addresses and e-mails: only `127.0.0.1` and `example.com` test values.
- I tried to run `deploy brief` and `deploy deploy <bad commit>` directly on this machine. The auto-mode check blocked it, because it would act on the real service manager. I did not work around it. The refusal of a commit not on `main` is covered by the stubbed tests.
- I did not re-run `seen_to_fail_deploy.py` (105 mutations) or the live suite. They need the real user manager and a long time. I rely on the build record for them.

## Findings

No blocking findings.

Notes:
- `infra/prod-server/test_deploy.py` takes about five minutes on this machine. It is about 40 % of the CI job's limit. A loaded runner could get close, so the limit may need to rise later.
- `runs/AP-24/11-build.md` has an empty `commit:` line, with a comment saying why. The template asks for it on compliance, review and test records only, so this is acceptable.

## Decisions and open points

The first deploy against the live show, the monitor's cost and its timer after a restart are AP-46's, as the ticket says.

## Workflow observations

The review could not run the deploy command, because on this machine it acts on the real user manager. A read-only mode such as `deploy brief` against a scratch directory would let a reviewer try the command by hand.
