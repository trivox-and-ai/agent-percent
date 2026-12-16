---
ticket: AP-43
stage: compliance
role: compliance
result: clear
commit: d1747341a9c218f847987a3e9d878d008538bf7d
model: sonnet
tokens_out: total 27690
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The new scripts print codes, counts and verdicts only; no public name, home path or event content reaches a file,
log or screen. The four points of the first look were done. No money, licence or platform-term change.

## What was done

Read the ticket, the first look, the diff of `base...HEAD` (scripts, README, tests, CI, AP-24 note, records) and ran the
private-value check and both new test files.

1. Touches: the public name (read from the server's private settings), home paths in hints, the probe log, the results folder.
2. Ends: terminal and CI logs only; nothing is written, sent or kept. No new outside service.
3. Least: `public-check` prints a code; `show-log` drops the name's lines and shows the home as `~`; `results-check` prints file names and counts.
4. Failure: curl's error text goes to nowhere, the settings file is read with `sed` (never run, never exported), failures say "name not set"; `downtime` and `results-check` quote no content on failure.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: no finding; it warns the private list is empty on this clone, so
  only patterns were checked.
- A search of the added lines for home paths, addresses and names found only reserved example names, `127.0.0.1`, the
  repository's own URLs and the texts of the rules that forbid them.
- `test_checks.py`: 24 tests OK. `test_readme_commands.py`: 4 tests OK.
- First look, point 1 (curl error hidden): `2>/dev/null` in `public-check`, with a stub test. Point 2: `sed` read, no `set -x`. Point 3: verdict-only output. Point 4: test name is `test-show.example.org`, a fake home.

## Decisions and open points

- Note: `show-log` drops only journal lines that hold the name; other journal content is shown as before (not made worse).
- Note: the AP-24 ticket gained two items so its deploy uses these checks; that is a ticket text, nothing private.

## Workflow observations

The private list is still empty on this clone; the maintainer's list was not checked by pattern.
