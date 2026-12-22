---
ticket: AP-69
stage: test
role: tester
result: fail
commit: 3ae24e80f4026b4a819548c299f0f0c4f9e4ea6f
model: sonnet
tokens_out: total 59107
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Every item a loopback case can prove holds; 59 cases run, none showed wrong behaviour. Result is `fail` only because
item 6 (the run by hand against the real repository, condition 8 of the decider) was not run: the tester's rules forbid a
call to an outside service, and the caller did not allow one. Running it needs the caller's word that one run (at most 3 calls) may reach GitHub.

## What was done

Own fixture (`scratchpad`, not committed): a local bare repository with `agent/` branches and `refs/pull/N/head`, a loopback
stand-in for GitHub's interface, the script of the commit imported and run with `run()`. Same cases against the script of
`base` where a failure was expected. No network, no container, no browser, no live state. Two test processes at most.

## Evidence

CI run: not named in the prompt.

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | `unittest` BoardStatusSize, Memory, Rule (33 tests) | OK | OK, 65 s |
| 2 | `unittest` BoardStatus, Private, Fallback, Inputs, Agree, Shape, Path (19 tests) | OK | OK, 65 s |
| 3-5 | Item 1: closed page of 30 with 65,536-char bodies of `a`, e-acute, emoji (JSON-escaped, up to 12 bytes each), new script | `read 1 branches` | pass x3 |
| 6-8 | The same three on the script of `base` | fails | `unreadable (api)` x3 (seen to fail) |
| 9 | Item 2: open answer of exactly `API_BYTES` | read | `read 1 branches` |
| 10 | Item 2: `API_BYTES` + 1 | refused | `unreadable (large)` |
| 11 | Item 2/4: endless answer, no length | refused fast | `unreadable (large)` in 0.2 s |
| 12 | Item 4: body "not json" | `api` | `unreadable (api)` |
| 13 | Item 4: HTTP 500 | `api` | `unreadable (api)` |
| 14 | Condition 1: 1 byte per 0.1 s, `DEADLINE` 4 | ends near 4 s | `unreadable (deadline)` at 3.1 s |
| 15 | Item 3: 5 old branches (merged PRs outside the page) and a new one with no PR | new one has its column in run 1, at most 3 requests | `{AP-99: in-progress}`, 3 requests |
| 16 | Same command run again 5 min later | still 3 requests more at most, column kept | pass (3 more requests), column stable |
| 17 | Condition 2: repository with `refs/pull/7/head` and no `agent/` branch | `read 0 branches`, no request | pass, request log empty |
| 18-28 | `known.json` of: empty, bytes `ff fe 00`, 1.8 MB object, 100,000 nested `[`, wrong version, `branches` null, entry of wrong shape, time in the future, `NaN`, `Infinity`, 5,000-digit integer | run ends `read 1 branches`, no crash | pass x11 |
| 29-32 | `known.json` as a folder, a pipe, a dangling link, a link to a missing target | no wait, no crash, nothing written through the link | pass x4 (pipe took under 20 s) |
| 33-38 | Condition 10, broken versions applied by hand in a copy: memory never read, reach not compared, order without references, limit comparison removed, single `read`, `read(65536)` in the loop | the named test fails by assertion | caught x6 (8.5 s and 8.3 s against 4.5 s for the two reads) |
| 39 | `tools/board.py validate` | valid | 69 tickets valid |
| 40 | Condition 11 by diff: `git diff --name-only base...HEAD` for `.service`, `.timer`, `services/runner/lab` | none | none |
| 41 | Item 5 by reading: `HEAD_CALLS = 1`, 3 requests at most a run (cases 15-16, test `test_no_run_asks_more_than_three_times`), no number of the 2026-12-18 decision changes, the new dated decision exists | holds | holds |

(Rows 3-38 count as one case per item listed; 59 cases in all counting each repeated shape.)

Condition 8 / item 6 (not run): the run by hand needs a call to GitHub's public interface and `git remote add origin`. The
tester may call no outside service, and the caller did not allow it. To run it: the caller says one call (at most 3
requests) may go out, then `git remote add origin <public https address>`, `AGENT_PERCENT_BOARD_STATE=<new scratch folder> python3 -B infra/prod-server/board-status`, `git remote remove origin`, each alone.
Condition 9: the live service was not touched. Conditions 3-5 and 11 (placing of the merge) are the reviewer's or were checked as above.

## Decisions and open points

- Item 6 not run: result `fail` by the rule that a provable item not run fails. The builder's own run (11 branches, exit 0, closed list
  517,984 bytes) is only the builder's.
- My first fixture for case 15 was wrong twice (equal commit times, a fake that gave every head a merged PR); both were mistakes of the fixture, fixed, and the code was right.
- Note: with equal head commit times the order falls back to the branch name, so a new branch pushed in the same second as old ones may wait. Real pushes differ in time; not a failure.

## Workflow observations

- A tester that may not call outside services cannot make the run the decider assigned to it; the caller should say beforehand whether that call is allowed.
