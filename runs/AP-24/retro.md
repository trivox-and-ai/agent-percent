---
ticket: AP-24
stage: retro
role: supervisor
result: done
commit:
model: claude-opus-5-5
tokens_out: total 73719
started: 2026-12-17
ended: 2026-12-17
---

## Summary

A large ticket built well. The real-manager runs found three faults that stubs could not show, and the testers found
two members of one kind of fault (damaged state files). AP-24 is now the most expensive ticket so far, with about
1667000 tokens recorded (AP-40 had about 1270000). About 293000 of them (18 %) went to one item whose proof only the
builder could make here. That cost came from a gap in two places. The plan and its decision approved a Definition-of-Done
item that no checker was allowed to run. Then, after round 1, the line ran two more rounds on that item before a decider
was asked. The damaged-input kind of fault from AP-40 came back here, because the rule written after AP-40 covers only
limits.

| Stage | Assessment |
|---|---|
| Product review (`01-pm.md`, 58263) | Defined a flow that had never been written down, and split the urgent part off into AP-41. Its observation, that a stage row with no ticket behind it reads as defined, was accurate. |
| Plan 02, compliance, decision (`02` to `04`, 192943) | A sound design. `04` found the real gap: the plan's systemd stubs hid how cgroups kill the stand-in, and it asked for checks on the real service manager. |
| Plan 05, compliance, decision (`05` to `07`, 268531) | Took in moved items and listed what feeds each limit. `07` found five gaps by reading the code. Condition 1 wrote the item "proven with test names on the real user manager". The plan's live suite was the builder's alone: "the live one is skipped there and its output is written into the build record" (`05-plan.md` lines 141 to 143). No one asked whether a tester could run it. |
| PM and board checks (`08` to `10`, 108326) | Filed AP-46 to AP-48 word for word. The review could not see the decision files in its clone and said so. `--rank` friction is already a comment on AP-30. |
| Build (`11-build.md`, 304366 over four rounds) | Thorough. Six live runs on the real manager. 129 mutations, all caught. Each round's record names the kind of fault, why it was possible and its other members, as the `finish` skill asks. Its own note: "AP-40's round 2 fixed the same kind in the monitor's own files. The lesson stayed in that program." |
| Round 1 (`12` to `14`, 189548) | Compliance `clear`. The review said `merge` on the builder's live run ("not repeated by me"). The test said `fail`: it found non-UTF-8 bytes in a state list, and it declined to count a run it could not repeat. |
| Round 2 (`15` to `17`, 132466) | The review now said `change` on the same install item, for a weaker reason (the code had changed since that run). The test found that a state file which is a folder stopped every deploy. The coordinator moved an "independent re-run" to AP-49 (`0b39ff3`), but AP-24 kept the item, so round 3 had to fail on it again. |
| Round 3 (`18` to `20`, 120089) | The test failed only on the install item. It wrote: "It needs a decision, not another test round." The review said `merge`, again on the builder's run alone. |
| Decision and move (`21`, `22`, 142693) | `21` was correct and well argued. It refused to tick the item on the builder's run, because that would be self-approval, and moved the clause word for word to AP-49. This should have happened after round 1. |
| Round 4 (`23` to `25`, 149891) | Agreed. The tester's own cases and four mutations held. |

Recurring from earlier retros:
- The damaged-input kind came back from AP-40 (proposal 3).
- The private-data hook again blocked commands that name the settings files or the home variable (`14-test.md`, `17-test.md`). Earlier retros left this alone because changing it would loosen a guard, so there is no proposal.
- The heavy/light rule and `--rank` already have a request and an AP-30 comment.
- Empty `model:` fields did not come back.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, first paragraph: replace "The plan names, for each Definition-of-Done item, the check that proves it before the merge." with "The plan names, for each Definition-of-Done item, the check that proves it before the merge, and the check is one the tester can run in its own clone with its own permissions. A proof that only the builder can make (a resource the checkers may not touch, such as the live user manager) counts as one that cannot be made here." | `05-plan.md` lines 141 to 143: the live suite "is skipped there and its output is written into the build record". `07-plan-decision.md` line 177 wrote the item "proven with test names on the real user manager". `14-test.md`, `17-test.md` and `20-test.md` all failed on it: "the only user manager here is the live one". `21-decision.md`: "by design only the builder can produce that proof, and no number of rounds can change it". The cost of the move was round 4 plus `21` and `22`, 292584 tokens. | fix || applied (process pull request #33, with its own compliance and review) |
| 2 | `.claude/skills/finish/SKILL.md`, step 2, after "A second failure of the same kind means the design is wrong: change the design, do not add another case.", add: "A check that the tester reports it may not run is not a fault in the code. Bring it to the decider before the next round, which moves what cannot be proven here as the plan paragraph says." | Round 1 (`14-test.md`) already said the install "would write test-named units into the live user's unit folder ... a tester may not do that". Round 2 (`17-test.md`) failed for the same reason. After round 2 the coordinator filed the re-run on AP-49 (`0b39ff3`, 2026-12-16 16:00) but kept the item in AP-24. Round 3 (`20-test.md`) failed on that item alone and asked for "a decision, not another test round". The decider was asked only after the third round, as step 2 now allows. | fix || not applied: compliance found at its first look (7ec16bf; record lost before copying) that it loosens a gate; filed as `admin/requests/2026-12-17-unrunnable-check-to-the-decider.md` |
| 3 | `.claude/skills/finish/SKILL.md`, first paragraph, after the sentence on limits ending "and its check feeds each one.", add: "The plan lists every file the code reads, including those it wrote itself, and its tests feed each one bytes that do not decode, content of another shape, and a path that is a folder, a pipe or a link to nowhere. A file that cannot be read counts as missing, never as a crash or a wait." | AP-40 retro proposal 1 covered only "each limit the ticket promises". Plan 05 was written after that rule (`2d5ca14`, 08:54, after `7122271`, 08:36) and followed it, but a state file is not a limit. `14-test.md`: non-UTF-8 bytes in `good` made "every later deploy fail, with no alarm". `17-test.md`: a folder in its place stopped every deploy. `11-build.md`, round 2: "AP-40's round 2 fixed the same kind in the monitor's own files. The lesson stayed in that program." `23-compliance.md`: "rounds 1 to 3 each found one more input shape". | fix || applied (process pull request #33, with its own compliance and review) |
| 4 | `.claude/agents/reviewer.md`, step 2, after "name the run it needs.", add: "A run that only the builder made, and that you could not repeat, does not prove an item: the item is unproven and the finding is blocking. Name what would let a checker run it." | `13-review.md` line 35 and `19-review.md` line 36 both said `merge` on "builder's live run ... Not run by me: the only manager holds the live show". The testers of the same rounds (`14`, `20`) failed the same item for that reason. `21-decision.md` ruled that counting the builder's run "turns one item's proof from 'review and test both show it' into 'the builder shows it'", which `RULES.md` §3 forbids. Under step 2 of the `finish` skill, the two checks disagreed on what counts as proof. | fix || applied (process pull request #33, with its own compliance and review) |

## What was done

Read the ticket (`board/in-review/001-AP-24.md`), the summaries and Workflow observations of all 25 records in
`runs/AP-24/`, rounds 2 to 4 of `11-build.md`, sections of `05-plan.md`, `07-plan-decision.md` and `21-decision.md`,
`git log base..HEAD` (40 commits), `.claude/skills/finish/SKILL.md`, `.claude/agents/reviewer.md`, and the retros of
AP-48, AP-43 and AP-40, the last three tickets closed.

## Evidence

- Token sum: `grep -h '^tokens_out' runs/AP-24/*.md | awk '{s+=$3} END{print s}'` gives 1667116.
- Rounds and verdicts: `14-test.md`, `17-test.md` and `20-test.md` are `fail`; `25-test.md` is `pass`. Reviews: `13`
  merge, `16` change, `19` merge, `24` merge.
- When the rules came in: `git log -S"a file of the wrong" -- .claude/skills/finish/SKILL.md` gives `7122271`
  (2026-12-16 08:36). Plan 05 is `2d5ca14` (2026-12-16 08:54).
- `0b39ff3` (2026-12-16 16:00) put AP-24's independent re-run into AP-49 between rounds 2 and 3.

## Decisions and open points

- No proposal on the private-data hook: changing it would loosen a guard, and earlier retros declined for that reason.
- No deletion proposed. No rule this ticket touched turned out to be not worth its tokens: the "third round" clause of
  step 2 is what finally brought the move.
- Proposals 1 and 2 fit together. Proposal 1 stops such an item at the plan. Proposal 2 catches one that gets through,
  after one round.

## Workflow observations

- Most of what costs tokens in this ticket is reading the long build record (over 900 lines over four rounds). A record
  that grows a new section each round could link the earlier ones instead of being read whole by every checker. There is
  no measured evidence of waste yet, so there is no proposal.
