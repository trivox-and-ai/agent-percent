---
ticket: AP-18
stage: review
role: reviewer
result: merge
commit: 6824b479b0d1410bed4f184517e63e3944dba08d
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 42446
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Second review. The items that blocked the first review are now proven: host, route and picture checks seen to fail, a
timed attempt with versions, and the pm rewrote the two stale items. 25 tests pass, board valid. No blocking finding;
four notes.

## What was done

Read the ticket, diff (53 files), 11-build.md, 08-review.md, 10-pm.md and the evidence. Ran the tests, a mutation of my
own, and probed the page server.

## Definition of Done

- Agent loop (read, idea, route, result, lesson; manner of the reference episode; ideas kept with reason and chained; an idea gets further than the best before): `agent.py` and `evidence/ideas.txt` (15 ideas, most "better", chained). Accepted as in review 1.
- Script plays attempts, tokens recorded, stop at the AP-17 limit: tokens per idea in `ideas.txt`; the rewritten `test_at_the_limit_nothing_is_sent` asserts which program starts. Proven by unit test, not live.
- Page shows game, idea, map, clock, best, time to reach; failures; thinking and searching: in `index.html`/`serve.py`. Accepted on the code; I did not open a browser.
- One command starts, one opens, one stops: `services/runner/show`. Accepted.
- Public-address service only, no other port, known host names and paths, check seen to fail: `services/web/live/check.py`, `evidence/page_check.py` and the unit tests. I removed the host check in a copy: `test_it_listens_on_the_loopback_address_only` and `test_the_public_name_only_when_it_is_set` failed. My probes: unknown, missing, lookalike Host gave 403; odd paths 404. The VPN side cannot be shown from here, and the item says so.
- Nothing but this screen in the picture, seen to fail: `evidence/round-2-checks.txt` section 2 (mutations: a stranger frame published, a window naming the game). Proven.
- Agent text checked for private data: allow-list `PLAIN` plus `leaks()`; I ran 16 strings (paths, mail, IPv4, IPv6, URL) and each was withheld. Proven.
- Attempts timed by ADR-003 and recorded with versions: lab records time, route version and engine and data versions (test seen to fail first); E1M1 gave 18.89 s through the lab twice. No E1M2 time yet, which the item does not demand.
- Load measured: 38 % of a processor and 110 MiB on one attempt, and 86 %/201 MiB earlier. Accepted as input for AP-4.

## Evidence

- `python3 services/runner/test_show.py`: 25 tests OK. `python3 tools/board.py validate`: valid, 26 tickets. `--self-test` OK.
- Host-check mutation in a copy: 2 tests fail. The copy was removed.
- Page server on a spare port with a story file holding a bad line, a non-object line and a mid-line offset: `/story` skipped and counted the damaged lines (`damaged: 2`). `after=-1` and a huge `after` were handled. `after=x` gave 400. Host `LOCALHOST` is refused (403); this is strict but safe.
- `check.py` needs the pid file that `show` writes; run on its own against a bare server it stops with FileNotFoundError. That is not a way around a guard.

## Findings

- NOTE, `services/runner/agent/agent.py` `leaks()`: a plain domain such as `www.example.com` passes (shown), as do spelled-out forms like "bob at example dot com". Own names and addresses are caught. The private list is still missing on this server, so names of people are not checked; the build record says the maintainer was told.
- NOTE, `services/web/live/check.py:` fails with a traceback, not a message, when `page.pid` is missing.
- NOTE, `tools/board.py`, `tools/tests/test_board.py`, `.claude/agents/pm.md`, `.claude/rules/RULES.md` (pm rule, cites the admin session), `docs/workflow.md`, `CLAUDE.md`, `admin/sessions/*`, the board renumbering and AP-21 to AP-26: no DoD item needs them; they come from the move to the server and the maintainer's session. The RULES addition adds a duty and loosens nothing.
- NOTE, `/story` reads the whole file when a page opens; build record hands it to AP-26 and AP-22. The page's re-request after a broken picture was not seen in a browser.

## Decisions and open points

No idea of the agent has left E1M2 with a time yet; it needs `show think`, which only the maintainer starts. This is a Definition-of-Done item only as the agent's first result "gets further", which ideas.txt shows.

## Workflow observations

The mutation script in the evidence made "seen to fail" cheap to repeat; the finish skill could ask for it with every guard.
