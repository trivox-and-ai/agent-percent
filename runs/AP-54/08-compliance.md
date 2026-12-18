---
ticket: AP-54
stage: compliance
role: compliance
result: clear
commit: 56f06b4179f5a69b51d970f89f6227340e4b4cf8
model: sonnet
tokens_out: total 41314
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Clear. The branch holds no CV content, no contact value and no CV folder path or name. It adds no picture, no
dependency, no licence and no cost. Both asks of the plan look were done: the setting is only in the page unit's
drop-in, and every check prints counts and verdicts only.

## What was done

I read the ticket, `02-compliance-plan.md`, the decision's rulings, `04-build.md`, and `git diff base...HEAD`
(`cv_live.py`, `test_cv_live.py`, the README paragraph, the CI step, `STATUS.md`, the ticket move and the records). I
ran `python3 tools/check_private.py commits base..HEAD`. I did not open, list or name the private CV folders, read no
environment file and touched no live service. CI run 50253538112 on this commit: success (given).

## Evidence

- `check_private.py commits base..HEAD`: exit 0, with the warning that the private list is missing or empty, so names
  and streets are not checked (note below).
- A pattern search of the AP-54 records and `test_cv_live.py` for email forms, phone forms, home paths, profile links
  and a folder-like token: only dates, repository paths, `test@example.org` and the word "/home/" in a test table row
  that counts it. No value.
- `cv_live.py`: the folder's path is read from a one-line file and refused unless it is a safe absolute folder, so no
  secret is an argument. The drop-in is written through a temporary file and a rename, folder 700, file 600. Output is
  counts, verdicts and repository paths. A page body is never echoed on a parse failure. An error prints the exception
  class only. The leak scan reads its needles in memory and never prints a matching line. `restart` opens the deploy's
  lock without creating it and a made-up lock needs a stub `systemctl` (the merge fix).
- Failure paths: `undrop` is the way back; a refused write or a held lock ends with a word, not a value.
- New places that write data: the drop-in (one path line, private to the page unit, outside the repository). Nothing is
  sent to another company or shown on a stream.
- Longer kept: the drop-in lasts as long as the page uses the CV, which is the ticket's purpose. The scratch
  `cv-where` file is a path and no content (named in the build record as removed).
- Licences, terms, money: nothing added, nothing spent.

## Decisions and open points

- Notes, not blocks: the private list is still empty (`admin/requests/2026-12-14-private-list.md`), so the
  maintainer's name and phone are not caught by the pattern check; the plan's needle scan covers part of that. This was
  there before and is not made worse.
- The supervisor's retro comment asks the merging session to run `cv_live.py scan --pid <page MainPID> --page 8018
  --text <PR body file> --text <merge message file>` and merge only on `hits: 0`. I ask the same: the PR text and the
  merge message are not in this diff, so this look could not see them.
- The live page's settings and the picture were checked by the tester on the server, not by me.

## Workflow observations

None.
