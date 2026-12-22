---
ticket: AP-64
stage: close
role: coordinator
result: done
commit: 54aee8eb61be0b143c037b130b894a1b0851c3f0
model: opus
tokens_out:
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Closed after one round of checks on 8b259fc, where CI run 51106629938 succeeded with the new `worker-pool` job: compliance
`clear` (16), review `merge` (17) and test `pass` (18, 31 cases by hand against the stand-in worker). All 17
Definition-of-Done items are ticked. Each is proven by a named test in the review and by a hand case in the test. Items 5
and 9 rest on suite tests that failed under load in the reviewer's run, and the tester proved both by hand.

The pool is checked against a stand-in worker only. No real worker was reached. The checks that only a real worker can
show belong to AP-65.

## Retro

| # | Kind | Outcome |
|---|---|---|
| 1 | ticket | AP-71, Bug, P1, ranked before AP-65: the pool's tests fail at random under load |
| 2 | fix | on a process branch after this merge, with its own checks |

## For the pm

- The tester's three product notes in `18-test.md` have no ticket yet: a non-executable `run.sh` passes `submit`, the
  results folder of a job that failed its checksum holds data without `pool-result.json`, and a damaged `pool.json`
  without a previous copy reads as "no jobs" without a line. AP-65's Definition of Done is the likely home.
- The heavy-slot question, `admin/requests/2026-12-22-worker-jobs-and-the-heavy-slot.md`, waits for the maintainer.
  Until it is answered, no `--heavy` job starts without `--heavy-slot held`.

## Merge order

PR #77 (AP-67) merges after this one, because its wider privacy check would refuse this branch's merge commits.
