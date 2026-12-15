---
ticket: AP-18
stage: product-review
role: pm
result: done
commit:
model: claude-opus-5-5
tokens_in:
tokens_out: total 98400
started: 2026-12-14
ended: 2026-12-14
---

## Summary

AP-18: continue with the new text. Its screen is now a web page on this computer instead of a video player.
Next is AP-4, because every open product ticket waits for it; then AP-5, rewritten to show the search on air.
No ticket was cancelled.

## What was done

### The feedback, in the maintainer's words

1. "Why this ticket is appeared? The product is the platform that streams speedrun searching and inventing it live; not
   only creating the speedruns. THe current task ignores that" (about the first version of AP-18)
2. "But the good thing: I really like how you search the way now. This is exactly what should be available for streaming"
3. "Why did you stop? Tuning tasks and priorities should not stop the process. PM agent should rearrange ticket
   priorities, add comments and pick the most relevant ticket instead, and potentially cancel the existing one in case it
   is not relevant any more. Or rewrite/reprioritize it in case needed"
4. "I think it makes sense to implement frontend and run it locally so I can provide feedback from user perspective who
   wants to watch such a stream live"
5. "foreman should be postponed a while. And /admin interface is basically everything I write during the session. It is
   only needed if it is being run as an agent, so basicaly foreman task is the blocker for it."

### How it was understood

- 1 and 2: every product ticket shows the viewer the search. AP-18 was already rewritten for this; AP-5 was not.
- 3: the board changes while the build goes on. Nothing here waits for an answer.
- 4: "frontend" is the page on which a viewer watches the search, so it belongs to AP-18. The other reading is the whole
  website, run locally. It was not taken, because the sentence speaks of somebody who wants to watch the stream. If it was
  meant, AP-19 can be built locally before AP-4.
- 5: AP-8 and AP-7 stay last, and AP-7 stays blocked by AP-8. Postponed is not cancelled.

### Changes

| Ticket | Change | Reason |
|---|---|---|
| AP-18 | rewrite: the screen is a web page, opened in a browser instead of a video player; the Problem says who watches it and why | point 4 |
| AP-18 | Definition of Done made stricter: the page can be opened from this computer only, with a check seen to fail | a page needs an open port, the player did not |
| AP-18 | two comments: renew the plan and the first look of compliance; show the page early and do not wait for the reply | points 3 and 4 |
| AP-5 | rewrite of title, Problem and two items: on air is the live search; the picture names the idea, its reason, its place and what was learned, instead of the ticket and its stage | points 1 and 2 |
| AP-5 | P2 to P1; blocked by AP-18 and AP-4; place 3 to 2 | it brings the product to strangers, with the agent and page of AP-18 and the isolation of AP-4 |
| AP-4 | Problem corrected; two comments; place 2 to 1 | "nothing that a viewer sees can be built" is no longer true; AP-5, AP-19 and AP-20 wait for it |
| AP-16 | place 1 to 3 | product is behind support; the audit is still due before a release |
| AP-19 | comment, corrected link to AP-18, place 7 to 4 | it explains the show and is not the show; a visitor notices it sooner than a video |
| AP-20 | comment, corrected link to AP-18, place stays 5 | AP-18 asks for no video recording, so AP-20 makes it; it waits for a run that reaches the bar |
| AP-8 | P1 to P2, comment; stays second to last | point 5 |
| AP-7 | P1 to P2, comment; stays last | point 5 |
| AP-10 | comment | still needed without the foreman: AP-5 cannot run on air unattended without the API mode |
| EPIC-03 | description: the viewer watches the search for a speedrun | points 1 and 2 |
| AP-3, AP-6, AP-9, AP-12 | looked at, text unchanged | support that the feedback does not touch; they follow in their old order |

No Definition-of-Done item was removed because a check failed. The video player in AP-18 was replaced by point 4; the ticket
and stage in the picture of AP-5 by points 1 and 2.

### The next five, after AP-18

1. AP-4: stack and hosting
2. AP-5: the live search on air
3. AP-16: security practices and the first audit
4. AP-19: the three explaining screens
5. AP-20: the first video

By the 50:50 rule product is far behind, so AP-19 goes before AP-16 if the count still says so when AP-5 is done.

## Evidence

- `python3 tools/board.py validate`: `board is valid: 20 tickets`
- Ranks were set with `tools/board.py rank`; `ls board/backlog` shows AP-4, AP-5, AP-16, AP-19, AP-20, AP-3, AP-6, AP-12,
  AP-10, AP-9, AP-8, AP-7.

## Decisions and open points

- `01-plan.md` and `02-compliance-plan.md` describe a video player and no open port. The developer renews the plan for the
  page and for the agent that invents, and compliance looks at it again. Work that does not depend on this goes on.
- Outside the board and left to the developer: `STATUS.md` ("Next"), `docs/architecture.md`, `services/web/README.md` and
  `services/broadcast/README.md` still describe the overlay with ticket and stage, or no page at all. `CLAUDE.md`
  still describes the stream as agents working on tickets.
- The feedback from watching the page comes to the pm, who sorts it into AP-18 or a new ticket.

## Workflow observations

- `tools/board.py` has no command for `priority`, `blocked_by` or `title`; they were edited by hand.
