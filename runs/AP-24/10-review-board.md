---
ticket: AP-24
stage: review
role: reviewer
result: merge
commit: dcc7a20c4ffd1e9610ef00617777b7f84f1ef35d
model: claude-sonnet-5-5
tokens_out: total 30794
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The board change carries both conditions as `runs/AP-24/08-pm.md` quotes them; nothing was dropped; STATUS "Next"
agrees with the rank; `validate` passes. The decision files are not in this clone, so the wording is checked only
against the pm's quotation and the internal consistency of the tickets. Verdict: merge, no blocking finding.

## What was done

Definition-of-Done items of this change:

- AP-24 condition 1 (two monitor items removed, install item added, `public-check` and "runs by itself" reworded):
  the diff of `board/backlog/006-AP-24.md` shows exactly these edits and no other item changed. Proven by the diff.
- Removed items reappear unchanged in AP-46 F1 and F2 (compared against the removed diff lines); the removed clause is
  in F3. Nothing dropped.
- AP-46 (F1 to F8, title, EPIC-06, P1, `blocked_by: AP-24`), rank 007 right after AP-24 (006). Present.
- AP-25 condition 1(a), AP-47: five items, `blocked_by: AP-24,AP-25`. Present. 1(b), AP-48: Bug with version, steps,
  expected and actual, two items, no dependency, P1, rank 001. Present. AP-25's DoD unchanged (comment only).
- Each new ticket is checkable (measured figures, named commands, time limits) and reads on its own for a stranger.
  AP-47 and AP-46 carry a Problem section; AP-48 a version and a table.
- STATUS "Next": AP-48, AP-21, AP-25, AP-24, AP-46, AP-23, AP-28 matches the backlog files in order (001, 004, 005,
  006, 007, 008, 009). AP-47 (034) is named in the open item, not in "Next"; fine, it is blocked.
- `python3 tools/board.py validate`: "board is valid: 48 tickets".

## Evidence

- Ran validate; listed `board/backlog`; read the three new files, the AP-24, AP-25 diffs and `08-pm.md`.
- Grepped AP-24 for leftover mentions of the removed items: only the rewritten Problem paragraph and the comment.
- Checked for private data: none found in the changed files.
- Not checkable: the word-for-word match with `07-plan-decision.md` and `runs/AP-25/06-plan-decision.md`, because
  those files are not in this clone.
- Files changed that no item needs: none. `board/README.md` (next key AP-49) and STATUS follow from the new keys.

## Findings

- Note: `board/backlog/008-AP-23.md` line 42 (a comment dated 2026-12-16) says the monitor's cost and timer survival
  were "moved there" to AP-24; they are now AP-46's. Comments are append-only, so the next AP-23 comment could correct it.
- Note: AP-24's Problem line 31 now runs past 120 columns; style only.

## Decisions and open points

None.

## Workflow observations

A `--rank` option on `board.py new`, as the pm suggests, would remove the hand renames.

## Note added by the session that merged the change

The wording this review could not check was checked against the two decision records on the ticket branches
(`runs/AP-24/07-plan-decision.md`, `runs/AP-25/06-plan-decision.md`): the three titles and the three reworded phrases
occur in the tickets exactly as in the decisions (compared with line breaks flattened).
