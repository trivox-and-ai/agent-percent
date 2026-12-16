---
ticket: AP-27
stage: compliance-plan
role: compliance
result: clear
commit: 9f8a1920396da3b477ef7d26f4b9c1e5f90f959a
model: claude-sonnet-5-5
tokens_out: total 22271
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The design touches no personal data, credential or outside data beyond two public links already in `README.md`.
Nothing new is written, sent or shown by a third party; no licence, platform term or money is involved.

## What was done

Read the ticket, `02-plan.md`, `README.md` (the two links), `serve.py` headers. Ran `tools/check_private.py commits base..HEAD`:
no finding, but it warned that the maintainer's private list is missing, so names and addresses were not checked by it.

1. Touches: static page text, three addresses, the existing allow-list. CV screen: the GitHub and LinkedIn links only,
   both present in `README.md` line 42. No email, phone, image, domain.
2. Ends up: the page (website, and so the stream when shown). No new file, log, history entry or outside company.
   Screenshots go to `runs/AP-27/` (public): they show only the placeholder screens and the test show.
3. Minimal: no state file read, no new request path, no polling added; a CV or Lab visitor no longer wakes the lab.
4. Failure: unknown paths and hosts get 404/403 with no detail; the CSP stays; the test show uses its own port and
   results folder, never the live one.

## Evidence

- `README.md` line 42 holds both links the plan names.
- Plan's CV test: only the two `href`s, no `@`, no `tel:`, no 7+ digit run, no `<img>`.

## Decisions and open points

Asks for the build (notes, not blocks):
- Screenshots in `runs/AP-27/` must come from the test show with its own lab name, and show no browser chrome with
  tabs, bookmarks, a user name, a home path or a private address. Check each before committing.
- The nav test and the CV test must also hold for the file as served (the plan covers this).
- The Chrome script stays in scratch; if it is kept, it must carry no path or port of the live show.
- Compliance of the finished change will re-run the private check with the list installed if available.

## Workflow observations

`check_private.py` has no private list on this clone, so personal-name checks are blind; the maintainer's installation is outstanding.
