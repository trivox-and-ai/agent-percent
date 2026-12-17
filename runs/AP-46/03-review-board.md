---
ticket: AP-46
stage: review
role: reviewer
result: change
commit: f712902d08b3a237a1fed3638a58855b0248399d
model: sonnet
tokens_in:
tokens_out: total 42905
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Review of the pm's re-ranking after the maintainer's feedback (`runs/AP-46/01-pm.md`) and of the earlier pick after
AP-28 (`runs/AP-21/10-pm.md`, records 11 and 12). Text only, no code. The comments, priorities and STATUS.md answer the
feedback and agree with each other, and the board validates. But the order exists only in comments: no ticket was
re-ranked, and `docs/workflow.md` and STATUS.md say the order is the rank. Verdict: change, one blocking finding.

## Definition-of-Done items

| Item | Proof |
|---|---|
| Re-ranking answers the feedback | CV (AP-33) P3 to P1, Lab tickets AP-19, AP-30, AP-31 P2 to P1, AP-32 and AP-25 ordered, AP-52 after them, AP-38 kept P2 with reasons. Read in the diff, matches the pm's table. Two other readings are named and rejected. |
| Follows "Choosing the next ticket" | Partly. Obvious bug (AP-53) handled. In-progress before backlog: AP-21 continues. But the rule "the foreman takes the top-ranked unblocked ticket" is not met: see finding 1. |
| Heavy/light decision | One heavy slot (AP-21, then AP-46, AP-25, AP-33, AP-32, AP-19, AP-52, AP-31); AP-53 build, plan stages, decider and AP-29/AP-30 are light. Matches `docs/decisions/2026-12-16-one-heavy-build-light-beside.md`. AP-46 is a deploy and therefore heavy, so it is rightly in the slot. |
| Board validates | I ran `python3 tools/board.py validate` in the clone: "board is valid: 53 tickets". Next free key AP-54 agrees with AP-53. |
| STATUS.md agrees with board and comments | The "Next" paragraph matches the order in the comments and `01-pm.md`. It also says "The order is the rank of the tickets in `board/backlog/`", which the board does not show (finding 1). |

## Evidence

- Listed `board/backlog/` ranks: AP-21 003, AP-25 004, AP-46 007, AP-23 008, AP-4 009, AP-32 010, AP-29 011, AP-5 012,
  AP-30 013, AP-31 014, AP-26 015, AP-19 016 ... AP-33 030, AP-47 032, AP-52 036. The claimed order AP-46, AP-25, AP-33
  does not match: AP-25 (004) is above AP-46 (007), and AP-33 (030) is behind about 20 tickets, among them AP-23, AP-4,
  AP-5, AP-26, AP-16, AP-20, AP-3, AP-6 (P1 or not, all above it by rank). Checked with `ls` and `board.py --help`
  (`rank` exists).
- Read the full diff of the 14 non-run files; every changed file serves the feedback or the AP-28 pick (AP-53, AP-46 F9,
  board/README.md key counter). Nothing private found: no phone, no address, no home path.
- Compared product/support rule (`docs/decisions/2026-12-14-half-product-half-support.md`) with the pick: AP-46 is
  support and goes ahead of three product builds.
- Checked AP-46's frontmatter: `blocked_by: AP-24` is still there though AP-24 is done (validate does not mind).

## Findings

1. **Blocking.** `board/backlog/030-AP-33.md`, `010-AP-32.md`, `016-AP-19.md`, `014-AP-31.md`, `036-AP-52.md`,
   `007-AP-46.md`, `004-AP-25.md`, `STATUS.md` line 16-20: the re-ranking is written only in comments and STATUS; the
   files keep their old ranks (`01-pm.md`: "No ticket was moved, renamed, ranked"). `docs/workflow.md` "Choosing the
   next ticket" has the foreman take "the top-ranked unblocked ticket", and STATUS.md says "The order is the rank of
   the tickets in `board/backlog/`". Following the rank, the foreman takes AP-25 before AP-46 and many support or
   unrelated tickets before the CV (AP-33 at 030), so the maintainer's showstopper is not scheduled by the mechanism that
   schedules work, and STATUS.md states something the board contradicts. Fix: rank the tickets with `board.py rank`
   (AP-46, AP-25, AP-33, AP-32, AP-19, AP-52, AP-31 near the top) or state in the workflow how comments override rank, and
   correct the STATUS sentence. The earlier pick (`runs/AP-21/10-pm.md`) used the same method, but it only had to name
   the next ticket.
2. **Note.** `board/backlog/007-AP-46.md`: a support Task goes ahead of AP-25, AP-33 and AP-32 although product is far
   behind under the 50:50 decision. The pm gives the reason (nothing merged since 12aa399 is live) and the maintainer's
   feedback is about what is visible, so this is defensible; the pick record names it. Not blocking.
3. **Note.** `board/backlog/007-AP-46.md` frontmatter: `blocked_by: AP-24` is stale (AP-24 done).
4. **Note.** Comments on AP-25 and AP-52 from the earlier pick (AP-52 before AP-25) are contradicted by the later ones;
   comments are append-only and the later one says it replaces, so it is acceptable.
