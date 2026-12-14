---
title: Token budget
status: draft
owner: the supervisor
last_updated: 2026-12-14
---

# Token budget

Cost is a design constraint. The numbers below are placeholders until AP-10 settles how agents are run and
billed; the rules are not.

## Rules

1. **Scripts over model.** Anything deterministic (moving a ticket, writing a run record, exporting the board,
   cutting a video, measuring an attempt) is a tool in `tools/` or a service, and the agent sees its one-line
   result.
2. **The inner loop is code.** Attempts, search and replay run without a model. A model plans a batch of
   experiments and reads a summary of the results.
3. **The cheapest model that does the stage.** Start from the table; the retro moves a stage up or down with
   evidence.
4. **Small standing context.** `RULES.md` is paid for in every session, so it stays short; stage detail is in
   the stage's skill and loads only with it. Stable prefixes first, so the prompt cache hits.
5. **Fresh context per stage.** A stage reads the ticket and the records it needs, not the previous stage's
   transcript.
6. **Summaries before sources.** Each run record starts with a summary the next stage can stop at.
7. **Every run record carries its token count and model**, so the retro can see where the money went.
8. **A budget is a gate.** A stage that reaches its ceiling stops and records why; raising a ceiling is the
   supervisor's call in the retro, not the stage's.

9. **Each run mode has its own gate (AP-9).** Subscription mode pauses at 80% of the 5-hour or the weekly limit
   until that window resets. API mode pauses at a daily and a monthly spend ceiling. In either mode, if the
   number its gate needs cannot be read, the workflow pauses.

## Starting table

| Stage | Model tier | Why |
|---|---|---|
| intake, chat triage, stream commentary | smallest | high volume, low stakes |
| product review, safety check, test intent, review | middle | reading and judgement over a bounded input |
| plan, build, test | middle, largest on a recorded reason | most of the volume is here |
| architecture, decider, retro | largest | few calls, decisions that everything else inherits |

Ceilings per stage and per day: to be set with the first real tickets.
