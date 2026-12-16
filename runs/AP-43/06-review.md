---
ticket: AP-43
stage: review
role: reviewer
result: merge
commit: 7f47eacb594df03f9bb4e5f06c06d58595ddf691
model: 
tokens_out: total 40049
started: 2026-12-16
ended: 2026-12-16
---

## Summary

All four Definition-of-Done items are proven. I re-ran the three test files, the board check and the private scan, and
tried the new scripts on inputs the tests may not cover. No blocking finding; two notes.

## What was done

Read the ticket, the diff `base...HEAD` (without `runs/`), `04-build.md`, and the nine faults in `runs/AP-42/01-plan.md`.
Nothing running on the server was touched, and `show-checkout` was not run.

## Evidence

Definition-of-Done items:

1. F1 to F9 fixed or answered: the build record's table matches the diff. F1 `show think 0` plus the `agent.pid` command
   line. F2 `public-check`. F3 `downtime`. F4 and F5 `show-checkout`. F6 `show-log` and `sed` of `$HOME`. F7 `results-check`.
   F8 the exact hook command. F9 the literal `31feace`. Proven by the diff and the tests below. The stand-in run is the
   builder's, on the build commit, and is claimed only for command lines.
2. F4 and F5 tests: `test_show_checkout.py` ran 24 tests OK (5 new). The diff shows the refusal sits after the
   local-changes check and before fetch, build and `systemctl`. The builder's record says each was seen to fail on a broken
   copy (the `if false` version and the removed move branch). I did not repeat those runs; the tests assert the right things.
3. No public name or home path: `test_readme_commands.py` ran 3 tests OK. It runs each README command with stubs and a test
   name, and fails on an unlisted command, an unused rule, a `/home/` path, or a hook command that differs from
   `.claude/settings.json`. The builder lists 23 broken copies seen to fail. `public-check` and `show-log` read the settings by `sed`, never source them.
4. Downtime and results checks: `test_checks.py` ran 22 tests OK. By hand I tried the following.
   - `downtime`: a 502 and a 000 as two outages, plus a midnight log, gave "6 seconds down in 2 outages". A log ending down
     exited 1. A missing file exited 2.
   - `results-check`: it passes when the best attempt is in the whole story. It fails with a changed `best.json`. It fails
     with a missing one.
   - `public-check`: with a curl stub that prints the name to stderr, the output was only `000`. With no settings file it
     printed "name not set" and exited 2.
   The `results-check` window independence is tested with 0, 500 and 3000 appended events.

Other checks: `python3 tools/board.py validate` gave "board is valid: 44 tickets". The private scan found nothing, but
its private list is empty on this clone, so names are checked by pattern only. The diff holds no secret, no home path
and no real host name. Every changed file is needed: the scripts, their tests, the README, CI, the ticket move, and the
two AP-24 items the decider required. CI on the branch is not yet seen (the builder says so); it runs the same commands.

## Decisions and open points

Findings:

- Note, `infra/prod-server/downtime`, the "still down" message: it prints "(1 outages so far,  seconds before the last)",
  with an empty number and bad grammar when the total is still unset. Seen by running it on a log of 200 then 000. Only cosmetic.
- Note, `infra/prod-server/results-check`: a `best.json` that exists in the old folder but not in the new one is reported
  twice (once as a missing file, once as not in the story). Harmless and the safe direction.

Not proven here: the cutover on a live service. The README says so, and the cutover ran once in AP-42.

## Workflow observations

None.
