---
ticket: AP-45
stage: review
role: reviewer
result: merge
commit: 8a1c8eb3ef81ee2b0bb1c994d7fb3713f52b622f
model: sonnet
tokens_out: total 30050
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Review of the pm's pick (AP-45 next) and the swap of AP-28 and AP-46, judged against "Choosing the next ticket" in
`docs/workflow.md` and `.claude/agents/pm.md`. The pick and the order follow the rules. No blocking finding; two notes.

## Items

| Question | Proof |
|---|---|
| Pick follows the rules | AP-45 is the only open Bug with version, steps, expected and actual, so the obvious-bug rule puts it first; it already sits at 002. AP-24 is in build (on its branch), so one ticket in build holds and AP-45 is planned now, built after. AP-21 (product) is passed over because it has no notes, as before. AP-25 (product, plan approved) stays next. |
| New order follows the 50:50 rule | Product 3 finished against 14 support; AP-28 (product, `blocked_by: AP-27`, which is done) moves ahead of AP-46 (support, `blocked_by: AP-24`). The reason for the old order (a second heavy slot) is removed by "one ticket in build at a time" in workflow.md; the pm took the stricter reading and did not loosen the limit before the maintainer answers. Order on `main`: 002 AP-45, 003 AP-21, 004 AP-25, 005 AP-24, 006 AP-28, 007 AP-46. |
| Rename instead of `board.py rank` | `board/README.md` line 3 only says `NNN` is the rank and the key never changes; the README does not forbid a hand rename (the pm's record quotes "not renumbered by hand", which I did not find in README line 3 or in the rank row). The tool's checks (`tools/board.py` lines 92, 336-360) are: file name matches `NNN-AP-n.md`, keys unique, `(column, rank)` unique, column equals `status:`. A swap of two numbers keeps all of them. The keys and file contents did not change except comments. `validate` passes. Acceptable. |
| STATUS.md agrees with the rank | Mostly: AP-45, AP-21, AP-25, AP-28, AP-46 match 002-007 (AP-24 named separately as in build). One difference, see note 1. `last_updated` is 2026-12-16 already on `base`, so no bump was needed. |
| `board.py validate` | Ran in the clone: "board is valid: 48 tickets". `export` also runs (48 tickets, 7 epics). |

## Evidence

- Listed `board/backlog`: ranks 002 to 032 are unique, no collision after the swap.
- `git diff base...HEAD --stat` outside `runs/`: STATUS.md and four tickets (AP-45, AP-28, AP-46, AP-47), comments only plus the two renames. No changed file lacks a reason in `01-pm.md`.
- Checked `blocked_by` of AP-28 and AP-46 to confirm the pm's claim that both are takeable in the order given.
- Checked that no secrets, private paths or personal data were added: the diff holds only ticket comments and STATUS text.
- Tried to find a breakage from the rename: grep of `tools/board.py` shows the rank is read only from the file name; no other file refers to `006-AP-46` or `007-AP-28`.
- Not run: AP-24's branch merge with these renames. The renamed files are 006 and 007 in the backlog; AP-24's branch moves only `005-AP-24.md`, so no conflict is expected.

## Findings

1. Note, `STATUS.md` line 20 ("then AP-47 and the server set up by script (AP-23)") says "The backlog in rank", but AP-47 is rank 032 on the board, after AP-23 (008). The pm's own record and the AP-47 comment say the rank is wrong and is set at the next pick after AP-24 merges. The statement is the intended order, not the file order; wording would be truer as "AP-47 is to follow".
2. Note, `STATUS.md` says AP-24 "is in build" while on `main` it is still `backlog/005-AP-24.md`; it is true only on its branch. It is fine once the PR merges.
