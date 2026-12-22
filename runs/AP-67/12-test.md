---
ticket: AP-67
stage: test
role: tester
result: pass
commit: 6856db99e7394675517be91506feff64fdaf34e3
model: sonnet
tokens_out: total 33277
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The follow-up of AP-67's retro changes only process text (tester and reviewer agents, finish skill, run-record template, one
deploy record). Every claim those texts make that a command can prove was proved in copies of the clone. 8 cases, 0 failed.
CI on the commit: success (named by the caller). No heavy slot was used.

## What was done

Read the ticket and `git diff base...HEAD` (4 process files plus `09-deploy.md`). Items: retro 1 (run `files` before the final
message; no hook refuses it), retro 2 (`commits base..HEAD` after a widened check), retro 4 (`install` in a worktree writes
to the shared hooks folder, so it runs in a throwaway clone), condition 7 (close record of the main checkout's hooks).
No earlier test record of this follow-up says fail; the plan-decision conditions for the tester (6, 8) belong to the build
and were run in `07-test.md`; this change does not touch the check's code.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `python3 tools/check_private.py files` run by an agent (retro 1, the template's claim "no hook refuses the command") | runs, exit 0 on the clean tree | ran, exit 0 (warning that the private list is empty in the clone) |
| 2 | `commits base..HEAD` on this branch | exit 0 | exit 0 |
| 3 | Same `commits` on a clone commit (made with git plumbing, in a scratch clone) holding an IPv6 address in the shortest two-colon form, range from HEAD | refused, file and line, exit 1 | "scratch.txt, line 1: an IP address", exit 1 |
| 4 | `commits` on a clean commit, on an empty range, on a missing ref | 0, 0, refuse without crash | 0, 0, "git log failed, so nothing can be checked", exit 1 |
| 5 | `git rev-parse --git-path hooks` in a worktree of the clone (retro 4: worktree uses the shared folder) | the main clone's hooks folder | printed the main clone's hooks folder, not one of the worktree |
| 6 | Same command in a full `git clone` of the clone, then `install` there | its own folder; main clone's hooks untouched | its own `.git/hooks`; install printed the four hooks; the original clone's hooks folder stayed empty |
| 7 | In that throwaway clone, a file with the shortest-form address (pieces joined by a script) staged and committed, each command alone | commit refused | refused ("an IP address"); a first commit with a non-no-reply author was also refused. `files` on the tree refused the same file, exit 1 |
| 8 | `python3 tools/board.py validate`; `09-deploy.md` read against condition 7 | valid; names `install` in the main checkout and the `cmp` | "board is valid: 71 tickets"; the record names both, `cmp` silent, exit 0 (read, not re-run: the main checkout is not mine to touch) |

An attempt to commit with the hooks switched off was denied by the guard, as it should be; no case relied on it.
Before the final message `python3 tools/check_private.py files` ran on the finished tree with this record: no input refused.

## Decisions and open points

None blocking. Note: the new sentence in `finish/SKILL.md` was added onto an existing long line, which is hard to read; wording only.

## Workflow observations

The retro's trap (install in a worktree) is real and shown by case 5.
