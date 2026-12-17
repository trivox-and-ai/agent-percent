---
ticket: AP-45
stage: review
role: reviewer
result: merge
commit: 222c449466d05ad92b1fa7277e3c5f67f8634f56
model: claude-sonnet-5-5
tokens_out: total 26715
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Review of the process change from the AP-45 retro (proposals 1 and 2) and note 1 of `runs/AP-28/12-review-process.md`.
Both retro sentences are applied word for word, the heavy-slot clause answers the AP-28 note, nothing is loosened and
nothing contradicts. No blocking finding; one note.

## What was done

Items (no ticket DoD for this change; the retro table and the AP-28 note are the source):

- Proposal 1, `.claude/agents/tester.md` step 1, after "run its failed cases first.": the retro's sentence is present
  verbatim (only re-wrapped). Proven by reading the diff against `runs/AP-45/retro.md`.
- Proposal 2, `.claude/skills/finish/SKILL.md`, first paragraph, after "...until that version makes it fail.": the
  three sentences are verbatim. Proven the same way.
- AP-28 note 1 (skill should tell the caller to check the heavy slot first): step 2 now says "Tell the tester whether
  the heavy slot is free" and gates the test-show permission on "the slot is free". Consistent with `tester.md` step 3
  ("only when your caller says the heavy slot is free") and the decision file. Proven by reading.
- Only these two files changed outside `runs/`; both are needed by the items above.

## Evidence

- `git diff base...HEAD -- . ':!runs'`: 2 files, 8 insertions, 3 deletions.
- Grepped `heavy`, `plan-decision`, `conditions` in the agents, skill and `docs/workflow.md`: no conflict. The new
  tester step does not touch review records (a plan decision is not one), so "Do not read the review records" holds.
- Existing `*plan-decision.md` files (AP-28 `06`, AP-45 `06`, `10`) have conditions that name the tester ("What the
  tester runs", condition 10); the glob matches them and "latest" selects the re-decision.
- Tightens: adds duties (run conditions or say why not; script of exact-text replacements; tell the tester the slot
  state). The test-show permission is narrower than before (needs a free slot). No guard, rule or gate loosened.
- Not run: these are prose changes, no code to execute.

## Findings

- note, `.claude/agents/tester.md` line 12-13: a tester given a ticket with no plan decision (none exists) has nothing
  to read; the sentence does not say that is fine. Reads as "if there are none, nothing to do"; harmless.
- note, the retro's Outcome column says "applied on the process branch ... with its own compliance and review"; this
  record is that review.

## Workflow observations

None.
