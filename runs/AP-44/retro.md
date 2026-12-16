---
ticket: AP-44
stage: retro
role: supervisor
result: done
commit:
model: claude-opus-5-5
tokens_out: total 48391
started: 2026-12-16
ended: 2026-12-16
---

## Summary

A clean ticket. It took one plan, one decision and one build, and the finish checks agreed in their first round. About
329000 tokens are recorded, under half of AP-22's and AP-41's. The decider did the most useful work. It removed a
fallback to a local `main` that would have trusted unchecked commits, and it replaced content hashing, which misses
mode, symlink and index changes. It also showed that the plan's single broken version could not make two of its
refusal tests fail. The build then found a third test of that kind in its own fixture, (d). The only friction that
came back is the length of the test suite.

| Stage | Assessment |
|---|---|
| Plan (`01-plan.md`, 58194) | Clear scope, close to the maintainer's decision. It was weak where a gate's plan matters most: it claimed that one stub (`main_commit` returns HEAD) makes subtests (a) to (d) fail without trying it. For (c) and (d) that is wrong. It also trusted a local `main` and compared file content with `hash-object`. |
| Compliance at the plan (22239) | `clear`, proportionate. It saw that the loosening is the maintainer's recorded decision. |
| Plan decision (`03-plan-decision.md`, 67196) | The best record of the ticket. Its five conditions can all be checked, each has a reason, and each was met. Condition 4 (one broken version per refusal) is what found the bad (d) fixture later. |
| Build (`04-build.md`, 88748) | Thorough. It gives a table of eight broken versions, each seen to fail, plus three for the no-`main` cases. It is honest that four of eight refusal subtests were green on the old code. One false line: "`STATUS.md` `last_updated` bumped", although `STATUS.md` is not in the diff. The review caught this. |
| Compliance (22048) | `clear`. It notes again that the private list is missing. The open request `admin/requests/2026-12-14-private-list.md` covers that, so nothing new is proposed. |
| Review (30148) | `merge`. It reran the key red test against the base code and quoted the documents as condition 5 asked. It also found the `update-ref` residual. It did not rerun the broken versions and said so. |
| Test (40909) | `pass` with 24 cases of its own. Independently of the build, they cover mode, symlink, index, rename, odd names and a 1500-file merge. It reported two real limits as notes: a deletion merged from `main` still costs a round (case 23), and `skip-worktree` hides an edit (case 22). |

Recurring from earlier retros: there is again no `test-intent` record. The request from AP-22's proposal 5
(`admin/requests/2026-12-16-test-intent-stage.md`) is still open, so nothing new is proposed. The private-list warning
is covered by its open request. The AP-41 problem of unrelated work on the branch did not come back: the admin
session's decision and the ticket travel in a commit of their own (`632d8b4`).

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, first paragraph, after "a list of what is bad is never complete and needs a reason.", add: "For each case it must stop, the plan names the broken version that lets exactly that case through. A refusal check that passes on today's code shows nothing until that version makes it fail." | `01-plan.md`, Tests, item 2: one HEAD stub claimed to fail (a) to (d). `03-plan-decision.md`: "The plan says (a) to (d) all fail under the stub, which is wrong for (c) and (d)". The decider also proposed this for the plan paragraph (Workflow observations). `04-build.md`: four of eight refusal subtests were green on the old code. The first fixture for (d) was the same case as (c), and "the broken version for (d) passed"; this was found only by the per-case versions and fixed in `d7c5ba5`. The same kind of fault appeared in AP-18: a usage-limit test passed with the guard removed. | fix | applied on branch `agent/process-ap42-retro` (91cdced), merged through its own pull request |
| 2 | `tools/README.md`, line 14, after "Tests are in `tests/`.", add: "`python3 -m unittest discover -s tools/tests` takes about 130 to 260 s on the shared server, longer than a tool call's 120 s foreground limit: run it in the background." | `04-build.md`, Workflow observations: "A full `unittest discover` takes 146 s and exceeds the tool's 120 s foreground limit". `06-review.md`: "about 130 s for this class". `07-test.md`: "about 260 s under nice". All three stages that ran the suite noted the time. | fix | applied on branch `agent/process-ap42-retro` (91cdced), merged through its own pull request |

## What was done

I read the ticket, all seven records under `runs/AP-44/` (summaries first, then the bodies), and `git log base..HEAD`
(12 commits) with the diff stat. I also read `.claude/rules/RULES.md`, the `finish` skill, `tools/README.md`, AP-36 (to
check whether it holds the suite-time point; it does not), and the retros of AP-22, AP-41 and AP-18.

## Evidence

- Tokens by record, total 329482: plan 58194, compliance-plan 22239, plan decision 67196, build 88748, compliance 22048,
  review 30148, test 40909.
- `git diff --stat base...HEAD`: 15 files, and `STATUS.md` is not among them. `04-build.md` says "`STATUS.md`
  `last_updated` bumped". `06-review.md` notes the mismatch. The date already read 2026-12-16, so nothing is lost.
- `04-build.md`, Evidence: "Subtests (a), (c), (f), (g), the no-main test and the uncommitted test pass on today's
  code". The table that follows lists one broken version per subtest.
- `07-test.md` cases 22 and 23 are notes, not failures. Both lie outside the Definition of Done. The review has judged
  the product, so they are left to the session.

## Decisions and open points

- No proposal on case 23 (a deletion merged from `main` still refuses). It is a product limit in the safe direction,
  not a fault of the process.
- No proposal on the false `STATUS.md` line in the build record. It happened once, and the review caught it.

## Workflow observations

None beyond the proposals.
