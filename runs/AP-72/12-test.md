---
ticket: AP-72
stage: test
role: tester
result: pass
commit: 89a79b6eab6a7186aa3554858cd9114a567b74e1
model: sonnet
tokens_out: total 35696
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Pass on the process branch (after the retro). The diff against `base` outside `runs/` changes only text: the tester agent,
the finish skill, STATUS.md, the board README, five tickets and two admin requests. Board valid, no duplicate keys, the
test files that name the changed files pass, and the check still refuses a key, colon and address with no space.
The heavy slot was not held: no container, browser or show was started. Not run: CI of pull request 84 (no conclusion was
given in my prompt) and the private-name part of the privacy check (the private list is absent in this clone).

## What was done

Read the ticket and the diff; ran my own cases in a copy of the clone, one process at a time, suites at `nice -n 10`
with the dev-state variable set to a scratch folder. The earlier test record (`08-test.md`) is a pass, so no failed case
carries over. The plan decision's tester conditions concern the change itself; its Definition-of-Done items were proven
there and are only re-checked by cases 7 and 8.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `git rev-parse HEAD` | the named commit | as given |
| 2 | `board.py validate` | valid | "board is valid: 81 tickets" |
| 3 | Keys AP-83 and AP-84 exist once; duplicate-key scan over `board/` | one each, no duplicates | one each; no duplicates |
| 4 | "Next free key" in `board/README.md` against the highest key | AP-85 | highest key AP-84; README says AP-85 |
| 5 | The two admin requests and tickets 045 and 046 exist | files exist | all four exist |
| 6 | Test files naming a changed file (`git grep -F` of each base name) gave 8 files; ran `test_devstate.py` (74), `test_board.py` (42), `test_check_private.py` (159), each alone, load about 3 | OK | all OK |
| 7 | In a scratch copy, a staged file with a key, a colon and an address, two colons and three or more, no space; address built from pieces | refused, one line per file line | refused: lines 1 and 2, "an IP address" |
| 8 | Same copy, a file with only a time, `::` and a slice | passes | passes |
| 9 | `check_private.py files` and `commits base..HEAD` on the branch | no refusal | no refusal; both warn that the private list is missing |
| 10 | By reading: the new measured-time paragraph and the one-file-at-a-time rule fit the ticket's item 4 and the tester's rules; the tester line about the home variable matches the hook's pattern in `.claude/hooks/private_data.py` | consistent | consistent, by reading |
| 11 | Cases 2 and 9 run twice | same result | same |

Not run: CI of pull request 84; private-name checks; the five other test files that name changed files (the build record
shows them OK).

## Decisions and open points

- The two admin requests are rule-loosening questions; the branch leaves them open. Correct.
- The check prints a warning and exits 0 when the private list is missing: known, not new.

## Workflow observations

- `test_check_private.py` took 146 s under load 3, past the tool's two-minute foreground limit; run it in the background.
