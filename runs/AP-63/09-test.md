---
ticket: AP-63
stage: test
role: tester
result: pass
commit: 508b91bbc86dcde1d66bef08a53149a55b419d6a
model: sonnet
tokens_in:
tokens_out: total 37421
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Pass. 20 cases run, 0 failed. CI on the commit: success (given by the caller). No heavy slot was held; no container,
browser or show was started; no outside call was made. Only loopback reads and `--look` were run against the live
service, read-only. One test process ran at a time.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | Plan-decision cond. 2: `git diff bdceaeb 508b91b` on `board-lag`, `test_show.py`, `index.html` | no difference, so the measurement stays valid | empty diff, exit 0 |
| 2 | Cond. 7: pushed-at time vs `git log -1 --format=%cI bdceaeb` in my clone | equals the time in `06-lag.md` | `2026-12-22T12:54:23Z`, equal |
| 3 | Cond. 7: `page: head` commit has f7b460b as ancestor | ancestry exit 0 | `87d590f...` is a descendant, exit 0 |
| 4 | Cond. 7: poll lines in `06-lag.md` about 30 s apart, last within 900 s, exit code matches the last line | yes | 11 polls, +21 to +325 s, last line "shown ... after 325 s", exit 0 (by reading) |
| 5 | Cond. 6 / item 1: `board-lag --look AP-63 in-review` live | `timer: active, enabled`, `source branches`, exit 0 | exactly that, "shown AP-63 in review", exit 0 |
| 6 | Cond. 6: `curl` `/version` on loopback | head after f7b460b | `head 87d590f`, started `f7b460b` |
| 7 | Cond. 6: `/deploys`, first `deployed` record holding f7b460b (read only `result`, `after`, `started`) | present, no hand step | `2026-12-22T12:20:05Z deployed f7b460b03c` (group show); earlier `units-installed` 12-21 17:10 and later deploys `deployed` |
| 8 | Full offline suite `test_board_lag.py` | all pass | 41 tests OK in 77 s |
| 9 | `seen_to_fail.py 1/2` (broken versions must be caught) | all caught | 17 broken, 0 not caught |
| 10 | `seen_to_fail.py 2/2` | all caught | 17 broken, 0 not caught (34 in all) |
| 11 | `tools/check_ci_tests.py` | exit 0 | "14 run, 1 listed", exit 0 |
| 12 | Wrong input: `--limit 901` | refused, exit 2 | "limit above 900 or not above 0", exit 2 |
| 13 | Wrong input: state `bogus`, time `notatime`, no arguments | usage phrase, exit 2, no traceback | all exit 2 with the fixed phrase |
| 14 | Odd characters: key `AP-63;x` and key with a newline | refused, exit 2 | usage phrase, exit 2 |
| 15 | `--poll 99` (above the default) | refused, exit 2 | "poll above 30 or not above 0", exit 2 |
| 16 | Key as prefix: `--look AP-6 in-review` while AP-63 is in review | not shown, exit 1 | "not shown AP-6 in review", exit 1 |
| 17 | Wrong column: `--look AP-63 in-progress` | not shown, exit 1 | "not shown", exit 1 |
| 18 | Service unreachable: `--port 1 --look` | no page, exit 1, no hang or traceback | "no page, source other", exit 1 |
| 19 | Time far in the past (08:00Z) | over the limit at once, exit 1 | "not shown within 900 s", exit 1 |
| 20 | Same command twice (`--look` run in cases 5, 16-18 repeatedly) and clone left clean | same answers, `git status` clean | same answers, clean |

Conditions that name the tester: 2 (case 1), 3 and 4 (covered by the suite and broken versions, cases 8-10), 5 (cases
12, 15), 6 (cases 5-7), 7 (cases 2-4 and 9-10: the four named broken versions are among the 34), 9 (README read, by
reading: limits named). Condition 7's own hand application of the four broken versions was done by the committed
script, not by hand.

## Decisions and open points

- Item 2 rests on the measuring tester's record `06-lag.md` (325 s, limit 900 s). I judged it against what I could
  read myself (cases 1-4). I did not repeat the measurement, which needs one pushed move.
- I did not read the page's `/deploys` beyond `result`, `after`, `started`.

## Workflow observations

- None beyond the decider's.
