---
ticket: AP-40
stage: review
role: reviewer
result: merge
commit: 8c077b14aca93d2b75217549183efa3883ca0fbb
model: claude-sonnet-5-5
tokens_out: total 37412
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Second review, after the test. The code is unchanged since 1a689eb (`git diff 1a689eb HEAD` touches only `runs/AP-40/13` to `15`). All 19 items are proven or, where the ticket itself moved them (cost over an hour, timer surviving a restart, page line), proven as far as AP-40 can and the remainder is word for word in AP-24, AP-25 and AP-32. No blocking finding.

## What was done

Read the ticket (in-review), `08-plan-decision.md`, `14-review.md`, `15-test.md` and the diff. Re-ran the suites here, one at a time, with nice. Checked the deviation of the test against condition 1.

## Definition of Done

| Item | Proof |
|---|---|
| Script measures every part | `test_monitor.py` 63 OK here; `measure` exercised by the tester on a scratch state (15-test case 29) |
| Intervals written; own user; one configuration file | tests and mutations; `thresholds.toml`; no administrator calls |
| Thresholds and starting values | one file `infra/monitor/thresholds.toml`; tests of each value; mutations caught |
| Alarm text, clearing recorded | tests; 15-test cases 14, 25 |
| Hold at critical: no film, no build | stand-in tests (116 show tests OK here) and now the real `show start` under a real hold (15-test cases 1 to 5): refused with no image, then ran from the image it had (id unchanged), no complete film while held, film 6 s after the lift, page 200 |
| Clean-up order, keeps what it must, no film deleted | tests, mutations, 15-test cases 12, 27 |
| Clean-up recorded | tests |
| Not enough or not ours: alarm for a human only | tests; 15-test cases 13, 28 |
| Page critical: one restart, second raised | tests; 15-test case 23, 24 |
| Session brief first | `SessionStart` hook in `.claude/settings.json`; `brief` tests; 15-test cases 13, 30, 35 |
| One request per condition | tests; 15-test cases 13, 31 |
| Nothing private in alarms, lines, requests | known-value tests, mutation caught; 15-test case 16; grep of docs and infra/monitor finds only the loopback page URL in the config |
| ntfy one message per change, nothing identifying, push off without topic | tests with local stand-in, mutations; 15-test case 17 |
| Failed push does not stop, retried a few times, counted | tests; 15-test case 18 |
| History cap 20 MB, thinned | tests, mutation; 15-test case 19 (max 1.3 MB over 5 days of rounds, seeded 30 MB) |
| Logs rotate under the cap | tests, mutation |
| Units and install steps written | `infra/monitor/*.service`, `*.timer`, `README.md`, `infra/README.md`; installing and the cost measure are AP-24's (moved word for word) |
| Described in docs | `docs/monitoring.md` read; no address or host path |

Not proven here by design and not an item of this ticket now: the monitor's cost over an hour, the installed timer (AP-24), the page line (AP-25, AP-32).

## The test's deviation from condition 1 of `08-plan-decision.md`

Condition 1 asked for `docker build --network none` of the branch's `services/runner/lab`, and said that if the build fails (cache miss, no network) the real run stops there and items 6 and 7 rest on the stand-ins. The tester tried exactly that, it failed at the apt layer, nothing was written, and the tester then went on with an image built `FROM` the live image plus the branch's own `COPY`, `ENV`, `WORKDIR` and `CMD` lines. The Dockerfile is not in the branch diff, so the real build would add only the `COPY` layer on top of the same base. The record shows the hold check inside the image (count 1, live image 0) and `film.py` byte-equal to the branch. Verdict: it strengthens the proof, because the plan allowed stopping at stand-ins and the real run went further; it weakens nothing the hold depends on. The one residue is that the exact Dockerfile was not rebuilt, which matters only to a later build, and the show's start itself ran no build.

## Evidence

- `nice python3 infra/monitor/test_monitor.py`: 63 OK. `nice python3 services/runner/test_show.py`: 116 OK. `nice python3 infra/monitor/seen_to_fail.py`: 66 mutations, 0 not caught (the "FAILS" lines are the mutants being caught). `python3 tools/board.py validate`: valid, 44 tickets. `git status` clean after the runs.
- Checked the run of 15-test against the conditions: preconditions measured (4.7 GB home, 1.6 GB tmp, 1.89 GB memory, load 3.4); test name, port and state folder set inline; live page, unit, container start time and image id unchanged before and after; home free unchanged; no `docker pull` in AP-40 code (grep in the record). The 200 MB growth of `/tmp` is outside the 100 MB figure of condition 5; the tester disclosed it and attributed it to other tenants; it is `/tmp`, not the home disk, and the record's own files were removed.
- I started no show, container or image build.

## Findings

- note: `runs/AP-40/15-test.md`, condition 5: `/tmp` used grew by about 209 MB during the run, over the 100 MB figure, with no attribution found. Disclosed and not on the home disk.
- note: `15-test.md` case 21: a world-readable topic file is accepted (only a file others can write is refused); the topic may be public by decision, so not a fault.
- note: `STATUS.md` says AP-40 is in progress while the ticket is in review; the merge settles it.
