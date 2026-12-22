---
ticket: AP-68
stage: test
role: tester
result: pass
commit: defeabf1fe64338dd14717631ba17be882ded7f3
model: sonnet
tokens_out: total 41292
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Proposals 2 and 3 of `retro.md` hold: `infra/worker/` restarts nothing (and only that exact folder), and `--part <i>/<n>`
splits the broken versions without loss or overlap and refuses senseless parts. 20 cases (some cover many inputs), 0 failed, 2 notes (a huge `<n>`).
CI run 50852973211 on this commit: success, with the full `test_deploy.py` (quoted from the caller, not looked up).

## What was done

Own cases in a clone, each part with its own TMPDIR in a scratch folder (removed after). No heavy slot used: no container,
browser, show or deploy; no live unit or state folder touched. Proposals 1 and 4 read only (see the last rows).

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `changed()` of `deploy` on a throw-away git repo: `infra/worker/install-worker.sh` | nothing | `('nothing', False, False)` |
| 2 | same on the base version of `deploy` (control) | show | `show`: the case can fail |
| 3 | `infra/worker/a/b/c.service`, `infra/worker/x.timer` | nothing (not treated as units) | nothing, no units |
| 4 | `infra/workers/x.sh`, `infra/worker-x/x.sh`, `infra/Worker/x.sh`, file named `infra/worker`, `infra/other/x.sh` | show (prefix is exact) | all show |
| 5 | worker file with `services/web/live/i.html` | page | page |
| 6 | worker file with `services/runner/a.py` | show | show |
| 7 | worker file with `docs/a.md`; worker file with `ü ñ` in its name | nothing | nothing, nothing |
| 8 | `test_only_what_changed_is_restarted` on this commit | passes | OK (7.8 s) |
| 9 | `seen_to_fail_deploy.py --part 1/2 "a worker script" "L2: an unlisted"` and `--part 2/2` with the same names, run side by side | the worker broken version in one part, L2 in the other; both fail the test; last line names the part | part 1/2: worker version FAILS, `part 1/2: 1 mutations, 0 not caught`; part 2/2: L2 FAILS, same form; both exit 0 |
| 10 | `pick()` for n = 1, 2, 3, 4, 7, 178, 179, 300 over the 178 mutations | every mutation exactly once | 178 total, 178 distinct, all present, every n |
| 11 | refused (exit 2 on the command line, `None` in `pick`): `--part`, `--part ""`, `1`, `0/2`, `3/2`, `1/0`, `a/b`, `1/`, `/2`, `-1/2`, `1/2/3`, `1.5/2`, Arabic digits, ` 1/2`, `+1/2`, `1/2\n`, `²/3` (17 inputs) | refused | all `None`; CLI `--part 3/2`, `--part x`, `--part`: message and exit 2 |
| 12 | a name that matches nothing (`zzz`; `--part 1/2 nomatchxyz`) | refused, not a silent pass | exit 2 with the message |
| 13 | `--part` not first (`1/2 --part`; `--part 1/2 --part 2/2`) | refused (read as names) | refused |
| 14 | `--part 1/1000` and the CLI `--part 1/<28 digits>` | one mutation runs | runs the first mutation, FAILS, exit 0 |
| 15 | `--part 2/2` with names `worker unlisted`; `--part 1/2` with the same | one each | L2 / worker, as in 9 |
| 16 | `--part 2/3 worker` (one match, three parts) | no crash | refused with exit 2: an empty part is refused, not run as empty (see note) |
| 17 | `check_ci_tests.py`; `board.py validate` | pass | "13 run, 1 listed"; "board is valid: 68 tickets" |
| 18 | Proposal 1 by reading: `reviewer.md` step 1 now has "Decisions and open points" and "answers each point" | text as proposed | present, line 12 |
| 19 | Proposal 4 by reading: `STATUS.md` line 49 and an AP-12 comment name 4.5 and 4 min 23 s | as proposed | present; the time itself (CI run 50843359023) is not rechecked, as no outside call is allowed |
| 20 | `git status`: the clone has no changes from the cases | clean | clean (scripts live outside the clone) |

Note 1 (not a fail): `--part 1/<5000 digits>` makes `pick()` raise `ValueError` (Python's 4300-digit limit on `int()`) and the
program ends with a traceback and exit 1, the same code as "a mutation is not caught". Only a deliberately absurd
argument does it; a one-line `len()` check would close it. Second note: with names that match fewer mutations than the
part count, some parts are refused (case 16), so CI sharding by name needs `n` no larger than the matches.

## Decisions and open points

None to decide. Conditions of the plan decision are not in this branch's scope; this record covers the retro's proposals 2
and 3 only.

## Workflow observations

- `python3 -I` breaks `python3 -m unittest test_deploy` here (the folder is not on the path), so the suite is run without it.
