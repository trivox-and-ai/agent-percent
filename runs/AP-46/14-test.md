---
ticket: AP-46
stage: test
role: tester
result: fail
commit: a7a9190c2c2ed96082695148486527496e2e9e93
model: sonnet
tokens_in:
tokens_out: total 47414
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Result `fail`, on one item: **F4's "the live page answers at every sample" is not met.** The poll has 5 samples of `000`
(14:12:24 to 14:12:28 UTC), 1 outage of 5 s, at the first restart by `show-checkout`. This is the outage the plan decision
foresaw (ruling 1(d), condition 12): F4 is judged as worded until the maintainer answers
`admin/requests/2026-12-17-ap46-f4-cutover-outage.md`, so it is recorded as not met with its figure and not ticked. The rest
of F4 (timers listed, `downtime` figure in the record) holds. F1, F2 (without the moved restart clause), F3, F5 and F9
hold on my own recomputation. The heavy slot was not held: no browser, container or show was run; the live show was only
read.

## Evidence

Live reads used `systemctl --user show/list-timers/is-enabled/is-active`, `journalctl --user`, `curl` to the page's local port
and `show-log` into a private file of my own (deleted after scanning). Nothing on the server was changed. No env file was
opened. The public-name count of the `show-log` scan was not run, because the script that prints it reads the show's
private settings; the host, home-path, address, `@` and secret-word counts were run.

| # | Item | Case | Expected | Happened |
|---|---|---|---|---|
| 1 | F4 | `downtime` on the poll's codes (`poll.log`, two columns) | the builder's 5 s in 1 outage, 789 samples | `5 seconds down in 1 outage, 789 samples`, rc 0 |
| 2 | F4 | count codes in `poll.log` | all samples `200` for the clause to hold | 759 `200 page`, 21 `200` (old page), 4 `200 updating`, **5 `000`** (14:12:24 to :28). **Clause not met** |
| 3 | F4 | cross-check the outage with the show unit's journal | outage inside Stop and Start | journal: `Stopping` 14:12:23, `Stopped` 14:12:24, `Starting` 14:12:25; outage 14:12:24 to :28, page back by 14:12:29. Agrees |
| 4 | F4 | the poll starts before the first step and ends after the last | first sample before 14:12:20, last after 14:23:30 | first 14:12:03, last 14:25:36. Holds |
| 5 | F4, F2 | `list-timers` on the live user manager | deploy and monitor timers listed | both listed, next/last times current (the monitor ran at 16:12:01, the deploy at 16:10:04). Holds |
| 6 | F2 | `is-enabled`, `is-active`, `Persistent`, `Linger` | enabled, active, Persistent=yes, Linger=yes | `enabled active` for both timers; `Persistent=yes` x2; `Linger=yes`. Holds |
| 7 | F2 | the install is written for AP-23 in `infra/` | steps present | `deploy install` and the README exist in `infra/prod-server/`; by reading |
| 8 | F5 | samples in the deploy's window 14:20:02 to 14:23:30 that are not `200 page` or `200 updating` | 0 | 0. Four `200 updating` at 14:20:05 to :08, then `200 page` |
| 9 | F5 | probe log of the deploy against the poll | same 4 s | 204 samples, 200 x `200`, 4 x `503` at the same seconds; deploy record `updating_seconds: 4`, `downtime_seconds: 4`. Agrees |
| 10 | F5 | `downtime` on `first-deploy-probe.log` | the record's 4 | `4 seconds down in 1 outage, 204 samples`. Agrees |
| 11 | F5 | the page came back by itself | head = started on the new commit | `/deploys` first line: `deployed`, rollback null, health a to d `pass`; the page still answers `200` with `X-Agent-Percent: page` now. Holds |
| 12 | F3 | `/deploys` on the live page, first record | `public_check` 200, `downtime_seconds`, `results_check` | `/deploys` serves the same first record as `first-deploy.jsonl`: 200, 4, `ok`. Holds. The record notes AP-53 was not yet in |
| 13 | F3 | `step1.out` hints of `show-checkout` | no public name or home path | one line, home written as `~`; no host, no path. Holds |
| 14 | F3 | `downtime` run on bad input (wrong shape, empty, junk, log ending down) | refusal or "still down" | junk rc 2, empty rc 2, log ending down `still down`, rc 1; the 3-column raw poll rc 2 (so the poll must be cut to two columns, as the builder did). Behaves as documented |
| 15 | F1 | sum `f1-monitor.txt` | 18.086 s, 0.502 % | 60 runs, 18.086 s, 0.502 %, max 0.834 s. Agrees |
| 16 | F1 | the check must fail on a heavier input | over 1 % when a 40 s run is added | 1.613 %, fails as it should |
| 17 | F1 | 60 rows against the journal | 60 `Finished` lines in 15:00 to 16:00 | 60 `Finished`, 60 distinct minutes in the file. Agrees |
| 18 | F1 | the plan's "Consumed" grep | the builder says it finds 0 | 0 in the hour: confirmed, so the method change (per-run `CPUUsageNSec`) is needed; the journal gives run counts only, not CPU (condition 11 cannot be met as worded; I recomputed from the file and the count instead) |
| 19 | F1 | my own sampling of `CPUUsageNSec` over about 2 min | per-run CPU near 0.2 to 0.4 s | runs of 0.315, 0.260, 0.234 s (and one in progress). Same order as the 0.30 s mean in the record. Not an hour of my own; the hour is the builder's, checked as in 15 to 17 |
| 20 | F1 | no model call: search `infra/monitor/monitor.py` for a model client | 0 hits | 0 hits |
| 21 | F9 | `show-log 200` into my own private file, scan | no host, public name, home path, private value | 95 lines, rc 0: host name 0, home path 0, `/home` 0, secret-word 0, `@` 0; addresses: 4 x `127.0.0.1` (loopback, public). The journal's host column reads `host`. Public-name count not run (see above). Holds |
| 22 | cond. 12 | `Credentials` tests in `test_deploy.py` (including `test_reading_runs_without_a_prompt_or_a_credential_helper`) | pass | 2 tests OK. Proves nothing for AP-46's Definition of Done, as the decision says |
| 23 | all | `test_checks.py` | pass | 58 tests OK |
| 24 | diff | the change outside `runs/` | only the board move | `board/backlog/003-AP-46.md` to `board/in-review/001-AP-46.md`, 2 lines. No code changed |
| 25 | live | the live page now | `200` | `200`, `X-Agent-Percent: page`; the deploy has taken 5 more merges by itself since (`/deploys`), `result: deployed`. Holds |

## Decision conditions for the tester

- Condition 9: done as listed (read-only live commands; `show-log` into a private file of my own, scanned, deleted).
- Condition 10: F4 outage lies between the unit's Stop and Start (case 3). F5 agrees with the probe log, the record and
  `downtime` (cases 8 to 10); no `000` in the window.
- Condition 11: not met as worded (case 18): the journal has no CPU lines for runs this short. Recomputed from the
  committed rows and the journal's run count, with the seen-to-fail row (cases 15 to 17).
- Condition 12: F4 recorded as not met with its figure (5 s, 1 outage); the code fact for the F7 move is confirmed
  by case 22.

## Failures

- **F4, "answers at every sample"**: 5 samples of `000` in 1 outage at `show-checkout`'s first restart. Kind: the first
  switch of the show by a script that has no stand-in yet. The only member is this one switch; later restarts by the
  deploy gave `200 updating` (case 8). The close waits for the maintainer's answer to request A; if the answer changes
  the wording, F4 is judged again by the new wording.

## Not run

Nothing in the Definition of Done was left unrun. The one limit: an hour of my own sampling for F1 (case 19 is two
minutes), and the public-name count in case 21.
