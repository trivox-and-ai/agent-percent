---
ticket: AP-22
stage: compliance
role: compliance
result: clear
commit: 66f66954fbd6f3fc32ca4cea34c97c24a0700543
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 32380
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. Nothing private or unlicensed gets out; no outside data, no money, no new package, no account.
The finished change on the merge head holds what the earlier looks asked for.

## What was done

Read the ticket, the earlier compliance records (13, 17) and `git diff base...HEAD` (code, tools, records).
Ran `python3 tools/check_private.py commits base..HEAD`: no finding; its warning says the maintainer's private list is
missing or empty, so names and streets were not checked by the tool. I searched the added lines by hand instead.

- New writes: `results/watched` (one word, no address, no count), `results/films/*` (frames, `film.json`, `started`,
  `complete`), `live.new`. All under `services/runner/results/`, gitignored. Unfinished renders and logs are removed on
  stop and on a failed start.
- Page server: the default error handler (which prints the viewer's address) is replaced by one naming only the kind of
  fault. A gain over before.
- Film guard and lab: no display, no sound, own folder, read-only config, container without network; xvfb and x11-utils
  dropped; ffmpeg, dsda-doom and freedoom stay at the pinned Debian versions. Nothing new to license; the footage rules
  of ADR-003 are untouched.
- `measure`: read-only, local page only, prints numbers (no arguments, environment, connections or addresses).
- `show start` failure prints a short code only.
- Added lines searched for home paths, addresses other than loopback, e-mails, tokens: none.
- Changes since the last clear (ea832e2): test, review and retro records, board and STATUS moves, a merge of main that
  brought in AP-41 process records and one line of the web README.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: no findings (private list empty, warning above).
- `git check-ignore -v services/runner/results/films/x`: matches the `services/runner/results*/` rule at line 35 of
  `.gitignore`.
- Search of added lines for home paths, IP addresses, e-mails and key prefixes: only the loopback address, and a test that
  asserts it is not printed.

## Decisions and open points

- Result: clear.
- Note: the private-name check stays blind until the maintainer fills the list (`tools/check_private.py install`).
- Note: a first visitor during the first-film wait gets the funnel's error; covered by AP-21.

## Workflow observations

None.
