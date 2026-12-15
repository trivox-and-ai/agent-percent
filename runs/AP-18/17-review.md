---
ticket: AP-18
stage: review
role: reviewer
result: merge
commit: 20704870b7c0c14d6aa5e24cd9e332a668d0b544
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 33911
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Round 3 review of 2070487. Every Definition-of-Done item has proof; the 51 checks pass, the limits guard held against
every odd value I set. No blocking finding; four notes.

## What was done

Read the ticket, the diff against base, 15-build.md and the evidence of the two live runs. Ran the checks and probed
`show limits`. Did not start the show, a lab container or a browser, as told. The VPN side and the page in a browser
I could not see.

## Definition of Done

- Agent loop, manner of the reference episode, ideas kept and chained: `agent.py`, `evidence/live-run-2/summary.txt` (ideas 17 to 19 each with question, looks, reason, result, lesson, tokens; later ideas build on earlier). Proven by the record, not rerun.
- An idea of the agent gets further than the best before: ideas 17 and 19 got 683 and 16 units nearer the next goal (live-run-2). Met in the item's words; the gain of 19 is small, noted.
- Script plays attempts, no model while one runs, tokens per idea, stop at AP-17 limit: tokens 15651, 16222, 23357 in the summary; unit test on the limit passes.
- Page shows game, idea, map, clock, best, time to reach, failures, thinking and searching: `index.html`, `serve.py`, screenshot `live-run-2/1-after-three-ideas.png` named in the summary. I did not open a browser.
- One command to start, open, stop: `services/runner/show`; `show limits` run by me.
- Public-address service only, known host and paths, check seen to fail: `check.py`, unit tests, mutation list in `round-3-checks.txt`. Passed in my run; VPN side not reachable from here.
- Nothing but this screen in the picture, seen to fail: `round-2-checks.txt` section 2 and round 3 mutations.
- Agent text checked for private data: `leaks()` and its tests pass.
- Attempts timed by ADR-003 and recorded with versions: tests; E1M1 time through the lab. No E1M2 time yet, which the item does not demand.
- Load measured: recorded in earlier rounds, accepted in review 2.

## Evidence

- `python3 services/runner/test_show.py`: 51 tests OK. `python3 tools/board.py validate`: valid, 26 tickets.
- Round 3 checks were seen to fail on the code before the build: `round-3-checks.txt` part 1 shows 10 failures and 16 errors (I read it; I did not repeat the mutation run).
- Limits guard: no setting gives `--cpus 1 --memory 1g`. I set LAB_CPUS to 0, 0.0, 00, .0, -1, 4 (refused, or refused without LAB_RAISE); LAB_MEMORY to empty, 0g, 0m, 00m, "1g;x" (all refused). 0.5 and 4 with LAB_RAISE=yes were taken, as designed.
- Scan of the diff for tokens, home paths, mail, addresses: only test strings built to be split ("10.0" + ".0.7"). `check_private.py files` finds nothing; its private list is missing on this server, so names are not checked.

## Findings

- NOTE, `services/runner/show` limits(): `LAB_RAISE=yes` in the environment lifts the lab's limits. The script's own text states it; it stops mistakes, not an agent that means to. No decision file is named for it. Ask the supervisor to add one line to `docs/decisions/2026-12-15-the-first-server.md` or similar.
- NOTE, live-run-2 summary: the lab's replay of the unchanged best route at start is an attempt event with "better": true. The page's idea list is not affected; whether the map reads the flag was not checked.
- NOTE, files with no Definition-of-Done item behind them: `.claude/` agents and rules for the pm, `CLAUDE.md`, `STATUS.md`, `admin/sessions/*`, `docs/workflow.md`, `tools/board.py` and its test, the board renumbering and AP-21 to AP-26, the decisions files. They come from the move to the server and the maintainer's session (as in review 2).
- NOTE, `tools/check_private.py --self-test` has one timing error on this loaded computer, on the unchanged tree too; outside this ticket.

## Decisions and open points

Needs the next live run: the first E1M2 time by the ADR-003 rule, and the page seen in a browser by a viewer (AP-21).

## Workflow observations

Round 3's habit of stating why a fault was possible and which other members were searched for made this review short.
