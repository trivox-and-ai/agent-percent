---
ticket: AP-25
stage: compliance
role: compliance
result: clear
commit: 7f0a8f0d3ee6af674e00d011a37059d12a3c9478
model: sonnet
tokens_out: total 38700
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The change is board text, two new tickets, ranks and STATUS.md, with no code. Nothing private is added. The
other project on the server is described only as "the other project" and is not named. The only gate that moves is
the hold-end rule, which the maintainer approved.

## What was done

Read `git diff base...HEAD` (36 files), `runs/AP-53/10-pm.md`, the decision `docs/decisions/2026-12-17-disk-hold-ends-at-room-level.md`
and the session record named in the task. Read the new tickets AP-58 and AP-59 whole, and the changed parts of AP-57,
AP-55, AP-54, AP-25, AP-12, `board/README.md` and STATUS.md.

## Evidence

- `python3 tools/check_private.py commits base..HEAD` exited 0. It warned that the maintainer's private list is missing
  or empty, so names and streets were not checked by the tool. A manual grep of the added lines for the other
  project's names, addresses, absolute paths, URLs and secret-like words found nothing. The only hits were the words
  "health check" and "tokens_out" or token counts.
- The other project is written as "the other project", "another project" or "the shared daemon" in AP-57, AP-55, AP-59,
  STATUS.md and `10-pm.md`. It is not named in the change.
- Data: AP-58 gives the size of a results file (10667938 bytes) and its name `story.jsonl`, with no content. AP-59 gives
  package-pin facts and no versions. No new place writes, sends or shows data.
- Licence, platform terms and money: none added. AP-59's throwaway full build uses disk and network from Debian
  archives that the project already uses. The ticket's own text says it waits on the maintainer's request.
- Loosening, checked one by one:
  1. AP-57's new item: a hold ends at the room level and never while critical. This is the maintainer's "option (a)",
     decided in `docs/decisions/2026-12-17-disk-hold-ends-at-room-level.md`. The item keeps the stricter-of-two rule and
     leaves the warning and critical levels unchanged. It requires a check seen to fail both ways. It is within what
     was approved.
  2. AP-57's removal item is tightened: only what is provably this project's, selected by name or label, and no
     unfiltered prune of the shared daemon. This follows the maintainer's direction.
  3. AP-54's `blocked_by` goes from `AP-33,AP-46` to `AP-33`. The block stood for "AP-46 has installed the deploy"
     (condition 2 of `runs/AP-33/03-plan-decision.md`), which the pm records as done. This is a dependency the ticket's
     own text defines, not a guard or a gate. AP-54 keeps its binding conditions, including the rules for the session
     that fills the CV folder. It adds no step that skips a check. I did not verify AP-46's install myself.
  4. AP-55 stays blocked by AP-57, so no new merge reaches a held deploy. It gains a measuring item.
  5. AP-58 and AP-59 are filed with checkable Definitions of Done. They do not change a rule or a gate.

## Decisions and open points

- Note: AP-59's "check that runs by itself" may fetch from the package archive. Its plan should name where it runs
  and what it sends, which should be nothing private. This is for the plan's compliance look, not a block.
- Note: the decision file's wording "the other project's writes" is generic and fine.
- Note: the missing private list means this look's name check rests on the grep above. The maintainer fills it with
  `tools/check_private.py install`.

## Workflow observations

The check_private tool prints a warning but exits 0 when its list is empty, so a green run does not mean names were
checked.
