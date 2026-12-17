---
ticket: AP-46
stage: build
role: developer
result: done
commit:
model: opus
tokens_out: total 75000
started: 2026-12-17
ended: 2026-12-17
---

## Summary

The rolling release is on. The show's checkout went from 12aa399 to AP-24's merge `f51c323`, `deploy install` put in
the deploy's and the monitor's timers, and at 14:20:02 UTC the deploy timer took the newest `main` (`4180397`) by
itself: group `show`, no lab build, health parts a to d `pass`, `public_check: 200`, `results_check: ok`, result
`deployed`. AP-21's header, AP-27's screens and AP-28's Lab list are now on the live page. Every later merge to `main`
reaches the page by itself within about ten minutes.

**Measured outage for viewers:** 5 s with no answer in 1 outage, at step 1 (`show-checkout`, 14:12:24 to 14:12:28 UTC),
before any stand-in existed. In the first deploy by the timer, the stand-in answered `200 updating` for 4 samples
(14:20:05 to 14:20:08). No sample timed out or failed, and the page came back by itself.

**F4's "answers at every sample" did not hold:** 5 samples of `000` in step 1, as the plan's finding 1 said they would.
F4 stays unticked until the maintainer answers `admin/requests/2026-12-17-ap46-f4-cutover-outage.md` (decision
ruling 1(d)).

**One method changed: F1.** The plan's `journalctl … | grep Consumed` finds 0 lines for the monitor. systemd writes its
"Consumed … CPU time" line at info level only for runs over its mention-worthy thresholds (about 1 s of CPU), and a
monitor run uses about 0.3 s. A sum of 0 lines would be a false pass, so F1 is measured from systemd's own per-run
accounting instead (`CPUUsageNSec`, step 6). As a result, condition 11's "recomputed from the journal itself" cannot be
met as worded. **F1's figure: 60 runs, 18.086 s of CPU from 15:00 to 16:00 UTC, which is 0.502 % of one core** (budget
1 %).

No stop condition fired. No rollback was needed. No Bug was filed.

## Step 0. Before anything changed (from 14:11 UTC)

| # | Result |
|---|---|
| 0.1 | The coordinator gave this build the heavy slot; no other heavy job ran |
| 0.2 | `merge-base --is-ancestor f51c323 origin/main`: `0` |
| 0.3 | show's checkout `12aa3999be49…`, `agent-percent-show` `active`, `show check`: allowed |
| 0.4 | `0 timers listed` (the failing half of F2's and F4's timer check) |
| 0.5 | 4197 MB free (stop rule 3500 MB); 0 unreadable entries in `results/` |
| 0.6 | condition 2's command exactly (`systemd-run --user --wait --pipe --quiet -p Nice=5 /bin/sh -c '…'`), exit 0; `step0-6.out` scanned `0 0 0`; `name=rootless` **present**; `docker` found at `/usr/bin/docker` with the unit's `PATH` |
| 0.7 | only the `--ideas` option was read (condition 3): `agent.pid` names a process that no longer runs; 0 processes with `--ideas` and 0 with `show think` (counts). The coordinator started no `show think` run from 0.7 to the end of step 3 |
| 0.8 | `config --local --get-regexp credential`: nothing printed, exit 1; scope count `4 global` (evidence for AP-23) |
| 0.9 | evidence folder `~/.local/state/agent-percent-AP-46/` created, mode 700 (before 0.6, as condition 2 asks) |
| 0.10 | poll started 14:12:03 UTC; first lines `200` with no kind (12aa399's page sends no `X-Agent-Percent`) |

**The scan.** The plan's three counts (public names, `uname -n`, the home path) were run by one small script. 12aa399
has no `infra/prod-server/public-name`, so until step 1 the script used the worktree's copy, which reads the same
`~/show.env`; it printed 1 name. Seen to fail: on a copy of `step0-6.out` with one line of each planted value it gave
`1 1 1`, and the copy was removed. Every file named below was scanned `0 0 0` before it was read or committed.

## Step 1. `show-checkout f51c323…` (14:12:20 to 14:16:48 UTC)

- Exit `0`. `step1.out` scanned `0 0 0` (F3's "hints of `show-checkout`"): one line, "The show runs from
  ~/show/agent-percent at f51c323 on main (before: 12aa399)." The home is written as `~`.
- Checkout `f51c323d…`, `show check` allowed; the page `200 page`; `/version` `head` and `started` = `f51c323…`.
- Lab image label `agent-percent.lab-tree` = `9710c11c…` = `f51c323:services/runner/lab`. The stop did not fire.
- Free space: 4196 MB before, 4223 MB after (+27 MB; no image was built from scratch).
- **Outage** (condition 6): the poll has 5 samples `000`, 14:12:24 to 14:12:28. That is 1 outage of 5 s. The show
  unit's journal (host column removed, scanned): `Stopping` 14:12:23, `Stopped` 14:12:24, `Starting` 14:12:25. The page
  answered again from 14:12:29. The oneshot unit reached `active` at 14:16:47, after `show start`'s labelled build; the
  page answered through that build. 1 outage and under 60 s, so no Bug of `show-checkout`.
- Poll counts from 14:12:20 to 14:16:48: 249 `200 page`, 4 `200` (12aa399's page, before the stop), 5 `000`.

## The first deploy's expected group (recomputed just before step 2, 14:17 UTC)

`origin/main` = `4180397a…`. `git diff --stat f51c323 origin/main -- services/runner/lab`: empty. The other changed
paths are under `infra/prod-server/` (scripts and tests, no `.service` or `.timer`), `services/runner/` (tests and the
seen-to-fail helpers) and `services/web/`. By the deploy's `changed()` rule that is group **show**, lab unchanged (no
build), units unchanged. The deploy's own record agreed.

## Step 2. `deploy install` (14:17:39 to 14:17:42 UTC)

- Exit `0`; `step2.out` scanned `0 0 0`. It printed: settings written, **1 of 3 values**, mode 600; units installed
  (show, page socket and service, updating, deploy service and timer, monitor service and timer); "timers enabled;
  Linger=yes".
- "1 of 3" and not the plan's "3 of 3": `~/show.env` holds `AGENT_PERCENT_HOST` and no `LAB_NAME` or
  `AGENT_PERCENT_PORT` (key names only were listed), so those two take the deploy's public defaults (`agent-percent-lab`,
  8018). It is correct for the live show and is not a fault.
- *(read)* `list-timers` shows both timers (deploy, monitor); `is-enabled` prints `enabled` twice; `Linger=yes`;
  `~/deploy.env` mode `600`; `agent-percent-page.service` `inactive`; the poll stayed `200 page`.

## Step 3. The first deploy, by the timer (14:20:02 to 14:23:30 UTC)

The builder only watched. The timer fired at 14:20:00 (`OnCalendar=*:0/5`), 2 min 18 s after the install.

- Samples of the deploy service every ~10 s: `inactive` at 14:20:00; `activating`, `TasksCurrent=3` at 20 samples from
  14:20:10 to 14:23:25 (the failing half of the cgroup check, for AP-56); `inactive`, `[not set]`, `Result=success` at
  14:23:35.
- The deploy's record (`runs/AP-46/first-deploy.jsonl`, the only line of `deploys.jsonl`; `/deploys` serves the same):
  `before` f51c323, `target` = `after` = 4180397, `group: show`, `restarted: [page, show]`, health a, b, c, d `pass`,
  `checks: {public_check: 200, downtime_seconds: 4, results_check: ok}`, `updating_seconds: 4`, `free_mb: 4425`,
  `image_mb: 912`, `result: deployed`, `rollback: null`.
- The deploy's probe log (`runs/AP-46/first-deploy-probe.log`): 204 samples, 200 × `200`, 4 × `503` (14:20:05 to
  14:20:08). The probe counts the stand-in as 503 by design (`deploy`, `Probe`'s docstring), so its "4 seconds down in 1
  outage" is the 4 seconds of the stand-in, not 4 seconds with no answer.
- **F5 from the builder's poll:** from 14:20:02 to 14:23:30, samples that are not `200 page` or `200 updating`: **0**.
  `200 updating` at 14:20:05, :06, :07, :08: the same four seconds as the probe's 503s. `200 page` from 14:20:09 on.
- After: `/version` `head` = `started` = `4180397…`; `agent-percent-page.socket`, `.service`, `-updating.service`:
  `active active inactive`.
- The live page: `/` `200 page`, byte-identical to `main`'s `services/web/live/index.html` (AP-21's nav and AP-27's
  `data-screen` screens on it); `/board` (AP-28's branch) `200`; `/story` `200`.
- Poll stopped at 14:25:36 by its pid, two minutes after the deploy ended.

**Whole poll** (`runs/AP-46/poll.log`, 14:12:03 to 14:25:36): 789 samples: 759 `200 page`, 21 `200` (12aa399's page),
4 `200 updating`, 5 `000`. `downtime` on its codes: **5 seconds down in 1 outage, 789 samples**. The poll loses about 1
sample in 30 to the 1 s sleep plus `curl` time, so the poll has gaps but no missed outage longer than 1 s.

## Step 4. `show-log 200`, read off air (F9)

Exit `0`, 91 lines, scan `0 0 0`. Private-value counts: token-like 0, `@` 0, words (token, secret, password, key=,
authorization) 0, addresses **4**. All four are `127.0.0.1`, the loopback, at lines 5, 12, 19 and 26: the show's own
"The show is on: http://<loopback>:8018" line. The loopback address and the port are public in the repository. Only
then was the file read, off air (no stream exists). Found: **no host name** (the journal's host word is replaced by
`host`), **no public name**, **no home path**, **no private value**. No Bug. `show-log.txt` is not committed.

## Step 5. AP-43's checks by hand (F3)

- `public-check`: prints `200`, exit 0, scan `0 0 0`.
- `downtime` on the poll's codes: `5 seconds down in 1 outage, 789 samples`, scan `0 0 0`.
- `results-check`: the deploy's own, `ok` in step 3's record. AP-53 (the snapshot that skips unreadable files) was
  **not** merged at the deploy; 0 entries were unreadable at step 0.5.
- The heavy slot was released at 14:26 UTC. Free space then: 4209 MB.

## Step 6. F1: the monitor's hour (light)

The hour: **15:00:00 to 16:00:00 UTC**, the first whole hour after the install at 14:17:42.

**Why the plan's extraction was not used.** `journalctl --user -u agent-percent-monitor.service -o cat --since
"2026-12-17 15:00:00" --until "2026-12-17 16:00:00" --utc | grep -c Consumed` gives **0**, while the same window has 60
`Finished` lines. systemd logs a unit's "Consumed … CPU time" at info level only when the run passes its mention-worthy
thresholds (about 1 s of CPU). No monitor run came near that (the largest was 0.834 s). Summed, the plan's method would
say 0 s, which is a false pass. The deploy's run (above the threshold) does have its line, which shows the logging itself
works.

**Method used.** systemd keeps each oneshot run's CPU time in the unit's `CPUUsageNSec` property until the next start. A
detached loop of the builder's read it every 15 s with `systemctl --user show agent-percent-monitor.service -p
ActiveState -p ExecMainStartTimestamp -p CPUUsageNSec --timestamp=utc`, kept only samples taken while the unit was
`inactive` (a run that had ended), and wrote `start cpu_ns`. One row per distinct start is kept (the last sample wins).
The sum of the CPU seconds is divided by 3600 s and multiplied by 100, which is the % of one core. Pass: at most 1 % (36 s).
The loop is not part of the monitor and does not count in its cgroup. It ran from 14:27:36 to 16:01:30 and ended by itself.

**Result** (`runs/AP-46/f1-monitor.txt`, 60 rows, scanned `0 0 0`, all private-value counts 0):

| Figure | Value |
|---|---|
| Runs in the hour | 60 (60 distinct minutes; the journal's `Finished` lines in the same window: 60; failures: 0) |
| CPU of the monitor | **18.086 s** |
| Largest single run | 0.834 s |
| Average | **0.502 % of one core**, about half the 1 % budget |
| Seen to fail | the same sum over a copy with one added run of 40 s: 58.086 s, **1.613 %**, which fails |
| No model call | `infra/monitor/monitor.py`: 0 matches for `anthropic`, `openai`, `claude`, `messages.create` or `api.anthropic`; its imports are the standard library and its only outbound request is the optional push (`http.client`). The matches in `seen_to_fail.py` and `test_monitor.py` are the checks that forbid a model client |

**Condition 11 is not met as worded.** It asks the tester to recompute F1 "from the journal itself". The journal holds
the number of runs but not their CPU times, so it cannot give the figure. The tester can recompute it by the same method
over an hour of its own (read-only: `systemctl --user show`), and can check that run count against the journal's
`Finished` lines. The decider should rule on this method change. The `CPUUsageNSec` of an ended run comes from systemd's
own cgroup accounting, the same source as the "Consumed" line, which is just not logged below the threshold.

## Evidence committed (each scanned `0 0 0` and given the step-4 counts)

| File | What | Counts besides the scan |
|---|---|---|
| `step0-6.out` | 0.6's output | all 0 |
| `step1.out` | `show-checkout`'s output (F3) | all 0 |
| `first-deploy.jsonl` | the first line of `deploys.jsonl` | 3 token-like, all on line 1: the 40-hex commits `before`, `target`, `after` |
| `first-deploy-probe.log` | the deploy's probe log, copied before the next deploy | all 0 |
| `poll.log` | the 1 s poll, step 0.10 to 2 min after step 3 | all 0 |
| `f1-monitor.txt` | F1: one row per monitor run, 15:00 to 16:00 UTC, `start cpu_ns` | all 0 |

Kept in the private folder only: `step2.out`, `show-log.txt`, the show unit's journal extracts, `/version`, `/deploys`,
the page and story fetches, step 5's outputs and the deploy samples.

## The private evidence folder (compliance condition 4)

`~/.local/state/agent-percent-AP-46/` is deleted after the tester's record is written and before AP-46 moves to `done`.
The coordinator runs `rm -r ~/.local/state/agent-percent-AP-46` at the close and the close record says so.

## What the tester must check

- F4: the clause as worded is **not met** (5 × `000` in step 1). Cross-check: the outage lies between the show unit's
  `Stopped` (14:12:24) and the page's return, in `journalctl --user -u agent-percent-show`. `list-timers` lists both.
- F5: the awk of the plan over 14:20:02 to 14:23:30 gives 0; the updating seconds agree with the probe log and the
  record's `updating_seconds: 4`; no `000` in the window.
- F3: `/deploys` itself, and `downtime` recomputed on `first-deploy-probe.log`.
- F1: recompute the sum of `runs/AP-46/f1-monitor.txt` (18.086 s, 0.502 %), and see it fail with an added 40 s row.
  Check that the 60 rows agree with the journal's 60 `Finished` lines in the hour. Repeat the `CPUUsageNSec` sampling
  read-only over an hour of its own. The journal's "Consumed" lines cannot be used: 0 in the hour (seen).
- F2: `is-enabled`, `list-timers`, `Linger=yes`, `Persistent=true` in both timers.
- F9: `show-log 200` into a private file of its own, with the same counts.

## Decisions and open points

- F4 waits for request A. F2's restart clause, F6, the second half of F7 and F8 belong to AP-56.
- F1's method change (step 6) should be noted by the reviewer and decider: the plan and condition 11 name the journal's
  "Consumed" lines, which do not exist for runs this short.
- The plan expected "3 of 3 values" from `deploy install`; the live show has 1 of 3, correctly.

## Workflow observations

- A plan that measures through a log line should first see that line exist for the thing measured. Here a grep for
  "Consumed" would have passed F1 with a sum of 0.
