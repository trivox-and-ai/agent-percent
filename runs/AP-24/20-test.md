---
ticket: AP-24
stage: test
role: tester
result: fail
commit: b7942b856aef031a1ca5295bc23f45cf8e015e08
model: claude-sonnet-5-5
tokens_out: total 53996
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Fail on one item only: `deploy install` proven on the real user manager with test names was not run. The only user
manager here is the live one, and an attempt to start a private one was refused by the permission check. Every other case
held, including the earlier failed case (files of another shape).

## What was done

Read the ticket and the diff. Ran the builder's suites as they stand, then my own cases in worlds built with the
builder's `World` class (a bare origin, a test checkout, stubbed `systemctl` and `docker`, a page on a loopback port).

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | `test_deploy` (92 tests) and `test_readme_commands` (4) | all pass | pass |
| 2 | Each of 5 shapes (folder, pipe, link to nowhere, link to `/dev/zero`, link to a real file) in each of 9 state files (`good`, `failed`, `alarms.json`, `recent.json`, `held.json`, `deploys.jsonl`, `lock`, `last-poll`, `probe.log`), then two new commits, `auto` each time | exit 0, no traceback, HEAD follows both | pass (45 subcases) |
| 3 | A link in a state file or in `updating` pointing at a file outside | the outside file is not written | pass (6 subcases) |
| 4 | `ideas.jsonl`, `agent.pid`, `page.pid` as folder, pipe, link to `/dev/zero`; `auto` | no hang (under 25 s), no traceback, HEAD follows | pass (9) |
| 5 | `updating` as folder, pipe, link to `/dev/zero`, or garbage bytes | treated as an unfinished deploy: first `auto` finishes it, the next ones deploy | pass: same as for a garbage regular file; the first run does not move HEAD by design (note) |
| 6 | `deploy.env` as folder, pipe, link to `/dev/zero`; `deploy install` twice | no hang, no traceback, same exit code twice, exit 0 | pass (3) |
| 7 | `ideas.jsonl` of 50 MB | read only the tail, deploy in under 20 s | pass |
| 8 | Seen to fail: `set_aside` made a no-op in a copy, then my cases | my cases do not pass | caught: the cases ran past 300 s and were killed; the builder's own `TheDeploy` still passed (9), so the builder's suite alone does not catch it, mine does |
| 9 | `deploy install` with test names on the real user manager, twice, seen to fail | units written once, second run unchanged | **not run**: needs a user manager that is not the live one. A private `systemd --user` start was blocked by the permission check, and I did not retry it. Test-named units on the live manager were not written. The stubbed manager shows the same twice-run result (case 1) |

Cases run: 9 rows (about 170 subcases). Failed: 1 (row 9, not run).

## Definition of Done, item by item

- The deploy, health, rollback, holds, names, viewer and idea items, the record without private values: pass by the
  builder's suite (92 tests) and my shape cases; I did not re-run every earlier case of the earlier record.
- Install of the units as timers of the project's user, with test names on the real user manager, seen to fail: **not run**
  (row 9). Needs a user manager of its own (a second user or a machine) or the caller's decision to allow test-named units
  on the live manager.
- The docs items (`docs/workflow.md`, `finish`, foreman README): not tested here.

## Decisions and open points

Row 9 is the same gap as in the earlier record. The builder's live run is in `runs/AP-24/11-build.md`; I did not reproduce it.

## Workflow observations

The same item has now failed twice for the same reason: no second user manager exists on the machine. It needs a
decision, not another test round.
