---
ticket: AP-52
stage: review
role: reviewer
result: merge
commit: bed1ba9200ca06f1a5fb112d66e7759837dc3826
model: sonnet
tokens_in:
tokens_out: total 32131
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Review of the process branch that applies the settled outcomes of AP-52's retro (`runs/AP-52/retro.md`). The change
matches the three fixes, the CI split and the two new Bugs. No blocking finding. CI on this commit was running and is
left to the merge, as the prompt says.

## Definition-of-Done items (the settled proposals)

| Item | Proof |
|---|---|
| Proposal 1: finish step 2 names the test record's path in the reviewer's prompt; an early review is not rerun | Diff of `.claude/skills/finish/SKILL.md`: the sentence is there, word for word |
| Proposal 2: README line on deleting a test show's films | Diff of `services/runner/README.md`: sentence present |
| Proposal 3: the decider checks that each command exists on the decision's commit | Diff of the finish plan paragraph: present |
| Proposal 4: Bug for the usage guard | `board/backlog/041-AP-78.md`, with a checkable DoD including a broken version seen to fail |
| Coordinator note: `test_show.py` in its own job, no limit loosened | `ci.yml`: new job `show`, `timeout-minutes: 5`, checkout and one step; `board` keeps 5; no other limit changed. `python3 -B tools/check_ci_tests.py`: "15 run, 1 listed" |
| Extra Bugs AP-79, AP-80 | Both carry a DoD; `board.py validate`: valid, 75 tickets; next free key AP-81 is right |

## Evidence

- `python3 -B tools/check_ci_tests.py`: exit 0.
- `python3 tools/board.py validate`: board valid, 75 tickets.
- Checked the new job has no dependence on the `board` job (no `needs`, own checkout; `test_show.py` needs no setup step).
- Searched for other documents naming the board job's content or `test_show` in CI (`docs`, `STATUS.md`): none made wrong.
- Looked for a loosened guard or limit: none; the skill text only adds requirements.
- Private data: `python3 tools/check_private.py files` exit 0; it warns that the private list is missing on this
  server, so names and streets were not checked. It refused no input.
- CI on the commit: running at review time; not read, as instructed. The merge needs its result.
- I did not run `test_show.py` (heavy; the slot is not mine). The builder's run (352 tests, OK) is on a commit whose
  diff since touches only records and tickets for that file; the new job's real pass is shown by CI.

## Findings

- Note: `runs/AP-52/16-build.md` records two known random test failures (AP-71 and, newly, AP-80); both are filed.
- Note: the "files no DoD item needs" list: `board/backlog/042-AP-79.md` and `043-AP-80.md` are outside the retro's four proposals but are named in the build record as coordinator-requested Bugs; harmless.
