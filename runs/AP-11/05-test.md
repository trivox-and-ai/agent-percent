---
ticket: AP-11
stage: test
role: tester
result: done
commit: 144aab69630cee797660b0c39ee32453ef8b74cf
model:
tokens_in:
tokens_out: total 69030
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Result: pass. 43 cases run, 0 failed. Three odd behaviours of the close gate are noted below; none breaks a
Definition-of-Done item.

## What was done

Cases were written from the ticket and the diff before any ran. Gate cases ran the real `tools/board.py move`
against throwaway boards in temporary directories (the builder's test file was not reused). The real records of
AP-11 were also run against a copy of the repository at the tested commit. Nothing was pushed and no real board
was changed.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | Run the builder's suite (`board.py --self-test`) | passes | 18 tests OK |
| 2 | `board.py validate` on the real board | valid | 11 tickets valid |
| 3 | Move to done, no `runs/` folder | refused, names the review | refused |
| 4 | Review `merge`, no retro | refused | refused |
| 5 | Review `change`, retro done | refused | refused, names the verdict |
| 6 | Review `park` | refused | refused |
| 7 | Review with empty `result:` | refused | refused, "empty" |
| 8 | Review without frontmatter | refused | refused |
| 9 | Retro `result: draft` | refused | refused |
| 10 | Retro file empty | refused | refused |
| 11 | Review `merge`, retro done, no table | moves | moved |
| 12 | `01-review` change, then `02-review` merge | moves (latest counts) | moved |
| 13 | `01-review` merge, then `02-review` change | refused | refused |
| 14 | `09-review` merge, `10-review` change | refused (order by number) | refused |
| 15 | Only `2-review.md` (one digit) | not a review, refused | refused |
| 16 | Review with CRLF line ends | moves | moved |
| 17 | Review `result: merge   # comment` | moves | moved |
| 18 | Review with quoted `result: 'merge'` | not specified | refused (note 1) |
| 19 | Review file with invalid UTF-8 | refused | exit 1 with a Python traceback (note 2) |
| 20 | `02-review.md` is a directory | refused | refused |
| 21 | `retro.md` is a directory | refused | refused |
| 22 | Proposals all with outcomes | moves | moved |
| 23 | Proposal with empty Outcome cell | refused, names the row | refused, "proposal 1" |
| 24 | Outcome cell only spaces | refused | refused |
| 25 | Row with no Outcome cell | refused | refused |
| 26 | Empty Outcome, no trailing pipe | refused | refused |
| 27 | Settled Outcome, no trailing pipe | moves | moved |
| 28 | Second row unsettled, first settled | refused, names row 2 | refused, "proposal 2" |
| 29 | Outcome text exactly `fix` | not specified | refused (note 3) |
| 30 | Outcome with an escaped pipe | moves | moved |
| 31 | Outcome "dropped: no evidence" | moves | moved |
| 32 | Numbered row in a non-proposal table | not mistaken for a proposal | moved |
| 33 | Retro with text only, no table | moves | moved |
| 34 | Move to `in-review` with no records | allowed | moved |
| 35 | Same move to `done` run twice | second does nothing harmful | second refused "already in done", board unchanged |
| 36 | Key `../x` | refused | refused, no such ticket |
| 37 | Review record of AP-10 used for AP-1 | not used | refused, no review for AP-1 |
| 38 | Copy of the tested commit: move AP-11 to `in-review`, then `done` with its real records | moves | moved |
| 39 | Same copy, one real proposal's Outcome blanked, then `done` | refused | refused, "proposal 2" |
| 40 | `grep -ri "decision log"` outside `runs/` | no pointer | only the ticket's own text |
| 41 | `docs/decisions/`: ten files, frontmatter with title, status, owner, last_updated; `STATUS.md` holds no decision entries | as stated | holds; the eight old entries are present plus two new |
| 42 | Private paths, names or addresses in decisions, agents, ticket, admin | none | none found |
| 43 | Rule, `finish` skill, reviewer and supervisor agents, workflow note | by reading: the rule tells a session to run `finish` after a build without being asked; the skill runs review then retro by fresh agents and settles each proposal; the agents state the verdict and proposal forms | holds (`by reading`) |

## Decisions and open points

Notes, none blocking:

1. A review with `result: 'merge'` (quoted) is refused as `'merge'`. Safe direction; the template has no quotes.
2. A review or retro that is not valid UTF-8 is refused with a Python traceback instead of a one-line message.
3. An Outcome cell that is literally `fix`, `ticket` or `maintainer` is treated as a missing Outcome (the gate uses
   those words to detect a row without an Outcome cell). Safe direction, but a false refusal.
4. `CLAUDE.md` line 22 still calls `STATUS.md` the source of truth for "phase, decisions and open items", while
   decisions now live in `docs/decisions/`. It is not a pointer to a decision log, so item 2 holds, but the line is
   stale.
5. The gate checks only that an Outcome exists, not that it is true. This is stated in the build record and is not
   a Definition-of-Done item.

## Workflow observations

The record template has no field for the tested commit; this record adds a `commit:` line as the role asked.
