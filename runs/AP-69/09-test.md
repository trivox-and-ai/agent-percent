---
ticket: AP-69
stage: test
role: tester
result: pass
commit: 3ae24e80f4026b4a819548c299f0f0c4f9e4ea6f
model: sonnet
tokens_out: total 54309
started: 2026-12-22
ended: 2026-12-22
---

## Summary

All six Definition-of-Done items hold. The one run against the public repository ended `read 11 branches`, exit 0, with 3 requests at most. 276 of 276 tests pass, and 52 of 52 broken versions are caught. My own cases found no wrong behaviour.

## What was done

Cases run in a copy of the clone with no outside call, except case 1. The heavy slot was not held and nothing heavy was started. At most two test processes ran at once. The live service, its state folder, timer and units were not touched. No earlier test record exists, so no failed case came first. The CI run was not named in my prompt.

## Evidence

| # | Case (DoD item / condition) | Expected | Happened |
|---|---|---|---|
| 1 | Item 6, condition 8: origin added (public https address), `AGENT_PERCENT_BOARD_STATE=<new scratch folder> python3 -B infra/prod-server/board-status`, origin removed, each command alone | exit 0, `read <n> branches`, `ok: true`, `in-review` for branches with an open pull request | `board status: read 11 branches`, exit 0. columns.json: `ok: true`, AP-46, AP-57 and AP-69 `in-review`. known.json: 3 open, plus the old AP-24 as `closed`. State folder mode 700, files mode 600, no wait.json. `git remote -v` is empty afterwards and the tree is clean. I did not wrap the run to count bytes, so the answer sizes are the builder's (517,984 bytes for the closed list); I made no extra request |
| 2 | Whole `services/runner/test_show.py`, `PYTHONDONTWRITEBYTECODE=1 python3 -B` | all pass | `Ran 276 tests in 145.8s`, `OK` (includes `BoardStatusSize` and `BoardStatusMemory`; the count is higher than the builder's 258 because of the merge from main) |
| 3 | Items 1 to 5, condition 10: `runs/AP-69/seen_to_fail.py 1/2` and `2/2`, run side by side with other work | every broken version fails by an assertion | Each half: unchanged copy OK, 26 broken versions, 0 not caught. Total 52. Condition 10's versions are among them: the script of 2455557 (all three lists), memory never read, reach not compared, order without references, comparison removed, single read, `read(65536)` in the loop |
| 4 | Item 1/2: loopback fake, answer exactly at the 31,457,280-byte limit | read | `read 8 branches`, rc 0 |
| 5 | Item 2/4: the same, one byte over | refused with its own word | `unreadable (large)`, rc 1, 1 request |
| 6 | Item 2/4: a 786 KB-description entry padded far over the limit | `large` | `unreadable (large)` |
| 7 | Item 1: both lists full, 30 entries of 786,000-byte descriptions each (about 23.6 MB) | read | `read 8 branches`, 2 requests |
| 8 | Item 4: an answer that is not JSON | `api`, not `large` | `unreadable (api)` |
| 9 | Item 3: 8 new branches with no pull request, lists empty | all 8 get their column in one run | all 8 `in-progress`, 2 requests |
| 10 | Same command twice, fresh state folders | same result | same result |
| 11 | known.json damaged: invalid bytes; 40,000 entries (above 256 KB); 100,000 nested brackets; a pipe in its place; future time, unknown state and boolean time | run succeeds, no crash, no wait | each: rc 0, `read 8 branches`; the pipe took 0.2 s; the bad entries were ignored |
| 12 | Item 3, the rule: memory says `open` at T, a full open list that reaches back before T and does not name the branch | memory trusted, no extra question | the branch kept its column; 3 requests (the one question went to another branch) |
| 13 | Item 3: the same, but the full open list updated after T | memory not trusted, nothing guessed, at most 3 requests | the branch gets no column; 3 requests, the one question went to the branch with no pull request reference |
| 14 | Item 5, condition 9: files changed against `base` outside runs | no `.service`, `.timer`, lab files | only `services/runner/test_show.py`, the script, README, decision, board, STATUS and CHANGELOG changed. Nothing deployed or started |
| 15 | Condition 2, 1: the `read1` loop and the `ls-remote` call, by reading and by the broken versions of case 3 | `read1`, no `--heads` | present; the broken versions are caught |

Failures: 0 of 15. Not run: nothing a command could prove was left out.

## Decisions and open points

- Items 1 to 5 held by cases 2 to 13 and by the broken versions. Item 6 held by case 1, and that run ticks it. The live board is not claimed repaired; that is AP-63's.
- The size of the answer for item 6 is in the builder's record; mine adds the result line and the files.

## Workflow observations

- A clone of the finish skill needs `origin` added and removed by hand for the run; the decision's condition 8 covered that well.
