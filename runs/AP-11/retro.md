---
ticket: AP-11
stage: retro
role: supervisor
result: done
model: claude-opus-5-5
tokens_in:
tokens_out: total 50315
started: 2026-12-14
ended: 2026-12-14
---

## Summary

The flow worked on its first ticket: one build, one review, no loop. Its weak spot is the end: the gate closes a
ticket whose retro proposals were never settled, and fixes applied after the review are seen by no reviewer.

| Stage | Assessment |
|---|---|
| Build | Good. The new test was seen to fail first and the limit of the gate was stated openly. The Workflow observations section is empty, and so are the token counts. |
| Review | Useful but mostly confirming. It re-ran the tests and found the gap in the ticking order. It records no attempt of its own to break the gate, and called item 4 "proven in definition" without noting that nothing checks the outcomes. |

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `tools/board.py`, `check_records`: also refuse when a numbered row of the proposal table in `retro.md` has an empty last cell, naming the row. Add a test to `tools/tests/test_board.py` and see it fail first. Add "or with an unsettled proposal" to the `move` row in `board/README.md`. | In a throwaway copy of `9ea7318` with all items ticked, a retro with one proposal and an empty Outcome was accepted: `AP-11 moved: in-review -> done`. The ticket promises that each proposal ends settled. | fix | applied, with a test; a row without an Outcome cell is refused too |
| 2 | `.claude/skills/finish/SKILL.md`, step 4, add: "If a fix changes code (a tool, a test, a hook or CI), commit it and run a new review (step 2) before closing; do not repeat the retro." | Step 2 asks for a new review after a non-trivial fix, step 4 says only "apply it". Proposal 1 changes the gate itself after the only review, which covered `8e2d99c`. | fix | applied |
| 3 | `board/backlog/002-AP-3.md`, Definition of Done, add: "`tools/runlog.py` fills the model and token counts of a run record, or records that they are unavailable". | The `finish` skill and the AP-2 build record both leave token counts to AP-3, but no item of AP-3 mentions them. Both build records have empty counts. | fix | applied |
| 4 | `.claude/agents/reviewer.md`, in the paragraph on the record, add: "Under Evidence, list what you tried in step 3 and what happened." | `02-review.md` lists the existing test suite, `validate` and reading; of the gate it says "not tested further". Step 3 asks for attempts to break the change, and the record cannot show whether any were made. | fix | applied |
| 5 | `.claude/skills/finish/SKILL.md`, step 5, begin with: "Tick the items that only the retro and its settled proposals could prove." | First note of `02-review.md`: step 2 allows ticking only what the review proves, while `move done` needs every item ticked. | fix | applied |

## What was done

Read the ticket, both run records, the evidence, the diff and log of `main..HEAD`, the rules, both agents, the
`finish` skill, the board tool and its tests, and tickets AP-3 and AP-6. There are no earlier retros to compare with;
the AP-2 build record was read instead.

## Evidence

- Gate check for proposal 1: `git archive HEAD` unpacked into a temporary directory, all items ticked, a `retro.md`
  with `result: done` and one unsettled proposal, then `python3 tools/board.py --root <copy> move AP-11 done`.
  It was accepted. The real board was not touched.
- `gh pr checks`: the `board` check passes on the pull request.

## Decisions and open points

- The gate cannot prove that a different agent wrote a record. No proposal: the build record states it, and AP-6
  already asks for a check that separates proposer from decider.
- No deletion is proposed. The one line added to `RULES.md` is what starts this flow.

## Workflow observations

- Cost: the review's count is 59078 tokens; the build's is unknown, so the stages cannot be compared yet.
- The missing token counts were already noted in AP-2 and came back here (proposal 3).
- `docs/workflow.md` and `RULES.md` section 4 say the supervisor applies fixes; the `finish` skill has the session
  apply them. The skill's split is the safer one. Align the wording when AP-6 writes `/retro`.
