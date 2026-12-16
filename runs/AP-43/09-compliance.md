---
ticket: AP-43
stage: compliance
role: compliance
result: clear
commit: c1ca4b6782bd3e03082e0b6129d61e19f7da8b62
model: sonnet
tokens_out: total 31326
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. The change adds scripts that print a code, a number or a verdict, never the public name, a home path or a
file's content; no new dependency, licence, money or outside service. The four points of the plan look are met.

## What was done

Read the ticket, the plan look (`02-compliance-plan.md`), the diff `base...HEAD` (scripts, README, tests, CI, the
AP-24 ticket edit, records) and ran the two new test files.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: no finding. It warns that the private list is missing on this
  clone, so names and addresses were checked by pattern only. I also grepped the diff, records included, for home paths,
  addresses and mail names: only the reserved `example.org`, `127.0.0.1`, repository URLs and made-up test values.
- Plan point 1: `public-check` sends curl's stderr to nowhere, prints only a 3-digit code or `000`; the test has a
  failing curl stub that would print the test name.
- Plan point 2: the settings file is read with `sed`, never sourced, never exported to a child, no `set -x`; failure says
  `name not set`. A test with a secret-looking line and a garbage line passes.
- Plan point 3: `results-check` prints file names and counts, `downtime` prints counts only (awk, no log content
  echoed, "not a probe log" without the line).
- Plan point 4: test names are `example.org` and a fake home; the README has no `/home/` path (a test enforces it).
- `show-log` drops journal lines holding the name and rewrites the home to `~`.
- `test_checks.py`: 24 tests OK; `test_readme_commands.py`: 4 tests OK. CI runs both.
- No new place where data is written or sent; the downtime log is the README's existing probe log in `/tmp`.

## Decisions and open points

Notes, not blocks:
- `show-log` filters only the public name and the home; other journal text is the show's own and was already on the
  screen before this change.
- The private list is empty on this clone; the maintainer's list should be used where it exists.
- The hardcoded lab name stays until AP-24, which now carries a checkable item for it.

## Workflow observations

The pattern check is weaker than it reads while the private list is missing.
