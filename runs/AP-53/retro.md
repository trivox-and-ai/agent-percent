---
ticket: AP-53
stage: retro
role: supervisor
result: done
commit: 10d8ae44c25e0b0a5414c95ea9527d0cb21bf71b
model: opus
tokens_out: total 61027
started: 2026-12-17
ended: 2026-12-17
---

## Summary

A light P2 bug that ran cleanly and cheaply. It took about 439000 recorded tokens and about an hour from the plan
(13:07) to the checks (14:10). Compliance, review and test agreed in one round on `f44b413`. The decider did the most
useful work: it ran today's `snapshot()` on a scratch folder and found a fault that the plan had read the wrong way round (a large
unreadable file is hard-linked, not named), and its nine conditions all reached the build. The build met them with 17
broken versions, applied by the committed script. The weak spot is what happens after the ticket. The decider's three notes
"For the pm" have no home on the board, which is the same thing that happened to AP-21's Lab overflow.

| Stage | Assessment |
|---|---|
| Plan (`01`, 78276) | Good. It stated one rule ("accounts for every entry it meets"), found the `in` disagreement asked for by the last DoD item, and asked the decider three precise questions. It got row 2 (large unreadable file) wrong. It did not run today's code on a sample folder. |
| Compliance at the plan (`02`, 23992) | `clear`, with three notes (HTML-escape on the web, the absolute-path mutant, where names are logged). The build and the final compliance followed all three. Proportionate. |
| Plan decision (`03`, 95612) | Earned its cost. It ran today's code on five crafted entries and confirmed three of the plan's rows. It found the hard-link fault (condition 2), and it required the two skip rules to agree in behaviour, not only in their constants (condition 1). Mutation rows C and D catch exactly that disagreement. Two flaws. It ran `test_deploy.Records`+`TheDeploy`, saw 2 failures and 1 error, and "did not capture their names". It also left three findings under "For the pm" that no stage picks up (proposal 1). |
| Build (`04`, 127690) | Thorough. All nine conditions are met. It added 15 tests and 17 mutation rows through `seen_to_fail_deploy.py`, and it ran the rule-7 grep. Its record says `STATUS.md` was edited. The build commit `94bbbc1` did edit it, but the merge `0f91ea9` took `main`'s rewritten line, so the edit is gone from the diff. The reviewer read this as an inaccurate record. It is harmless, because `main`'s line names AP-53's build. |
| Test (`05`, 49083) | Pass, with 12 cases. It ran the branch tests against `main`'s `deploy` (12 errors, 3 failures) and ran the 17 rows by name. It compared `skipped()` against `results-check` on its own table. It names conditions 1, 2, 3 and 9 by number and covers 5 and 6 through its cases. It does not mention condition 4 (stubs count their firings). Mutation rows G and H cover it, but the record does not say so (proposal 3). Case 11 was spoiled by its own script, and it says so honestly. |
| Review (`06`, 35061) and compliance (`07`, 29162) | One round. Each reran the whole `test_deploy` (411 s) and the mutation rows itself, then wrote two notes. Compliance checked compliance note 1 by grep. Neither found anything the build should have caught. |

Recurring from earlier retros:
- **Findings left for the pm are lost.** AP-21's Lab overflow had no ticket until its retro (AP-21 retro proposal 3).
  Here `03-plan-decision.md` "For the pm" holds three findings: a flaky `test_deploy` under load, a large results
  file hard-linked so that an in-place change is invisible, and a stale `results/updating` marker. `git grep` for
  "inode", "hard link" and "updating" over `base:board` finds none of them filed. AP-45's note became AP-53 only because
  the pm happened to read it at a pick. `pm.md` does not ask for it. This is proposal 1.
- **Decider conditions for the tester** (AP-45 proposal 1, now `tester.md` step 1): mostly followed. One condition (4)
  goes unnamed (proposal 3).
- **Suites fail under load.** This happened in AP-28 (case 28), AP-21 (`test_show.py`, 14 errors) and now AP-53 (the
  decider's unnamed 2F/1E). The build, tester and reviewer saw no repeat. The names were not captured, so there is
  nothing to ticket yet. Proposal 1's wording covers the decider's request that such a failure become a ticket.
- **The private list is missing** (`06`, `07`). It has an open request, so there is no proposal.
- **The heavy slot** (AP-21 proposals 1 and 2): kept. The tester says it held the slot and used none of it.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/agents/pm.md`, first paragraph after "**The product** ...": replace "Read the feedback you were given, `docs/decisions/` files that concern it, `STATUS.md` and every open ticket in `board/`." with "Read the feedback you were given, `docs/decisions/` files that concern it, `STATUS.md`, every open ticket in `board/`, and the `For the pm` sections and needs-a-ticket notes in `runs/` of every ticket merged since your last record. Each such note gets a ticket, a comment on an open ticket, or one line in your record saying why not." | `runs/AP-53/03-plan-decision.md` "For the pm": three findings. `git grep -n -i "inode\|hard link\|updating"` over `base:board` finds none filed. AP-21 retro: the build's Lab overflow note "Nobody acted on". AP-45's note reached the board only through a pick (`board/in-review/001-AP-53.md` comment 1). `pm.md` lists no such input. | fix | applied on the process branch `agent/process-ap53-retro`, with its own compliance and review |
| 2 | `board/backlog/005-AP-56.md`, `## Comments`: add "- 2026-12-17, supervisor (AP-53 retro): when the F6 rows are read, note each live record's `checks.results_check` and `checks.not_copied`. A `changed: updating` (a `results/updating` marker left by a failed deploy, `runs/AP-53/03-plan-decision.md` 'For the pm') or a `not-run` with names gets a Bug ticket. The first record that carries `not_copied` is AP-53's live evidence (condition 8)." | `03-plan-decision.md`: the marker "is not on the skip list. Worth a look when AP-46 shows the first live records". Condition 8: "The close stage points to the first public record that carries `not_copied`". `04-build.md` "Open for the close stage": "None exists yet". AP-56 is the open ticket that reads the first live deploy records. | ticket (AP-56) | added to AP-56 on the process branch `agent/process-ap53-retro`, with its own compliance and review |
| 3 | `.claude/agents/tester.md`, step 1: replace "and run each one or say in the record why not." with "and run each one or say in the record why not; the record names every such condition by its number, with the case that covers it." | `03-plan-decision.md` marks conditions 1 to 6 and 9 "(tester)". `05-test.md` names 1, 2, 3 and 9, and covers 5 and 6 by case without naming them. Condition 4 ("Every stub counts its firings") does not appear. In AP-45, condition 10 went entirely unmentioned (AP-45 retro proposal 1). | fix | applied on the process branch `agent/process-ap53-retro`, with its own compliance and review |

## What was done

Read the ticket, the records `01` to `07` of `runs/AP-53/` (summaries first, then the decider, build, test and review
bodies), `git log base..HEAD` and the stat of `git diff base...HEAD`, `RULES.md`, `.claude/agents/pm.md` and
`.claude/agents/tester.md`, AP-56 on `base`, and the retros of AP-21, AP-45 and AP-28.

## Evidence

- Tokens: `01` 78276, `02` 23992, `03` 95612, `04` 127690, `05` 49083, `06` 35061, `07` 29162; total 438876. The build
  is 29 % of it, and the plan with its decision is 41 %.
- `git show 94bbbc1 -- STATUS.md`: the build changed the AP-53 sentence. `git diff 0f91ea9^1 0f91ea9 -- STATUS.md`:
  the merge replaced it with `main`'s rewritten line. `git diff base...HEAD -- STATUS.md` is empty.
- None of the merges `b0fb706`, `bacfc74` or `0f91ea9` changes `infra/`, so condition 8's rerun was not needed. `04-build.md` says so.
- `git grep -n -i "inode\|updating\b\|timing\|under load" base -- board`: no ticket for the decider's three notes.
- `grep -n "condition 4\|cond\. 4\|firings" runs/AP-53/05-test.md`: no match.

## Decisions and open points

- No proposal for the timing-dependent suites. The failure was not named, and the three later full runs passed.
  Proposal 1 carries the decider's request to the pm.
- No proposal for the reviewer and tester both running the whole `test_deploy` (about 7 minutes each) and the mutation
  rows. `reviewer.md` requires its own runs, and changing that would loosen a gate.

## Workflow observations

None beyond the above.
