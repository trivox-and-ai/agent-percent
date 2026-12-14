---
ticket: AP-17
stage: review
role: reviewer
result: merge
commit: dce581fe29d1224b2ae6d5fe4ac676d38eecd0b3
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 32890
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Every Definition-of-Done item is proven; no blocking finding. Guard tests (12) and board self-test (24) pass here, the board validates.
Two notes: the hook fails open when its file is missing, and some changed files are not needed by the ticket.

## What was done

Read the ticket, the diff, the build record and the evidence. Ran the tests and tried to get around the guard.

## Evidence

DoD proof:
1. Cache of five minutes, asks again when older: `test_usage_is_asked_again_only_after_five_minutes` (290 s vs 310 s), passes here.
2. Deny at or above 80% with window, percentage, reset time: `test_at_the_limit_either_window_stops_work` checks all three parts; passes.
3. Continues after reset: `test_over_the_limit_nothing_is_asked_until_the_reset` (reset in the past gives exit 0 after one ask); passes.
4. Unreadable usage denies and names `AGENT_PERCENT_USAGE_OVERRIDE`: ten malformed answers plus a missing command; passes. I also ran the hook with no `claude` on PATH: exit 2 with the override hint.
5. Agents are covered: matcher `*` in settings.json (tested); `evidence/live-stop.txt` shows an Agent's Bash call denied mid-work.
6. One haiku call, `--max-turns 1`, no tools, marked `AGENT_PERCENT_PROBE` so it cannot start itself (test asserts the probe is marked and the override passes); cost stated in the build record (0.0006 USD).
7. Retro fixes: reviewer, tester, supervisor, finish skill changed as described; `board.py promised()` refuses a changed DoD, and `--self-test` passes (24 tests); before/after evidence present.
8. Retro opens tickets sparingly: supervisor.md and finish SKILL.md changed; session record notes the maintainer's rule.
9. Tests seen to fail first: `evidence/tests-before.txt` holds 19 FAIL lines with denials off, `tests-after.txt` is green; live stop at 5% threshold and a 50 to 81% change shown in `live-stop.txt`.

Attempts to break it (run in my clone with XDG_CACHE_HOME in my own directory):
- Hook with `CLAUDE_PROJECT_DIR` unset and no `claude`: settings command `[ ! -f "$f" ] || ...` would skip the guard when the file is missing (fails open); with the file present it denied (exit 2).
- Threshold values `nan`, `99`, `much`: only lowers, bad text denies (covered by tests, passes).
- Concurrent sessions: one probe only (test passes).
- Damaged cache, clock set back: asked again (tests pass).
- `board.py validate` after the rank renumbering: valid, 17 tickets.

## Findings

- Note, `.claude/settings.json` (new PreToolUse entry): `[ ! -f "$f" ] || python3 "$f"` lets every call through when the file or `CLAUDE_PROJECT_DIR` is missing. It protects sessions in clones without the file; the guard's header names removing the file as a limit. Not blocking.
- Note, `board/backlog/011-AP-5.md`, `docs/decisions/2026-12-14-operational-agent.md`, `STATUS.md`, the renumbered `board/backlog/*` and the session record: not needed by any DoD item. The build record discloses them and the decision is the maintainer's, so I do not block.
- Note, `.claude/agents/tester.md`, `reviewer.md`: wording is now a little ragged (line breaks). Cosmetic.

## Decisions and open points

None open.

## Workflow observations

The diff command changed in reviewer.md excludes `runs`; the instruction I was given used the older form, which worked.
