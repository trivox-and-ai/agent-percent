---
ticket: AP-21
stage: retro
role: supervisor
result: done
commit: 3c1fe519ebfc425423ba225f21eb42bfe0ba5dc6
model: opus
tokens_out: total 68169
started: 2026-12-17
ended: 2026-12-17
---

## Summary

A small page fix, built well and agreed in one round on `e212920`. It cost about 807000 tokens. The build took 162521
of them (20 %), the plan with its decision about 205000 (25 %), and three rounds of board checks for the pick and the
split about 250000 (31 %). The decider made the most useful change: it replaced claims in the proposed words that were
not true, measured "without scrolling" on a viewport, and moved the three items only a person can check to AP-50. That
move cost a second pm round and its checks (about 104000 tokens). The pm could have made it when it rewrote the
Definition of Done. The heavy-slot gap from AP-28 came back in a new form. The tester was told about the slot, but the
reviewer, which runs at the same time, was not, so both ran headless Chrome together. The coordinator reports the same
for AP-52's planner, which started a lab container while this build held the slot. A real defect found by the build
(AP-28's Lab list is 756 px wide in a 390 px window) has no ticket yet.

| Stage | Assessment |
|---|---|
| Product review (`01-pm.md`, 33151) and its checks (`02`, `03`, 51678) | Rewrote the Problem and the Definition of Done from the maintainer's notes and recorded the other reading (a landing screen). It kept three items that only a person can tick (a stranger's check, the maintainer's look, the two-minute watch) next to machine items, and `tools/board.py` cannot close a ticket while any item is unticked. Neither check noticed this. |
| Plan (`04`, 81062) | Clear and small. It said that three items need a person, but left them on the ticket. Its proposed words claimed "live" and "you are watching", which are not true at every moment. |
| Compliance at the plan (`05`, 24691) | `clear` with four conditions. It named the one real exposure (who watched) and set a rule for it (watchers by role or pseudonym), which AP-50 carries. Proportionate. |
| Plan decision (`06`, 98970) | Earned its cost. It gave twelve conditions: true words, viewport sizes (1440x780, 390x660), a broken version for "statement visible", the split to AP-50, and one place for the statement. Its two workflow observations are accurate. The first is proposal 4. |
| PM split and its checks (`07` to `09`, 104564) | Moved the items word for word and filed AP-50 and AP-51. Correct, but it is a round that product review could have saved. |
| Pick after AP-28 and its checks (`10` to `12`, 93736) | Sound. It named the heavy slot and the work beside it. Its note on `rank` friction is already a comment on AP-30. |
| Build (`13`, 162521) | Thorough. It made a byte-identical check of everything outside the header (condition 3) before and after, ran 16 static and 8 browser broken versions by committed scripts, probed boundary widths and moved the breakpoint when one of them failed, cleaned up by pid file and measured free resources before and after. It found the Lab list overflow and stated it as needing a ticket. Its observation (stale screenshots in a reused scratch folder) is proposal 5. |
| Compliance, review, test (`14` to `16`, 48015, 41334, 67632) | Agreed in one round, and every item was proven by runs the checkers repeated themselves. The tester covered widths from 320 to 2560 and found the Lab at 600 px 7.5 px off centre. The reviewer ran its own page server and headless Chrome (`15-review.md`, "What was done") at the same time as the tester, who held the slot (`16-test.md` Summary). The reviewer first got false "NOT CAUGHT" results because no page server was running. The tester's full `test_show.py` gave 14 errors while its second page server was running and passed 162 of 162 alone. The tester put this down to "port use" and "did not look further" (note 3). Nobody acted on the Lab overflow: the reviewer wrote that "none is visible in the diff". |

Recurring from earlier retros:
- **The heavy slot.** AP-28 retro proposal 1 added the slot rule to `tester.md` only. Here the reviewer ran a browser
  beside the tester, and a planner started a container beside a heavy build (coordinator's report; AP-52's records are
  not on `main` yet). The rule reaches only the one agent whose file carries it. Proposals 1 and 2.
- **Suites fail under load.** AP-28 case 28 failed while other suites ran. Here `test_show.py` gave 14 errors beside
  another server and passed alone. It was not investigated, so there is no proposal of its own. With the slot rule
  enforced, a repeat would be a real fault and not just load. `docs/decisions/2026-12-16-one-heavy-build-light-beside.md`
  names "a build or check fails because another ran beside it" as its revisit trigger. The maintainer may want to know
  that this may have happened.
- **The private list is still missing** (`02`, `08`, `11`, `14`, `16`). It has an open request, so there is no proposal.
- **Decider conditions for the tester** (AP-45 proposal 1) did not come back: `16-test.md` names conditions 3, 4, 5, 6, 9
  and 12.
- **Broken-version scripts** (AP-45 proposal 2) were followed: `seen_to_fail_page.py` and `seen_to_fail_browser.py` are
  committed.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/rules/RULES.md`, section 6, after the bullet "The speedrun inner loop is code. ...", add the bullet: "- One heavy job at a time (`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`): start a browser, a container or a show only when whoever started you said you hold the heavy slot. Whoever starts an agent says whether it does." | `15-review.md`: "with my own page server and headless Chrome on loopback ports". `16-test.md` Summary: "The heavy slot was free and given by the caller". `finish` step 2 starts both "at the same time, on the same commit". `reviewer.md` does not mention the slot. Coordinator's report: AP-52's planner started a throwaway lab container while AP-21's build held the slot. The planner has no agent file, so only an always-on rule reaches it. This is the third time (AP-28 retro proposal 1 covered only `tester.md`). | fix | applied on the process branch `agent/process-ap21-retro`, with its own compliance and review |
| 2 | `.claude/skills/finish/SKILL.md`, step 2: replace "Tell the tester whether the heavy slot is free (`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`)." with "Tell each of the three whether it holds the heavy slot (`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`). Give it to one at a time: the tester first. A reviewer that needs a heavy run gets the slot after the test record is in." | The same records as proposal 1. Step 2 already orders the tester first when its files go into `runs/<KEY>/` ("the tester runs alone first"), so this follows a pattern the skill already uses. The reviewer has to repeat heavy runs, because `reviewer.md` step 2 says "A run that only the builder made ... does not prove an item". So the review cannot simply skip them. It has to wait. | fix | applied on the process branch `agent/process-ap21-retro`, with its own compliance and review |
| 3 | `board/backlog/008-AP-31.md`, Definition of Done, add: "- [ ] The backlog list of AP-28 on the Agentic Lab fits a 390x660 window: the page does not scroll sideways at 390, 600 and 760 px, and the nav stays centred within 1 px on `/lab` at those widths; a check shows this and was seen to fail". Add a comment dated 2026-12-17 citing `runs/AP-21/13-build.md`. | `13-build.md`: "AP-28's Lab list makes the Lab screen 756 px wide in a 390 px window ... It needs a ticket of its own". `16-test.md` note 1: at 600 px "the nav is 7.5 px off the window's centre". `15-review.md`: "The builder asks the `pm` for a ticket; none is visible in the diff". `git grep 756 base -- board` finds nothing. AP-28 is done. AP-31 is the open ticket that reworks that list and already asks for phone readability. | ticket (AP-31) | added to AP-31 on the process branch `agent/process-ap21-retro`, with its own compliance and review |
| 4 | `.claude/agents/pm.md`, at the end of item 2 ("**rewrite** the problem or the Definition of Done ..."), add: "An item only a person can check (a stranger's test, the maintainer's look) goes into a ticket of its own, blocked on its request, when you write it: `tools/board.py` cannot close a ticket while an item is unticked." | `01-pm.md` wrote three such items into AP-21. `06-plan-decision.md` Summary: they "would hold the ticket open, because `tools/board.py` refuses to close a ticket with an unticked item", and condition 1 moved them. The move took `07-pm.md`, `08`, `09`: 104564 tokens. `06` Workflow observations proposes the same: "The `pm` could split such items at product review". | fix | applied on the process branch `agent/process-ap21-retro`, with its own compliance and review |
| 5 | `services/runner/page_layout_browser.mjs` and `services/runner/seen_to_fail_browser.py`: before the first case, exit 2 with "no page server on 127.0.0.1:<port>" when a GET of `/` on the given port does not answer 200. `page_layout_browser.mjs` also exits 2 when its screenshot folder is not empty. Add the server to the `Run:` line of both. | `15-review.md` Workflow observations: "I got false 'NOT CAUGHT' results until I started one". `13-build.md` Workflow observations: "copying `*.png` from it brought ten foreign files into `runs/AP-21/` for a moment". AP-33's page check (`board/backlog/005-AP-33.md` line 72, heavy, at laptop and phone width) is the next ticket likely to reuse these scripts. | fix | applied on the process branch `agent/process-ap21-retro`, with its own compliance and review |

## What was done

Read the ticket `board/in-review/001-AP-21.md`, the 16 records in `runs/AP-21/` (summaries first, then the Workflow
observations of each, and the build, review and test bodies), `git log base..HEAD`, `.claude/rules/RULES.md`,
`.claude/skills/finish/SKILL.md`, `.claude/agents/reviewer.md`, `tester.md`, `pm.md`,
`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`, the scripts `services/runner/seen_to_fail_browser.py` and
`page_layout_browser.mjs` (usage only), the Definitions of Done of AP-31 and AP-32, and the retros of AP-24, AP-28 and
AP-45, the last three closed tickets.

## Evidence

- Tokens per record (`grep tokens_out runs/AP-21/*.md`): 33151, 23641, 28037, 81062, 24691, 98970, 50212, 25087,
  29265, 44365, 22000, 27371, 162521, 48015, 41334, 67632; sum 807354.
- `git log --oneline base..HEAD`: `8168601` start of the build (heavy slot), `0e494fc` feat, `91d3c6a` build record,
  `2f1f2d1` merge of `main`, `e212920` in review, `ce4c093` checks, `3c1fe51` merge of `main`.
- `grep -rn -i heavy .claude/`: only `finish/SKILL.md` line 49 ("Tell the tester whether the heavy slot is free") and
  `agents/tester.md` lines 18 to 20. Neither `reviewer.md` nor `compliance.md` mentions it.
- `git grep -n -i "756\|390 px" base -- board STATUS.md`: only AP-21's own item and AP-33's line. No ticket for the Lab
  overflow.
- `seen_to_fail_browser.py` docstring: the servers are ones "that the caller started". The `Run:` line does not say so,
  and the script does not check for them.

## Decisions and open points

- The tester's 14 errors in `test_show.py` beside another server have no proposal of their own. Their cause was not
  found. `test_show.py` sets `AGENT_PERCENT_PORT` 8099 for its test show, but a fake page stands in for the server, so
  a port clash is not shown either. If it comes back once the slot is enforced, it is worth a bug.
- The decider's second observation ("without scrolling" needs a viewport) was settled inside this ticket and has not
  come back, so there is no proposal.

## Workflow observations

- AP-52's records are not on `main`, so the planner's container is the coordinator's report only, weighed as evidence
  together with the AP-21 records that show the same gap.
