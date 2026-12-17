---
ticket: AP-24
stage: test
role: tester
result: pass
commit: 7b25d255eb3fb2dadf4fe6664ed61faa32ad1200
model: claude-sonnet-5-5
tokens_out: total 101051
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Pass. The builder's suites (144 tests) pass on this commit, and 33 cases of my own (about 60 subcases) hold in worlds
with a stubbed `systemctl` and `docker`. Four mutations of the deploy were each caught by my cases. The install clause
for the real user manager is moved to AP-49 and is not tested or listed as open here.

## What was done

Read the ticket and the diff. Ran the suites of the builder. Wrote my own cases on the builder's `World` class (a bare
origin, a test checkout, stubs, a page on a loopback port) outside the repository, and ran them. Mutations ran on
copies of the tree. Nothing was written to the live user manager, the live docker objects or the live checkout.

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | `test_deploy`, `test_readme_commands`, `test_checks`, `test_show_checkout` on this commit | all pass | pass, 144 tests |
| 2 | `deploy` with no argument, then again | newest `main` taken; second run changes nothing | pass |
| 3 | A commit of a side branch, its name, `origin/side`, `--help`, `-x`, `--upload-pack=...`, `$(id)`, `a;b`, 500 characters, `../../etc`, `HEAD~1;rm` | refused (exit 2), checkout unchanged, no restart | pass (11 inputs) |
| 4 | An empty argument `""` | refused or the default | note: taken as the default, deploys the newest `main`; harmless, the timer never passes it |
| 5 | A tag on `main`, with a newer commit after it | the tag is deployed | pass |
| 6 | The monitor holds (marker of the show) and the lab's files changed | no build and no pull; plain words | pass: exit 3, "the disk is nearly full: the resource monitor holds image builds and pulls..." |
| 7 | The running checkout's monitor fails (exit 1), then a lab change | counts as a hold: no build | pass |
| 8 | Mutation m1: the hold check made to always say yes | cases 6 and 7 fail | caught |
| 9 | Test names beside the public ones; all docker and systemctl calls read | no call names `agent-percent-lab` or a public unit | pass |
| 10 | Test mark with the public names, and the show mark with test names | refused, no docker call | pass (2) |
| 11 | Each health part broken one at a time: wrong marker, wrong commit, story not JSON, picture missing, picture not a picture, page too slow | health fails, rollback (exit 1) | pass (6) |
| 12 | `deploy health` by hand with the container stale, missing, stopped, and the page down | exit not 0, the failing letter shown | pass (4) |
| 13 | A broken commit after a good one | rolled back to the good one, the open alarm shows in `brief`, later `auto` runs never retry it (no new restart) | pass |
| 14 | Mutation m4: the failed list not consulted by `auto` | case 13 fails | caught |
| 15 | The rollback's own check fails too | critical alarm, nothing more tried, `auto` does nothing | pass |
| 16 | `failed` and `good` files with non-UTF-8 bytes, 5000-character line, `../../etc` | deploy still runs | pass |
| 17 | A running idea that ends within the limit, and one past it | waited for ("ended"); cut by the deploy ("cut") | pass; the agent's own record of the cut idea (reason "Cut off by an update.") was read in `agent.py`, not run with a model (by reading) |
| 18 | Two `auto` runs at once | one runs, the other exits 4 "another deploy is running" | pass |
| 19 | The origin does not answer | exit 5; no private value in the output | pass |
| 20 | Known secrets (host, home path, address, login, token line) in error text of the stubs; every output, record and `brief` scanned | none reaches an output | pass |
| 21 | `deploy install`: eight units with test names, no `@CHECKOUT@`, settings file mode 600, `daemon-reload`, `enable --now` for both timers | as listed | pass |
| 22 | `install` twice; a damaged unit file | second run changes nothing and reloads nothing; the damaged file is rewritten | pass |
| 23 | `install` with the public names under the test mark | refused, no unit written | pass |
| 24 | Mutations m2 (monitor timer not enabled) and m3 (no `daemon-reload`) | case 21 fails | both caught |
| 25 | `systemd-analyze verify` on the rendered test units | note only | the units parse; the only complaint is that the test checkout has no `show` script (the world's checkout is a stub) |
| 26 | `docs/workflow.md`, the `finish` skill, the foreman README, board validation | stage 12 described, no "until a deploy stage exists", board valid | pass by reading; `board.py validate`: valid, 51 tickets |

| 27 | Only what changed restarts: a change in `docs/`, one in `board/`, one in `services/runner/` | the first two restart nothing (group `nothing`); the third restarts the show (group `show`) | pass (3) |
| 28 | Reading needs no credential: the git calls' environment; then the origin address set to one with a name and a password | prompt off and askpass `/bin/false`; the address refused (exit 2) and the password not printed | pass |
| 29 | By itself: a stubbed tick (`auto`) while a deploy runs, a merge made during it, a second `auto` during it, a third after it | the second ends at once (exit 4); the merge is not taken by the running deploy; the third `auto` takes it; the timer unit reads `OnCalendar=*:0/5` with `Persistent=true` and the service calls `auto` | pass. Not shown: the real timer firing within ten minutes (needs the real user manager; the clock rule is read from the unit file, by reading) |
| 30 | Pushing: no `git push` in any file of `infra/prod-server/` (except tests); the README names the foreman's login request as the wait; the request file exists | no push; recorded as blocked in the README | pass, by grep and by reading (the "recorded as blocked" is a README sentence, not a state) |
| 31 | The three checks in a test deploy's record (after `deploy install`, a stubbed `curl`) | `public_check` 200, `downtime_seconds` a number, `results_check` ok; a stubbed 502 is recorded as 502 | pass. Without `install` (no settings file) `public_check` is null: the real server has the file after `install`, so a note |
| 32 | Images after a deploy: a deploy that worked, a failed one, and one under a hold marker | one `image prune --force --filter label=agent-percent.project=1`, with no `--all`, after the worked deploy; none after a failed one; the prune also runs under a hold (it frees disk, builds nothing) | pass |
| 33 | The page during a restart (the stub unit takes 3 s; the page sampled every 0.2 s) | "being updated" with a refresh tag appears, no 5xx, last answer is the page again | pass (22 answers, one dropped connection while the page unit stopped, which the stub does as a gap). Not shown here: the real `serve.py` under the real manager, that is AP-46 |
| 34 | The cut idea: `away()` of the real agent with and without the `updating` marker; a cut idea written to the notes; a new `Agent` reads them; the page's `index.html` text for an abandoned idea | reason "Cut off by an update." with the marker, "The maintainer left." without it; the next agent's state text holds "Given up: Cut off by an update."; the page prints "Given up: <why>" | pass (the page part by reading the script, not in a browser). Seen to fail: without the marker the reason differs |
| 35 | The record's fields in a good and a rolled-back deploy | started, before, after, target, group, restarted, `updating_seconds`, health a to d, and `rollback` with `to` and its own health a to d | pass |

Cases run: 35 rows. Failed: 0.

## Decisions and open points

- The install proof on the real user manager moved to AP-49 (`runs/AP-24/21-decision.md`); not run and not counted here.
- Row 4 is a note.
- What only the live show can prove is AP-46's.

## Workflow observations

My first cases failed because of my harness (a `how` dict the page reads is not the file `set_how` writes). Reading
the builder's helpers first would have saved a round.
