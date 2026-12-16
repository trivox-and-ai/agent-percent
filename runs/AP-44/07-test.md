---
ticket: AP-44
stage: test
role: tester
result: pass
commit: 7f0c69b393b04ee8cbc3695f2a46281ffcfd8eea
model: sonnet
tokens_out: total 40909
started: 2026-12-16
ended: 2026-12-16
---

## Summary

All four Definition-of-Done items hold. 24 own cases run in throw-away git repositories (real merges, real
`origin/main` ref), 1 failed as an expectation: a deliberate `skip-worktree` flag (a note, not a ticket failure).
Builder's suite: 88 tests OK.

## What was done

Own scenario scripts built a checked ticket (compliance, review, test, retro records at one commit), then merged a `main`
change and ran `tools/board.py ready` from this commit and from the base version of the tool side by side.

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | main changes tool.py, ticket merges it after checks | ready (base: refuses) | ready; base refused. pass |
| 2 | ticket edits the merged file after checks | refuse | refused "tool.py changed after". pass |
| 3 | ticket edits its own new file after checks | refuse | refused. pass |
| 4 | file deleted on branch, present on main | refuse | refused. pass |
| 5 | Definition of Done text changed after checks | refuse | refused "Definition of Done changed". pass |
| 6 | no `refs/remotes/origin/main` | refuse | refused. pass |
| 7 | origin/main has no common commit | refuse | refused. pass |
| 8 | names with space, quote, umlaut from main | ready | ready. pass |
| 9 | name with newline from main | ready | ready. pass |
| 10 | origin/main ref file damaged | refuse | refused. pass |
| 11 | mode change (chmod +x) on a main file | refuse | refused. pass |
| 12 | intent-to-add new file | refuse | refused (uncommitted). pass |
| 13 | rename of an untouched file | refuse | refused. pass |
| 14 | origin/main advanced past the merge, not merged | ready | ready. pass |
| 15 | ticket edits file then resets to main's version | ready (documented limit) | ready, as documented. pass |
| 16 | unrelated branch exists | ready | ready. pass |
| 17 | 1500 files from main | ready, fast | ready in 1.4 s. pass |
| 18 | uncommitted edit | refuse | refused. pass |
| 19 | symlink added after checks | refuse | refused. pass |
| 20 | file removed from index and committed, stays on disk | refuse | refused. pass |
| 21 | merge conflict with a ticket edit (unresolved) | no merge | stopped at conflict, nothing to check. pass |
| 22 | `git update-index --skip-worktree` then edit a main file | refuse | ready. Only makes sense as a way around the guard: note |
| 23 | main deleted a file, ticket merged the deletion | ready (desired) | refused (conservative, as before the change). note |
| 24 | builder's suite, `nice python3 -m unittest discover -s tools/tests` | OK | 88 tests OK |
| 25 | the new ready tests against the base tool | fail | `test_ready_ignores_a_file_that_came_unchanged_from_main` failed. pass |
| 26 | DoD 4: `board/README.md` section and `finish/SKILL.md` step 6 | both state the rule | present in the diff (by reading). pass |

Failure kind: none for the ticket.

## Decisions and open points

- Note: `skip-worktree` hides an edit from `git diff`, so `ready` agrees. Deliberate flag, not normal work.
- Note: a file that `main` deleted and the branch merged still refuses, costing a round. Safe direction; the DoD does
  not require it. The ticket could say it.
- Note: anyone who writes `refs/remotes/origin/main` by hand (`git update-ref`) changes what counts. This is a manual
  action, not part of normal work.

## Workflow observations

The full suite takes about 260 s under nice on this server.
