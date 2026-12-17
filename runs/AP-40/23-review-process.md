---
ticket: AP-40
stage: review
role: reviewer
result: merge
commit: 251f7a079ed2222c99afaf869592d99a4e04dbf3
model: sonnet
tokens_out: total 37555
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Second review of `runs/AP-40/19-deploy.md` (now with its addendum) and the AP-45 row, against `runs/AP-27/13-deploy.md`
and the README's deploy steps and "Proof of each item". The three findings of `21-review-process.md` are answered with
read-only evidence or an explicit "not done / not run" statement. No blocking finding. Verdict: merge.

## What was done

Read the diff `base...HEAD` (outside `runs/`: only `board/backlog/033-AP-45.md`, one row), the record, the README
sections and AP-27's record. Read `infra/prod-server/show-log` and compared it with the host-name claim. Read the
live show's state only: `is-active`, `rev-parse HEAD`. Nothing was started, stopped or requested on port 8018.

## Evidence

Definition of the review: every claim of the record against its proof; every README ask against the record.

| README / AP-27 ask | In the record | Verdict |
|---|---|---|
| Show at target commit, update exit 0, before hash | update.log, exit file, `rev-parse` | proven; I saw the show `active` at 12aa399 |
| Pre-flight (disk, memory, docker, clone, films, best, image) | table | proven |
| Downtime with a probe, `downtime` | 110 samples = 106 + 4; 5 s, 1 outage | arithmetic holds |
| Item 1 proofs: Exec lines, page cmdline, mark, ancestor, git-dir, status, worktree list, unit backups | addendum finding 1 | present |
| Hook proof, `git pull`, `show think 0` | "Not run" | stated not done |
| Item 2: curl 200, `public-check`, tests, `show check` | curl/public-check/show check present; test suites listed under "Not run" with the reason | partly run, rest stated |
| Item 3: `results-check`, old folder kept | results-check ok; old folder used as the argument | proven; "the same an hour later" not repeated (note 1) |
| Other-project snapshot | after only, equal to AP-27 and AP-42; before explicitly not recoverable, with what stays unproven | stated gap |
| Seen-to-fail before update | stated absent, with the reason and what is left unproven | stated gap |
| Monitor not installed, build refusal not triggered | list-timers, unit files, allows-build and HOLD counts | proven; refusal path itself stated not run |
| Host name on every `show-log` line (basis of the AP-45 row) | 10 of 13 lines, 86 of 86 journal lines, counted | proven; `show-log` source filters only the public name and `$HOME`, which agrees |
| Best attempt shown, no picture file with nobody watching | `best.json` hash, last `attempt` event, live.jpg timestamps 08:54:58 then unchanged | proven for the live run |
| Rollback prepared | stated as a claim, script not kept, trigger conditions written | stated as unprovable |
| Nothing private | host name and public name not printed; I grepped the record and the row for the host name: no hit | ok |

## Findings

Blocking: none.

Notes:

1. `runs/AP-40/19-deploy.md`, addendum: `results-check` was run once; the README says "the same an hour later". Not
   stated as not done. Minor.
2. `board/backlog/033-AP-45.md` line 33: the new row's "expected" is "the host name replaced". Filtering a host name that
   is not itself the public name is a design choice the ticket should settle; the row is fine as a bug observation.
3. The record's AP-40 "seen to fail" and the before snapshot are lost for good; the record says so and names the cases
   (`test_show.py`) that carry that proof. Accepted.

## Decisions and open points

Merge. Files changed that no item needs: none (the AP-45 row follows from the host-name proof; the two review and
compliance records are the process trail).

## Workflow observations

The second review was possible only because the addendum was taken read-only on the live show; a deploy checklist
that names the before-snapshot and the seen-to-fail line would stop them being lost at 08:49.
