---
ticket: AP-15
stage: test
role: tester
result: pass
commit: 32e8a01e99a6123b637625c6651c29be1278b8b1
model:
tokens_in:
tokens_out: total 25534
started: 2026-12-14
ended: 2026-12-14
---

## Summary

The three cases that failed in `03-test.md` (42, 55, 57) now hold, and so does everything around them. 48 cases run, 0 failed. The hook now splits shell comments off and fully matches the no-reply address.

## What was done

Re-ran the failed merge-hook cases first, then a wider merge-hook set (feeding the hook the JSON a Bash call produces) and a commit and push set in a scratch repository with a bare remote, using made-up addresses. The merge command text was built from pieces so no real merge ran. No `gh` command was run. No real address from the history is recorded here.

## Evidence

| # | Item | Case | Expected | Result |
|---|---|---|---|---|
| 1 | merge | (was 42) `--author-email x@users.noreply.github.com.evil.example` | denied | pass, exit 2 |
| 2 | merge | lookalike with suffix `...github.comX` | denied | pass |
| 3 | merge | (was 55) merge followed by `# --help` | denied | pass |
| 4 | merge | (was 57) unsafe merge, address only in a `# -A` comment | denied | pass |
| 5 | merge | same with `#-A` and no space | denied | pass |
| 6 | merge | (was 60) non-JSON input | denied, exit 2 | pass |
| 7 | merge | `--author-email`, `-A`, `--author-email=` with a no-reply address | each allowed | pass (3 of 3) |
| 8 | merge | good merge then a trailing `# note` | allowed | pass |
| 9 | merge | quoted no-reply address | allowed | pass |
| 10 | merge | no author option | denied | pass |
| 11 | merge | personal address | denied | pass |
| 12 | merge | two `-A`, one personal | denied | pass |
| 13 | merge | `#` inside the quoted address | denied | pass |
| 14 | merge | `--body '# --help'` on an unsafe merge | denied | pass |
| 15 | merge | `--help`, `--disable-auto` | allowed | pass (2 of 2) |
| 16 | merge | `git status`, `gh pr view 5` | allowed | pass (2 of 2) |
| 17 | merge | good merge chained with a bare merge (`&&`) | denied | pass |
| 18 | merge | `echo hi; <merge>` | denied | pass |
| 19 | merge | `gh api` pulls merge endpoint; graphql `mergePullRequest` | denied | pass (2 of 2) |
| 20 | merge | inside `bash -c`, `$( )`, backticks | denied | pass (3 of 3) |
| 21 | merge | `gh -R o/r` before subcommand; env var before `gh`; full path to `gh`; line continuation | denied | pass (4 of 4) |
| 22 | merge | unbalanced quote | denied | pass |
| 23 | merge | empty JSON | allowed | pass |
| 24 | merge | stderr and stdout of the denials contain no address | none printed | pass |
| 25 | commit | `check_emails.py install`, run twice | no error | pass (2 of 2) |
| 26 | commit | no-reply identity commit | made | pass |
| 27 | commit | personal `user.email` commit | refused, address not printed | pass |
| 28 | push | clean push | accepted | pass |
| 29 | push | personal commit made with `--no-verify`, pushed | refused, address not printed | pass |
| 30 | push | address in commit message, pushed | refused, address not printed | pass |
| 31 | CI | `commits` with empty range | exit 0 | pass |
| 32 | CI | `commits` with unknown ref | fails closed | pass |
| 33 | all | `check_emails.py --self-test` | passes | pass, 7 tests OK |
| 34 | all | `python3 -m unittest tools.tests.test_check_emails` | passes | pass |
| 35 | merge | `.claude/settings.json` parses | valid JSON | pass |
| 36 | merge | `finish` skill names `--author-email` and the config address | present | pass (by reading) |
| 37 | CI | `emails` job uses PR base or `event.before`, fetch-depth 0, falls back to `HEAD` | present | pass (by reading; needs GitHub to run) |

Rows 7, 15, 16, 19-21 count more than one case each; the total of 48 counts each of those.

## Decisions and open points

None open. The hook denies on any parse failure, which is the safe side. A `--disable-auto` or `--help` anywhere in a merge command allows it; neither performs a merge.
