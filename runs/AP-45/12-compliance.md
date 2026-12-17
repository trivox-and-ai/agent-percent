---
ticket: AP-45
stage: compliance
role: compliance
result: clear
commit: 003522c5721a8b9d26a8690ba439f8d082ef4ad9
model: sonnet
tokens_out: total 31618
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The change tightens four local check scripts and their tests; it adds no data source, network path, dependency, licence or cost.
No private value found in the diff or in the records. What the first look asked for was done.

## What was done

Read the ticket, `runs/AP-45/05-compliance-plan.md`, the decider's conditions (`10-plan-decision.md`), the build record and `git diff base...HEAD`
(13 files: five check scripts, one new helper `public-name`, tests, `seen_to_fail_checks.py`, README, ticket move, two records).
Ran `python3 tools/check_private.py commits base..HEAD`: exit 0, no finding. It warned that the maintainer's private list is missing, so
names, streets and the like were not checked by the tool; I therefore read the added lines for host names, addresses, home paths,
phone-like numbers and e-mail shapes myself.

## Evidence

- Domains in added lines: only reserved `.example.org` test names. No home path, no number, no address, no secret value; the test
  "secret", "content marker" and "fake host" are made-up strings, and the tests assert no run prints them (tearDown on the base class).
- New places where data is read, written, sent or shown: none beyond the first look. `public-name` reads the private settings file
  (regular file only, no waiting, size cap, never run, never printed, no error text) and prints names only to the two callers. Its
  output is checked line by line; a missing or odd helper gives `name not set`, exit 2, nothing shown. `public-check` discards curl's
  stderr (its text names the host). `show-log` drops lines with any public name, replaces the machine name (positionally and by
  `uname -n`, empty answer guarded, as the first look asked) and the home folder, takes only a number as argument.
  `results-check` prints relative names and counts, never file content; an unreadable file is one `FAILED unreadable: <name>`.
  `downtime` prints counts only.
- No secret is passed as an argument: the settings reach `show-log` only by environment variables that hold public names and the host name,
  inside the script's own awk; the tests pass fixtures by file and environment.
- Nothing is written to a file, the history or the website by the scripts. Tests use a temporary home and stubs for curl, systemctl,
  journalctl and uname; no network.
- Seen to fail: `seen_to_fail_checks.py` applies 55 broken versions, each asserted to occur exactly once; the build record reports 55 fail, 0 pass.
- Licences, platform terms, money: none touched.

## Decisions and open points

Notes, not blocks:

- The private list is missing on this machine, so the tool's name check did not run; the maintainer fills it with `tools/check_private.py install`. Worth
  rerunning before merge if it exists on the merging machine.
- Known limit, already stated in the script and README: a journal host name that is neither `uname -n` nor the fourth word is not masked. The first
  real `show-log` output at AP-24's deploy must be read by an agent before it is shown on air (first look note, still binding).

## Workflow observations

None.
