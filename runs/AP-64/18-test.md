---
ticket: AP-64
stage: test
role: tester
result: pass
commit: 8b259fc94647034abc3398d83358b0bbbc487493
model: sonnet
tokens_out: total 73691
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Every case of condition 10 and one or more own cases per Definition-of-Done item ran by hand against the stand-in worker, in a copy of the clone; all held, and each hand-made broken version made its case fail. Three notes, no failure. CI on this commit: success (as given by the caller).

## What was done

All in a copy of the clone, the stand-in first on `PATH` (`command -v ssh` printed the stand-in), `AGENT_PERCENT_WORKERS` and `AGENT_PERCENT_POOL_STATE` set to scratch folders inside the copy (ignored by the copy's own exclude file, because the pool refuses a state folder that Git does not ignore), hosts in `192.0.2.0/24` only, no default registry, no home-folder override on a command line. One command at a time. No container, browser or show; no real worker. `infra/worker/test_pool.py` and `seen_to_fail.py` were not run and stand in for nothing. The broken versions were made by hand (patches of a copy of `pool.py`). Processes left by stand-in jobs were stopped by number.

## Evidence

C10.n means step n of condition 10 of the plan decision.

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | C10.1 `workers` with a reachable, a silent, a disabled, a full worker (DoD 3, 4) | one line each with its reason; no host | `usable`, `no answer`, `enabled false`, `too little free disk`; desk state shown; no address; 10.5 s |
| 2 | C10.2 `run` of a job counting 20 steps, `cut` 1.5 (DoD 6) | EXIT 0, 20 steps, counted | rc 0, `steps.txt` 20, 20 step lines, one cut counted, the worker's `jobs/` empty afterwards |
| 3 | Same job with a `run.sh` that is not executable | reported failed | exit 126 "Permission denied" reported as a failed job; see note 1 |
| 4 | C10.3 / condition 1: `run --heavy` without `--heavy-slot held` beside a usable worker | rc 75, `waiting for the heavy slot`, nothing but `ap-worker-info` | rc 75, the line, the stand-in logged no call at all |
| 5 | Condition 1: `submit --heavy`, then `tick` without the slot | no `rsync`, no `systemd-run` | only `ap-worker-info` and the tidy looks (`ls jobs`, `ls cache`, `podman`); the job stays waiting |
| 6 | Condition 1 positive: `tick --heavy-slot held` | placed on the worker | `started on w1` |
| 7 | Condition 1: no worker answers, `run --heavy` without the slot | not run on the server, rc 75 | rc 75, waiting (a light job in the same state ran on the server, case 12) |
| 8 | C10.4 job folders with `.env`, a token-shaped value (put together at run time), a private-key header, `.netrc`, a link, a nested `prod.env`, and `--env X=1` (DoD 13) | each refused, nothing pushed | all refused with one line naming the file; `status` shows no job; the stand-in logged nothing |
| 9 | C10.5 / condition 5: `answer=11`, `connect=11`, `call=999`, `rsync=121`, `bogus=1`, `answer=abc`, `answer=-1`, `answer=5,connect=99` | each refused with one line, no override taken | all refused with one line; in the pair the valid half was dropped too |
| 10 | Timeout lowered: `answer=3`, `answer=0` | accepted | accepted (`answer=0` gives "no answer", as expected) |
| 11 | C10.6 three silent workers at the real 10 s (DoD 3) | round ends within 12 s | 10.2 s |
| 12 | DoD 14: the same three silent, `run` of the counting job | one line, runs on the server, counted | `no worker answers: <id> runs on the server`, counted on the server, 20 steps |
| 13 | C10.7 broken: `BatchMode=yes` removed (DoD 2), against a worker in mode `refused` | a different, wrong result | good version: `refused: Permission denied`; broken: `no answer` after the timeout, and the stand-in log shows BatchMode absent |
| 14 | C10.7 broken: asking one worker after another (DoD 3) | slower than one timeout | 31 s against 10.2 s |
| 15 | C10.7 broken: slot check only when no worker is usable (condition 1) | job placed without the slot | `started on w1` without the slot; `systemd-run` in the log |
| 16 | C10.7 broken: last log line printed without redaction (condition 4, DoD 15); the good version first, with a log line naming the host, `user@host`, a 10.x address and a home folder | good: names only; broken: the address | good: `connect to w1 failed for w1 from <address> in <home>/x`; broken printed `192.0.2.11` and `apworker@192.0.2.11`; the raw log in the ignored `results/` keeps the job's own text, as POOL.md says |
| 17 | DoD 1: registry with a `host` containing a space, a `host` with `@`, an empty `key`, a JSON list, text, a 70 KB file, a folder, a pipe, a link to nowhere, one good file, then a second good file | the bad ones skipped with a line naming the file; both good ones usable | all nine skipped, one line each, no content, no host; the added file was a second worker with no other change |
| 18 | DoD 15: stand-in `hostkey` mode that names the host in brackets | no host in the output | the line shows `second:22`; no address |
| 19 | DoD 7: `run.sh` kills its own unit (no `EXIT`) | run again; give up after the attempts | `killed ... runs again` twice, then `failed: killed 3 times`, rc 1 |
| 20 | DoD 7: log ends in "No space left on device" | failed for want of disk | `failed: no disk on w1`, rc 1 |
| 21 | DoD 8: `corrupt` setting (a byte added after the checksum list) | not counted | `a checksum differs after pull 1`, `2`, `fetch failed ... not counted; its folder stays on the worker`, rc 1; see note 2 |
| 22 | DoD 9: worker silent mid-job, a second worker free | lost after the timeout, job runs again on the other, counted | `w1: lost`, `back to waiting`, `started on w2`, counted on w2, attempts 2 |
| 23 | DoD 9: worker reports `enabled: false` mid-job | sent nothing but `ap-worker-info`; job treated as lost | the stand-in logged only `ap-worker-info` after the change; the job went to the server |
| 24 | DoD 5: job asking 8 cores, worker limit 6, stand-in `nproc` says 32 | not placed on the worker | `no worker can take ... by its limits: it runs on the server` |
| 25 | DoD 10: `cancel` of a running job; again; a bad id | `systemctl --user stop` and folder removed; again harmless; bad id refused | stopped and removed, rc 0; second `already cancelled`; a bad id refused, rc 2; the log shows `systemctl --user stop <id>; rm -rf jobs/<id>` |
| 26 | DoD 11: a stray `jobs/stray-1`, two `cache/` entries over the budget, a folder `other/` | stray fetched to `orphans/` then removed; cache least recently used first; nothing else touched | as expected; `other/keep` untouched |
| 27 | DoD 12: every stand-in command of a lost-and-rerun scenario (about 44 calls) checked for `-L -R -D -W`, `rsync://`, `::` | none | none; only `ssh`, `ap-worker-info`, `podman`, `systemd-run`, `systemctl` |
| 28 | Two pool commands at once | the second says `pool busy`, touches nothing | `pool busy: ...`, rc 75 |
| 29 | State record damaged: `{bad` with a previous copy; random bytes with none | no crash, no wait | previous copy read; with none, "no jobs", rc 0; see note 3 |
| 30 | DoD 16: `python3 -B tools/check_ci_tests.py`; the `ci.yml` step | passes | `every test file is run or listed`; the step runs `infra/worker/test_pool.py` |
| 31 | DoD 17: `git diff --exit-code base -- infra/worker/README.md`; addresses added by the diff | empty; documentation ranges only | exit 0; only `192.0.2.x`, `198.51.100.7`, `203.0.113.5` |

## Decisions and open points

Result `pass`: 31 cases, none failed. Condition 10 steps 1 to 7 each ran by hand; conditions 1 and 5 are covered by cases 4 to 7 and 9 to 10.

Notes (not failures):

1. A job folder whose `run.sh` is not executable passes `submit` and fails on the worker with exit 126; the report is accurate, but `submit` could say it earlier.
2. After a checksum failure, `results/<id>/` holds the pulled files without `pool-result.json`; the command says "not counted", but a caller who looks only at the folder would see data.
3. A damaged `pool.json` with no previous copy reads as "no jobs" without a line; jobs on workers are then found as strays and fetched to `orphans/`, so no work is lost.

Not run: the real-worker checks (AP-65) and anything on the heavy list.

## Workflow observations

The tick of `run` is 30 s, so a hand case with several ticks takes minutes; `AGENT_PERCENT_POOL_TIMEOUTS=tick=1` made the cases short.
