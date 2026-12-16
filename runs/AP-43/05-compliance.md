---
ticket: AP-43
stage: compliance
role: compliance
result: clear
commit: 7f47eacb594df03f9bb4e5f06c06d58595ddf691
model: sonnet
tokens_out: total 27990
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The new scripts print only a status code, a duration, a verdict or file names; they read the page's name from the
server's private settings and never print, log or pass it on. No money, licence or new dependency.
The four points of the first look were done.

## What was done

Read the ticket, `02-compliance-plan.md`, `git diff base...HEAD` (scripts, README, tests, CI, records) and ran
`python3 tools/check_private.py commits base..HEAD` and `infra/prod-server/test_checks.py`.

## Evidence

- `check_private.py commits base..HEAD`: no finding; it warns that the private list is missing on this clone, so names
  and the like were checked by pattern only. I searched the added lines for home paths, addresses, e-mail, IP numbers and
  tokens: only `127.0.0.1`, github.com URLs of the repository, the reserved name `example.org` and a made-up test value.
- `public-check`: curl's stderr goes to nowhere, the settings file is read with `sed` (never sourced, no `set -x`, not
  exported), failures say "name not set". Tests cover a failing curl whose error text holds the name, the settings
  not reaching curl's environment, and a garbage settings line.
- `results-check` and `downtime` print counts and file names, never event or log content, also on failure (tests assert it).
- `show-log` drops journal lines holding the name and turns the home folder into `~`. `show-checkout` hints now point to it.
- The README keeps no `/home/` and no address but the repository's or 127.0.0.1 (a test enforces it).
- Nothing new is written to a file, sent out or kept; CI logs hold only test values. 22 tests in `test_checks.py` pass.

## Decisions and open points

Notes, not blocks: `show-log` drops only lines that hold the name, so another private value in a journal line would pass;
that was so before (the old hint printed the whole journal). The maintainer should fill the private list on this clone.

## Workflow observations

The private list is missing on this clone, so the pattern check is weaker than it reads.
