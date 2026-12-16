---
ticket: AP-27
stage: compliance
role: compliance
result: clear
commit: 29536018a49bf63fcb4ebd3d34bbf96c089bcf1d
model: claude-sonnet-5-5
tokens_out: total 28485
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The change adds two page addresses and static text; the CV screen holds only the two public links already in
`README.md` line 42. No new place where data is written, sent or shown; no licence, platform term or money.

## What was done

Read the ticket, `03-compliance-plan.md` and `git diff base...HEAD` (records included). Ran
`python3 tools/check_private.py commits base..HEAD`: no finding, but the private list is missing on this clone, so names and
addresses were not checked by it (still outstanding with the maintainer).

- `serve.py`: `/lab` and `/cv` answer with the same file as `/`, same host check, headers and CSP; every other path is still 404.
- `index.html`: no `<img>` with a source in markup, no email, phone, mailto or image on the CV; the picture and story
  start only on the live screen, so a visitor of `/lab` or `/cv` does not wake the lab. The two links equal README's.
- Tests assert the above (exact hrefs against README, no `@`/`tel:`/7+ digits/`<img>`, refused paths); `check.py` lists the new paths.
- Build record and AP-26 comment: no path, address, port, name or credential.
- The plan's asks: the Chrome script is not in the diff; no screenshot is committed yet, so nothing to inspect.

## Evidence

- `git diff base...HEAD --name-only`: no image or script files besides the four service files.
- `README.md` line 42 holds both CV links.

## Decisions and open points

Notes, not blocks:
- Screenshots for `runs/AP-27/` (DoD) are not in the diff. When added they must follow the plan's ask: test show only, no browser
  chrome, user name, home path or private address. Compliance has not seen them.
- A hidden live screen keeps polling at 400 ms and counts toward the 40-viewer limit; recorded in AP-26, not made worse for a
  visitor who never opens the live screen.

## Workflow observations

The private list is missing here, so personal-name checks stay blind.
