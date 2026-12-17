---
ticket: AP-46
stage: review
role: reviewer
result: merge
commit: a7a9190c2c2ed96082695148486527496e2e9e93
model: sonnet
tokens_out: total 35837
started: 2026-12-17
ended: 2026-12-17
---

## Summary

The change is a ticket move plus evidence files under `runs/AP-46/`; no code changed. F1, F2, F3, F5 and F9 are proven and I repeated each of them. F4's clause "answers at every sample" is not met (5 x `000`), and the build record says so. F4 is held by the maintainer's request, as the plan decision allows, so I do not count it as a finding. No blocking findings.

## What was done

Read the ticket, the diff (8 files: the ticket move, `11-build.md`, `f1-monitor.txt`, `first-deploy-probe.log`, `first-deploy.jsonl`, `poll.log`, `step0-6.out`, `step1.out`) and the build record. Recomputed from the committed files, and repeated read-only on the server.

## Definition of Done

| Item | Proof | Result |
|---|---|---|
| F1 monitor at most 1 % of one core, no model call, over an hour | Summed `f1-monitor.txt`: 60 rows, 18.0859 s, 0.502 % of one core. The journal has 60 `Finished` lines for 15:00 to 16:00 UTC (I counted). `infra/monitor/monitor.py` has 0 matches for `anthropic`. The method differs from the plan (`CPUUsageNSec`, not the journal's "Consumed" lines) and the record gives its reason: systemd logs "Consumed" only for runs over about 1 s. The deploy's run has one ("Consumed 2.837s", seen). Plan condition 11 says "from the journal itself", so the ticket's wording is met and the plan's method was changed with its reason written down. | proven (note 1) |
| F2 timer of the project's user, installed by the setup script (until it exists, the steps are in `infra/`) | I ran `systemctl --user list-timers`: the monitor and deploy timers are listed. `is-enabled`: `enabled` twice. `Linger=yes`. Both installed timer files have `Persistent=true`. The install is `deploy install` in `infra/prod-server/`. | proven |
| F3 AP-43's checks and the `show-checkout` hints, with no public name or home path | `step1.out` is one line with the home written as `~`. `downtime` run on `first-deploy-probe.log`: "4 seconds down in 1 outage, 204 samples". `first-deploy.jsonl` has `public_check: 200` and `results_check: ok`. I ran `show-log 200` into a private file in the scratchpad and deleted it: 0 host names, 0 home paths, 0 secret-like words. | proven |
| F4 checkout at AP-24's merge, `deploy install`, live page answers at every sample | The timers are listed (see F2). The poll has 5 samples `000` at 14:12:24 to :28 in step 1 (`downtime` on my reformatted copy: "5 seconds down in 1 outage, 789 samples"). The clause as worded is not met. The build record says so and leaves F4 unticked. The ticket is `blocked_by` the request `admin/requests/2026-12-17-ap46-f4-cutover-outage.md`, which holds the close. | not met, held by the request (not a finding) |
| F5 poll of `/` during the first restart shows the real page or "updating" at every sample, the page comes back, `downtime` figure in the record | `awk` over `poll.log` for 14:20:02 to 14:23:30: 199 `200 page`, 4 `200 updating`, 0 other. The deploy's `started` and `ended` agree with that window. `updating_seconds: 4` agrees with the probe log's four 503s. The record holds the figure. | proven |
| F9 the first `show-log` output read off air | The record's counts for `show-log 200` (91 lines; only the 4 `127.0.0.1` addresses) match my own run (95 lines; the same 4). | proven |

Boxes in the ticket are unticked. That is for the close, and the board tool refuses `done` while F4 is unticked.

## Evidence

- Recomputed the F1 sum with awk over `f1-monitor.txt`: 18.0859 s, 0.502 %.
- Counted the monitor's `Finished` lines in the journal for the hour: 60.
- Ran `downtime` on `poll.log`. The first run failed ("not a probe log") because the file has an extra column for the kind. I reformatted a copy to `HH:MM:SS code` and got the record's figure of 5 s in 1 outage. This is only a format note.
- Counted the poll's samples by code: 5 x `000`, 21 x `200`, 759 x `200 page`, 4 x `200 updating`.
- Ran `systemctl --user list-timers`, `is-enabled`, `loginctl` (Linger) and read `Persistent` in the timer files. All read-only.
- Ran `show-log 200` into a private scratchpad file, counted host name, home path and secret-like words (0 each), then deleted it.
- `grep` for `/home/` and email addresses in the committed evidence files: 0 hits. `tools/check_private.py files` ran with the private list missing (it warned), so names and streets were not checked by it.
- `git diff` is evidence and the ticket move only: no code, rule, guard or gate changed.
- I did not try to break the deploy or touch the live show (no heavy slot). Nothing was started, stopped or changed.

## Findings

Note 1 (`runs/AP-46/11-build.md`, step 6): the F1 method differs from the plan's, and the plan decision's condition 11 ("from the journal itself") cannot be met as worded. The record explains why. The tester should recompute from `CPUUsageNSec`, and check the 60 rows against the journal's 60 `Finished` lines, which I did.

Note 2 (`runs/AP-46/poll.log`): the poll has two columns where `downtime` expects `HH:MM:SS code`, so `downtime runs/AP-46/poll.log` fails as committed. The record quotes the figure from a reformatted copy, so it is fine. A checker may need the `awk '{print $1,$2}'` step.

No blocking findings.

## Decisions and open points

- F4 stays unticked until the maintainer answers the request. The close is held by the board tool.
- The private evidence folder `~/.local/state/agent-percent-AP-46/` is removed at the close, as the record says.

## Workflow observations

- A committed log that its own checker cannot read directly invites a wrong "failed" at the next check. The format of the poll could match `downtime`'s.
