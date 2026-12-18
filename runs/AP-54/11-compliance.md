---
ticket: AP-54
stage: compliance
role: compliance
result: clear
commit: 829c74a5cb7681b84af680198c9280c0d4199c4d
model: sonnet
tokens_out: total 28533
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Clear. The branch holds no CV content, no contact value and no CV folder path or name. It adds no dependency, no licence
and no cost. Round 2 only narrows the leak scan's phone shape; it adds no new place where data is written or shown.

## What was done

I read the ticket, `02-compliance-plan.md`, `08-compliance.md` and `git diff base...HEAD`. For round 2 I read the diff
from `56f06b4` (the commit of my last look) to this commit: `cv_live.py` (`ORDINARY`, `ordinary_blanked`, `shapes`,
`scan`), its tests and the records. I ran `python3 tools/check_private.py commits base..HEAD`. I did not open, list or
name the private CV folders, read no environment file and touched no live service. CI run 50255930886 on this commit:
success (given).

## Evidence

- `check_private.py commits base..HEAD`: exit 0, with the warning that the private list is missing or empty, so names
  and streets are not checked (note below).
- A pattern search of the whole diff for email forms, phone forms, profile links and home paths (made-up
  `example.org` addresses excluded): the hits are CI run numbers, token counts and the test table's made-up strings
  (made-up CI run and job numbers). No real value.
- Round 2: the scan blanks ordinary record numbers (hashes, times, counts after a label, URL segments) before applying
  the phone rule. The scan runs on the server, keeps needles in memory and prints counts. The change cannot send or
  show anything new. A plainly written phone (plus, spaces, dashes, brackets) matches none of the blanking patterns, and
  the tests cover both sides. The `rev-list --all` read is local and only compared, never printed.
- Unchanged from the first look: the setting only in the page unit's drop-in, written through a temporary file and a
  rename (folder 700, file 600); the path is read from a one-line file, never an argument; errors print a class, not a
  body; `undrop` is the way back.
- Licences, terms, money: nothing added, nothing spent.

## Decisions and open points

- Notes, not blocks: the private list is still empty (`admin/requests/2026-12-14-private-list.md`), so the maintainer's
  name and phone are not caught by the pattern check. It was there before and is not made worse.
- The blanking trades some phone-shape recall for fewer false hits in records, for example a long digit run after the
  word "total" or "run". This is the scan's own aid, not a gate on its own: the pattern check and the plain-shape scan
  stay. A note.
- As in `08`: the PR body and the merge message are not in the diff. The merging session should run
  `cv_live.py scan ... --text <PR body file> --text <merge message file>` and merge only on `hits: 0`.

## Workflow observations

None.
