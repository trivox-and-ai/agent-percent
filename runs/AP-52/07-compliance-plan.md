---
ticket: AP-52
stage: compliance-plan
role: compliance
result: clear
commit: a9bc4cff7cc47b1cdc2904a77642377058867ea7
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 29741
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. This is the light look at the addendum `06-plan.md` that condition 18 of `05-plan-decision.md` asks for. The
addendum adopts conditions 1 to 22, adds no new data, place or spend, and quotes counts only. My first look
(`02-compliance-plan.md`) and its fixture conditions stand.

## What was done

Read `06-plan.md`, `05-plan-decision.md` (conditions 10, 13, 15, 18, 19, 22) and `02-compliance-plan.md`. Ran
`python3 tools/check_private.py commits base..HEAD`: it found nothing, and warned that the private list is missing in
this clone, so names were not checked. I did not open the show's checkout, any results file or any credential.

## Evidence

1. **Touches:** the addendum quotes one read of the show's `story.jsonl`: two integers, two bands, a `better` count,
   an empty list of ids. No route, text, place, path to a secret, host or person appears in it. The date and times
   quoted are public (the deploy record has them).
2. **Ends up:** the run record only (public, by design). Nothing goes to another company; no new service.
3. **Less:** the read was counts only, one file, opened `O_RDONLY | O_NOFOLLOW`, regular files only. That is the least
   that answers condition 15.
4. **Failure:** the read reports unreadable lines as a count (0), not their content. Fine.
5. **Licence and money:** nothing new added; no spend; no container, browser or show started.
6. **Condition 10 (usage guard):** adopted as written; the stand-in refuses the guard's call and never touches the
   shared cache or the switch variables. This looks after the guard's integrity, which I agree with.

## Decisions and open points

- **Point 4 of the addendum (a throwaway script instead of the committed one):** compliance has no objection. The
  read was read-only on one file, counts only, nothing was written, and the output carries nothing private. The
  script was not kept, which only affects how the reviewer can check it. That is the decider's ruling, not a
  compliance gate. The first committed `live` run against the show's story must still be marked "reads another
  checkout" and print counts only, as condition 13 and 15 say; I will check that in the second look.
- For the second look I will check: the fixture holds only the listed fields (02's conditions); the `live` mode prints
  counts and ids only; the broken-version script and the stand-in model's counter file hold no private value; the
  page line is written with `textContent` through `shown()`.

## Workflow observations

None.
