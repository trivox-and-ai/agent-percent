---
ticket: AP-54
stage: compliance
role: compliance
result: clear
commit: 2d465b5e0c4f87c3064ec3ff55c55674428a19e1
model: sonnet
tokens_out: total 37074
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The diff holds no CV content, no contact value, no CV folder path or name, no image and no credential. The one
new place that writes data (the page unit's drop-in) is written from a one-line file and never prints the value. Nothing
is added that needs a licence, and nothing is spent.

## What was done

I read the ticket, `02-compliance-plan.md`, `04-build.md` and the whole diff `base...HEAD`: `cv_live.py`,
`test_cv_live.py`, the README paragraph, the CI step, `STATUS.md`, the ticket move and the records. I did not open,
list or name the maintainer's private CV folders, read no environment file and ran no check against the live server.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: exit 0. It warned that the private list is missing or empty, so
  names and streets are not checked (a note, below).
- A pattern search of the added lines for email forms, phone forms, home paths, tokens and profile links found only
  `test@example.org` in a test's git setup, dates and repository paths. Paths named with `~` are the settings file, the
  drop-in's fixed location and the deploy's files: no folder of the CV.
- The records say "the specification's folder" and "the CV folder" and give neither path nor last name. The build
  record has counts only.
- Images in the diff: none.

## The asks of the first look

- **Output.** `cv_live.py` prints words, counts and repository paths. A page that is not JSON gives `unreadable <status>`,
  never the body. A refused path gives a refusal without the value. Done.
- **Shell loading.** The setting lives in the page unit's drop-in only (mode 700 folder, 600 file, written through a
  temporary file and a rename). The `elsewhere` check counts it in `show.env`, the shell and the show as 0. The README
  says so. The CI test runs on made-up data. Done.
- **Leak scan.** It reads the needles in memory, writes none to a file, prints kinds and counts, and covers files,
  commit messages and diffs, extra texts (the pull request body), added images, phone and email shapes and the session's
  command texts. The builder's two runs gave `hits: 0`. Done. The merge still needs the run with the pull request body
  as `--text`, as the build record says.
- **Record.** Counts only. Done.

## Four questions again

1. Touches: the CV text and the address (public by decision), one drop-in file, the page service.
2. Ends up: in the new private folder and on the public page (the address as an image, no phone, no pictures). Nothing
   in the repository, the log, the history or at another company.
3. Less: the page process alone gets the folder; the specification stays out of its reach.
4. Failure: errors give a kind and a place, not a value. The drop-in write is atomic. The restart refuses while a deploy
   or an update holds the lock, and never creates or removes the lock.

## Licences, terms, money

Nothing added: no dependency, asset or service. No money spent.

## Decisions and open points

- Note: the private list is still empty (`admin/requests/2026-12-14-private-list.md`), so the maintainer's name, street
  and phone are checked only by the ticket's own leak scan. This was there before and is not made worse.
- Note: `cv_live.py scan --commands` reads a session transcript. It prints counts only, so it is not a leak, but the
  transcript must stay out of the repository.

## Workflow observations

None.
