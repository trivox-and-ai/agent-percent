---
ticket: AP-69
stage: test
role: tester
result: pass
commit: 88367615c0eb56b9df154946ecbf10ab3e50b8e3
model: sonnet
tokens_out: total 35200
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The follow-up changes two sentences of agent rules (retro proposals 2 and 3); no code. Each new sentence is present, the old CI wording is gone from the reviewer, and the suites that read these files pass. Item 6 and conditions 8 and 10 of the plan decision belong to the merged code, which this commit does not touch.

## What was done

Read the ticket and `git diff base...HEAD -- . ':!runs'` (`.claude/agents/reviewer.md`, `.claude/skills/finish/SKILL.md`). Ran cases in the clone, one process at a time, no outside call, nothing heavy. The heavy slot was not held. Earlier test records (`08` fail, `09` pass) were read for their result only: the failed case of `08` (item 6, a call to GitHub) is not part of this change and the tester rules forbid the call, so it was not rerun.

## Evidence

CI on the checked commit: success (quoted from the prompt).

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | grep the reviewer for "every `*plan-decision.md` of the ticket" | 1 hit | 1 |
| 2 | grep the finish skill for "against the rules of the agent it gives the command to" | 1 hit | 1 |
| 3 | grep the reviewer for the new `gh run list --repo trivox-and-ai/agent-percent --commit` line | 1 hit | 1 |
| 4 | grep the reviewer for the old "If your prompt names the CI run" (should fail to match) | 0 hits | 0 |
| 5 | `gh run list --help` (local help text only) shows `--commit` and `--repo` flags, so the command named is valid | both flags | both present |
| 6 | `tools/board.py --self-test` | pass | 42 tests OK |
| 7 | `tools/board.py validate` | valid | 69 tickets valid |
| 8 | `tools/check_private.py --self-test` | pass | 84 tests OK |
| 9 | `tools/check_ci_tests.py` | pass | 13 run, 1 listed, OK |
| 10 | `tools/tests/test_devstate.py` (stage and role words against every run record) | pass | 74 tests OK |
| 11 | `services/runner/test_show.py` (CI runs it; show tests are on the heavy list) | not run | not run: heavy slot not held; the diff touches no code it reads |
| 12 | A wording case: other agent files still carry the conditional CI sentence (`tester.md:47`, `compliance.md:42`) | consistent or a note | still conditional; the retro asked only for the reviewer, so a note |

## Decisions and open points

- Not run: case 11 (needs the heavy slot). Plan-decision conditions 8 and 10 and DoD item 6 concern code and a GitHub call that this commit does not change; not rerun here, and condition 8 is forbidden to the tester by `tester.md` step 3.
- Note: the reviewer text now reads "every plan-decision" where retro proposal 3 did not ask for that; harmless and stricter.
- Note: `compliance.md` and `tester.md` still make the CI quote depend on the prompt, which the retro left as is.
- Note: no check can see these sentences fail, since they are instructions to an agent. Cases 1 to 4 prove the text only (by reading for its effect).

## Workflow observations

None.
