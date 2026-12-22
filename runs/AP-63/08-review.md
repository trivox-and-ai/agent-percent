---
ticket: AP-63
stage: review
role: reviewer
result: merge
commit: 508b91bbc86dcde1d66bef08a53149a55b419d6a
model: sonnet
tokens_out: total 44033
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Verdict merge. All three items are proven: I read the live timer and source myself, the measured lag (325 s, limit 900 s)
is a fresh tester's record on an instrument that has not changed since, and the check is committed and seen to fail.
No blocking finding.

## What was done

Read the ticket, the diff, `05-build.md`, `06-lag.md` and all of `04-plan-decision.md` with its ten conditions. Re-ran
the suites and the live read-only checks myself.

## Evidence

CI on 508b91b: `gh run list --repo trivox-and-ai/agent-percent --commit 508b91bb...` gave run 51063922374, workflow CI,
pull_request, completed, success, 4m30s.

Definition of Done:

1. Timer active, `source: branches`, deployed with no hand step. I ran `python3 -B infra/prod-server/board-lag --look
   AP-63 in-review` in my clone: `timer: active, enabled`, `source branches`, exit 0. `/version` gave head 87d590f.
   `/deploys`: the first record holding f7b460b is `deployed`, started 2026-12-22T12:20:05Z.
   `git merge-base --is-ancestor f7b460b 87d590f` exit 0. "No hand step" rests on the coordinator's statement
   (condition 6); the public record does not say who started a deploy. Proven as far as it can be.
2. At most 15 minutes. `06-lag.md` (fresh tester, own clone): pushed-at time 2026-12-22T12:54:23Z equals the committer
   time of bdceaeb, which I read myself. Polls about 30 s apart, last line `+325 s: in review, source branches`, exit 0.
   The limit is 900 s. I cannot repeat this run (the push happens once); a fresh tester made it, not the builder, as the
   decider ruled. Condition 2: `git diff bdceaeb 508b91b -- infra services/runner/test_show.py
   services/web/live/index.html` is empty (the only later change is the record), so the observation stands.
3. Committed and seen to fail, record quotes time and timer. `infra/prod-server/test_board_lag.py` (41 tests) and
   `runs/AP-63/seen_to_fail.py` are committed; CI runs the test file. I ran the suite in two parts (19 tests OK, then 22
   tests OK) and `seen_to_fail.py` 1/2 and 2/2: 17 broken versions each, 0 not caught. The record quotes 325 s and
   `timer: active, enabled`.

Step 3, what I tried: ran the check live with `--look` (passes against the real page); every broken version is applied by
the script in a copy and was caught; `tools/check_private.py files` exit 0 (with its warning that the private list is
empty here); read the diff for secrets or personal data and found none; read the README's limits (condition 9) and the CI
step. Conditions 3 and 5 (pipe, no file; limits only lowered) are covered by tests I ran and by broken versions.

Plan-decision "What would make me revisit": CI red: no, green. Measuring run ending in exit 2: no, exit 0. The
maintainer answering a request: nothing in the diff says so. Instrument changed: no. Another ticket branch pushed or a
merge during the run: I cannot see other pushes from a clone without a remote; `page: head` stayed 87d590f in every
output and `--look` still shows 87d590f, so no merge reached the live page during or since. Ruling 1 read as a loosening:
no sign of it (note 1).

Changed files no Definition-of-Done item needs: the board renumbering (`board/backlog/*` renames, edits to AP-65, AP-52,
AP-59, the new AP-70) is the pm's re-prioritisation, with `board/README.md`'s next key; `STATUS.md` is the tracker. All
are board housekeeping and none loosens a rule.

## Decisions and open points

None left to the reviewer beyond conditions 2, 6 and 9, answered above.

## Findings

- Note 1 (`runs/AP-63/06-lag.md`): the measurement began before CI had passed the commit, as the decider ruled; lag is
  counted from the commit time, so it is an upper bound. Not blocking.
- Note 2 (`runs/AP-63/05-build.md`): "nobody ran `deploy` by hand" is a statement, not a record. The decider accepted it.
- Note 3: the measured commit is not the checked one, but the instrument paths are identical (checked above).

## Workflow observations

- Judging the "revisit" line about other pushed branches needs a view of the remote, which a clone does not have.
