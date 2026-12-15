---
ticket: AP-18
stage: review
role: reviewer
result: change
commit: fa2d9f93f54762ee02df475fc43e04197d63707d
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 29610
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The agent, lab and page are real and the 12 tests pass, but three Definition-of-Done items are unproven, as the build
record itself says, and two "seen to fail" checks are not shown. The ticket's DoD was not rewritten to the decision of 2026-12-15.
Verdict: change.

## What was done

Read the ticket, the diff (51 files), the build record, the decision on the first server and the evidence. Ran
`python3 services/runner/test_show.py` (12 OK). Probed the page's host check.

## Definition of Done

- Agent repeats read, idea, route, result, lesson: proven by agent.py and evidence/ideas.txt (15 ideas).
- Manner of the reference episode: ideas.txt shows questions about what stopped the attempt; accepted.
- Ideas kept with reason, result, lesson, building on earlier ones: ideas.txt, ideas 2 to 8 chain. Accepted.
- An idea gets further than the best before it: idea 8 reaches the blue key. Accepted.
- Script plays, no model during an attempt, tokens recorded, stop at the AP-17 limit: tokens recorded; the stop is tested only by a unit test, never seen live. Accepted.
- One page shows game, idea, map, clock, best, time to reach: in code only; I did not see it running. Accepted on the code.
- Failures shown with where and why: in code. Accepted.
- Thinking and searching shown: in code. Accepted.
- A stranger understands after two minutes: NOT PROVEN, nobody has watched.
- One command starts, one opens, one stops: `show start|open|stop` exist.
- Page opened from this computer only, by a check seen to fail: NOT PROVEN, and not true by design now (public through the VPN service). Host-name test exists; never seen to fail.
- Nothing but this screen in the picture, check seen to fail: tests exist; "seen to fail" not recorded. NOT PROVEN.
- Private-data scan of agent text: in code (check_private Scan) and tests. Accepted.
- Attempts timed by the rule of ADR-003: NOT PROVEN, no attempt left the level; versions are recorded.
- Load on processor and memory measured: once, while replaying (86 percent, 201 MiB). Accepted as input; AP-22 and AP-4 need more.

## Evidence

- `python3 services/runner/test_show.py`: 12 tests OK.
- Started `serve.py` from the clone and sent requests: Host `evil.com` gave 403, `127.0.0.1.evil.com` gave 403, `localhost:8018` gave 200, a `/../serve.py` path gave 404. (The port may have been served by an already running instance; the server process I started was gone when I tried to stop it, so this is weak evidence.)
- Did not run the container lab, the agent or the browser.

## Findings

- BLOCKING, board/in-review/001-AP-18.md DoD: the two-minute viewer test, the ADR-003 timing and the "seen to fail" checks for the host and picture guards are unproven (06-build.md says so). The "this computer only" item contradicts the decision of 2026-12-15 and still stands as written; either the pm rewrites the DoD (the build record asks for this) and the remaining items are proven, or the items move to AP-21 by a recorded decision. The finish skill cannot tick them as they are.
- NOTE, tools/board.py and tools/tests/test_board.py: the `cancelled` column is added; no AP-18 DoD item needs it. It is tested, but belongs to another ticket.
- NOTE, .claude/rules/RULES.md, .claude/agents/pm.md: a new rule and an agent that no DoD item needs; the rule cites the admin session of 2026-12-14.
- NOTE, 06-build.md: `story.jsonl` vanished from the results and a resting show may give the page no story; unexplained. check_private self-test timed out under load.
- NOTE, tests/CI and the docs/STATUS/board reshuffle (AP-21 to AP-26, renumbering) are not needed by the DoD; they come from the move to the server.

## Decisions and open points

Re-review after the pm rewrites the DoD and the missing proofs (or their move to AP-21) are recorded.

## Workflow observations

The build record is honest about what is unmet, which made the review short.
