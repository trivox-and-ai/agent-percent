---
ticket: AP-22
stage: compliance
role: compliance
result: clear
commit: ea832e2ba0257d1fc1b177b991a2e3809e31d0a5
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 34358
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. Nothing private or unlicensed gets out; the change adds no outside data, no money and no new package.
The conditions of the earlier looks hold in the finished code.

## What was done

Read the ticket, the earlier compliance records and `git diff base...HEAD` (code, tools, records). Ran
`tools/check_private.py commits base..HEAD`: no finding; its warning says the maintainer's private list is empty here, so
names and streets were not checked by the tool, and I searched the diff by hand instead.

- New writes: `results/watched` (one word, touched while a page is open; no address, no count), `results/films/*`
  (`started`, `film.json`, frames, `complete`), `live.new`. All under `services/runner/results/`, covered by
  `.gitignore` (`git check-ignore` matches). Presence holds nothing about who watches.
- Page server: the standard error handler (which prints the viewer's address) is replaced by one that names only the
  kind of fault. A gain over before.
- Film guard: the engine runs with no display, no sound, its own folder and a read-only config; the lab still has no
  network. Failure of `show start` prints a short code only and removes unfinished renders and logs.
- `measure`: read-only; prints numbers only (no arguments, environment, connections, addresses). It requests the local
  page only.
- Licences and terms: the Dockerfile drops xvfb and x11-utils and keeps the pinned ffmpeg, dsda-doom and freedoom from
  Debian; nothing new is added. Footage rules of ADR-003 are not touched (no sound, same game). No money, no account.
- Searched the added lines for home paths, addresses, e-mails, tokens: only loopback and empty token fields.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: no findings, private list empty (warning above).
- `git check-ignore -v services/runner/results/films/x`: matches `.gitignore` line 35.

## Decisions and open points

- Result: clear.
- Note: the private-name check is blind until the maintainer fills the list (`tools/check_private.py install`).
- Note: first-ever visitor in the wait gets the funnel's error; known, covered by AP-21.

## Workflow observations

None.
