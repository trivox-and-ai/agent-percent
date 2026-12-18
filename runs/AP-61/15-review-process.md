---
title: Review of the process branch for the retros of AP-61 and AP-62
stage: review
role: reviewer
result: merge
commit: 591999319f4ff8195e1859b428eb88ad06145b5b
tokens_in:
tokens_out: total 37926
---

## Summary

Merge. Each of the four changes does what its proposal asks, nothing in the diff loosens a rule, guard or gate, and
proposal 5 is only a request. Two notes, neither blocking.

Scope: `git diff base...HEAD -- . ':!runs'` is three files: `.claude/agents/tester.md`, `docs/workflow.md`,
`admin/requests/2026-12-18-reviewer-reruns-only-changed-tests.md`. The branch carries no `runs/` changes.
Where the proposals were read: `runs/AP-62/retro.md` is in the clone. `runs/AP-61/retro.md` is not on `main` (and not
in the clone); I read it as commit be34a1f on branch `agent/AP-61-board-status` in the main checkout. The prompt says
both are on main. For AP-61 that is not so yet, and the numbering of its proposals matches what the diff applies.

## Definition-of-Done items (the proposals)

| Proposal | Wanted | Found | Proven by |
|---|---|---|---|
| AP-61 #2 | `workflow.md` stage 6 exit criterion: "plan approved by the decider; the plan and the decision each name `finish` SKILL.md as read and check the plan against its first paragraph" | Line 21 reads "plan approved by the decider; the plan and the decision name `.claude/skills/finish/SKILL.md` as read and check the plan against its first paragraph". "each" dropped; same meaning. Only that cell changed. Adds a duty to the plan stage, so it tightens. `last_updated` is already 2026-12-18. | diff; the skill's plan rules do sit in its first paragraph (read) |
| AP-61 #4 | `tester.md` Result: behaviour a `finish` rule forbids (a file that cannot be read causing a crash or a wait) is a `fail`, whoever could write the input | Placed inside the `fail` definition: "else, and so is behaviour a rule of the `finish` skill forbids (such as a file that cannot be read causing a crash or a wait), whoever could write that input". The skill line 26 does say "never as a crash or a wait". Placement differs from the proposal's literal "after Do not soften..." and the retro's record says why. Tightening. | diff; `finish` SKILL.md line 26 |
| AP-61 #5 | Only a request to the maintainer; `reviewer.md` not changed | `.claude/agents/reviewer.md` is untouched. The request is `status: open`, and says reviewers keep re-running whole suites until it is answered. | `git diff --stat`; the request text |
| AP-62 #1 | `tester.md` step 3: add the sentence on a tool whose state folder lies outside the clone | The sentence is word for word the retro's text, in the place it names. | diff against `runs/AP-62/retro.md` line 48 |

Consistency with the rest: the new `tester.md` Result wording sits beside the existing guard-limit clause. See note 1.
The workflow table row keeps its shape (seven cells, `todo` last). `python3 tools/board.py validate` on the clone:
"board is valid: 64 tickets".

CI: run 50317571974 on this commit, success (named in my prompt; not re-fetched by me).

## Evidence of what I tried

- Read the diff in full and compared each hunk with the proposal text in the retros. Confirmed no other file changed.
- Looked for loosening: nothing removed from `tester.md` or `workflow.md` except the word-level edit on the `fail`
  sentence, which widens what is a `fail`. No guard file, hook or CI file touched.
- Checked that the request's claim "since AP-62, CI must run every committed test file or list it with a reason" holds:
  `.github/workflows/ci.yml` line 41 has that step and `.github/ci-not-run.txt` is named.
- Grepped `docs/` and `.claude/agents/` for other copies of the stage-6 criterion or the tester's Result wording:
  none, so nothing else needs the same edit.
- Not run: the full test suite; no code changed, only text. The request was not run against anything.

## Findings

1. Note, `.claude/agents/tester.md`, Result paragraph. The sentence now reads "...whoever could write that input, and so
   is a way around a guard, unless the guard's own file names that limit." The trailing "unless" can be read to cover the
   new clause too. The intent is that it covers only the guard clause, and it does as written in the retro, but a
   comma-separated chain of three "so is" parts is easy to misread. A later wording pass could split it. Does not hold
   the ticket.
2. Note, `admin/requests/2026-12-18-reviewer-reruns-only-changed-tests.md`. It does not follow
   `docs/templates/human-request.md`: `kind` is free text where the template lists `rule-loosening`; the sections are
   "Why it is asked", "Why it waits...", "Cost, risk and the alternative" in place of "Why", "Cost", "Cheapest
   alternative", "Answer"; `blocks` says "nothing" where the template wants ticket keys. The content is complete and the
   request is clear. It also cites `runs/AP-61/retro.md`, which reaches `main` only with the AP-61 branch, so the link
   is dead until then. Does not hold the ticket.
