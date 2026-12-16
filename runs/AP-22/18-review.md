---
ticket: AP-22
stage: review
role: reviewer
result: merge
commit: ea832e2ba0257d1fc1b177b991a2e3809e31d0a5
model: claude-sonnet-5-5
tokens_out: total 41971
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Merge. All three Definition-of-Done items have proof on the shared server (build 20.5 %, test 2.5 % of one core; arrivals 0.1 to 0.3 s). No blocking finding. The AP-41 merge came after the measured runs; it touches only the start gate and port parsing.

## What was done

Read the ticket, the diff base...HEAD without runs (12 files, all needed by the ticket), the build record, tests 15 and 16, and the diff since the tested commit 2aa27c5 (the AP-41 merge, ed218f4). Did not start the show, a lab container or a browser.

## Definition of Done

1. At most 25 % of one core over ten minutes from `show start` with no film stored, picture moving. Proof: `12-build.md` 20.5 %; `15-test.md` 5.8 %; `16-test.md` 2.5 % with a render counted. Three runs on this server, all under 25 %. Not re-run by me (told not to). The engine, lab and page code is unchanged since those runs. Accepted.
2. At rest nothing rendered, replayed or written; one film per new best, five-minute bound, kept across restarts; picture within 2 s on every arrival. Proof: `16-test.md` rows 2 to 8 (no engine, no `live.jpg` change at rest; arrivals 0.13 to 0.27 s; a render started exactly 300 s after the previous; no second render for an equal best). The cold start is met by `show start` holding back until the first film exists (test note A); the ticket's reworded item counts a try right after `show start`, so I accept it.
3. Measured on the server, method written, seen to fail first. Proof: method in `12-build.md` and `16-test.md`; before-figure 83 %, 32 of 81 new checks failing on the old tree, 20 of 21 mutations caught (survivor argued equivalent). Not re-run by me.

## Evidence

- `python3 services/runner/test_show.py` at ea832e2ba0257d1fc1b177b991a2e3809e31d0a5: first run 100 tests, 1 failure (could not capture which); then 5 runs in a row and 4 in parallel, all `Ran 100 tests ... OK`. Judged load-sensitive timing, see note.
- `python3 tools/board.py validate`: board is valid, 42 tickets.
- Guard (`services/runner/guard start`, from this worktree) with the variables an agent could set: none, port only, lab only, port `08018` with a lab, public lab with port 8099 were all refused (exit 2); port 8099 with `agent-percent-lab-x` allowed (a test show, as AP-41's README names). No way around seen.
- `git diff 2aa27c5 HEAD -- services` is exactly AP-41's `guard`, the guard calls in `show`, strict `page_port` in `serve.py`, README lines and tests; no film or lab code.
- Searched the added lines for home paths, addresses, tokens and e-mail: none (127.0.0.1 only).
- Not tried: a live run, a real browser, the public funnel.

## Findings

- note, `services/runner/test_show.py`: one of six runs of the suite failed once (1 failure) and could not be reproduced in nine more runs. Probably timing under load; worth a look if it recurs in CI.
- note, `runs/AP-22/16-test.md`: the tests ran at 2aa27c5, before the AP-41 merge. The merge changes only `show start`/`think`/`stop` gating and port parsing, and the suite (100 checks) passes on the merged head. A live re-run after merge is not needed for the figures.
- note, `board/in-review/001-AP-22.md`: the Definition-of-Done boxes are unticked; the build record says this is deliberate.
- note: the five-minute bound and a browser through the public funnel were measured only by unit checks and loopback.

## Decisions and open points

None blocking.

## Workflow observations

The merge of main into the branch was recorded in the build record, which made the post-measurement change easy to bound.
