---
ticket: AP-46
stage: review
role: reviewer
result: merge
commit: e59b8a098452e4513372cee716d771cd21d39533
model: sonnet
tokens_in:
tokens_out: total 45642
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Second review of the pm's re-ranking and the rolling-release rewrite. Text only, no code. The finding of
`03-review-board.md` is fixed: the ranks now follow the order. The rewrite follows the maintainer's decision, nothing
loosens a gate, the board validates and STATUS.md agrees with the board. No blocking finding; three notes.

## Definition-of-Done items

| Item | Proof |
|---|---|
| Ranks match the order | `ls board/backlog`: AP-21 001, AP-53 002, AP-46 003, AP-25 004, AP-33 005, AP-32 006, AP-19 007, AP-31 008, AP-52 009, then AP-23, AP-4, AP-29. STATUS.md "Next, in order" names the same sequence (AP-33 before AP-25 only if its plan is approved first, as AP-33's comment says). AP-33, AP-19 are P1 as in `01-pm.md`. |
| Rewrite follows the decision | AP-35, AP-37, AP-38 drop release candidates, release grouping and release gating, as the decision says ("no release candidates and no release trains"). AP-35 keeps the full regression, the P1 regression Bug and the maintainer's acceptance. AP-36, AP-8, AP-12 and AP-16 get dated comments; workflow.md line and EPIC-06 text match the decision. |
| Propagation (RULES.md §7) | Grepped `release candidate\|release train\|every release\|each release` across board, STATUS, docs. Remaining hits are either the decision itself, AP-35's own text, or have a dated pm comment explaining them. The test-levels decision of 2026-12-14 is not rewritten (rightly, decisions are superseded); its deferral to AP-35 is recorded in STATUS.md open items, with AP-12 and AP-16. |
| No gate loosened without the maintainer | The maintainer's own words and decision file are the authority for dropping candidates. AP-35 still requires the decider and the maintainer's acceptance before the full regression's place changes. No rule, hook or guard file is changed. |
| Board validates, STATUS agrees | `python3 tools/board.py validate`: "board is valid: 53 tickets". Next free key AP-54 matches. AP-46 `blocked_by` is now cleared. |

## Evidence

- Ran `board.py validate` in the clone: valid. Listed backlog ranks and compared them with `01-pm.md`, the STATUS paragraph
  and the ticket comments: they agree.
- Read the diff of AP-35, AP-37, AP-38 old against new: nothing in the old Definition of Done that the maintainer's
  decision does not drop is lost; the regression-P1 rule and the surfaces list are kept.
- Ran `board.py --self-test`: 8 errors in `test_ready_*`. The same 8 errors occur on `base`; no code changed in this
  diff, and they come from the clone having no checked `main` (environment), so they are not caused by this change.
- Looked for private data in the diff (phone, address, home paths): none.
- Files with no DoD use: none; every changed file is a ranked ticket, a surface named by the decision, or a run record.

## Findings

1. **Note.** `board/backlog/022-AP-36.md` lines 18 and 29: the Problem and a Definition-of-Done item still say "A release
   candidate must pass" and "which a release candidate can point to". The dated comment of 2026-12-17 corrects it, but the
   body reads wrongly to a stranger; reword when AP-36 is planned.
2. **Note.** `board/backlog/027-AP-8.md` line 44 and `021-AP-12.md` line 31 keep "release candidate" and "before every
   release" in old text; each carries a later comment saying it no longer holds, and STATUS.md records the deferral to
   AP-35. Acceptable.
3. **Note.** `docs/workflow.md` stays `status: draft`; unchanged by this ticket.
