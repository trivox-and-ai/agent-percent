---
ticket: AP-72
stage: compliance
role: compliance
result: clear
commit: d62ed38809cbd04a417c95d21ce253f99f0314bc
model: sonnet
tokens_out: total 28514
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The change widens a privacy guard (it refuses more), adds no new place where data is written, sent or shown,
spends no money and adds no licensed material. What the first look asked for was done.

## What was done

Read the ticket, `runs/AP-72/02-compliance-plan.md` and `git diff base...HEAD` (check, tests, seen-to-fail script, README,
records, the follow-up ticket AP-76). Ran `python3 tools/check_private.py commits base..HEAD` and `files`.

- Check: a constant, one generator and a look-behind-free copy of the IPv6 pattern; it only reads text and reports file
  and line. No new input, output or storage.
- Tests and seen-to-fail script: test addresses are written in pieces joined at run time; the whole forms that appear are
  documentation-range or generic examples (a documentation range, hex dumps, MACs). The script uses temporary folders
  that are deleted; it prints test names and row labels only.
- Build record: timing is summarised as medians; no timing log or input file is committed (no log, timing or output file
  in the diff).
- Follow-up from the first look: item 5 (install in the main checkout) is moved word for word to AP-76, which exists in
  the backlog and is blocked by AP-72. Note 4 (no whole address, no committed timing files) checked and holds.
- Licences, terms, money: nothing added, nothing spent, no container or outside call.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: no findings; only the warning that the private list is absent in
  this clone (names and streets are not checked here; the maintainer's installed copy checks them).
- `python3 tools/check_private.py files`: no findings, same warning.
- CI run: not named in the prompt.

## Decisions and open points

Notes, none blocks:

1. Until AP-76 runs, the main checkout's installed hooks are the older copy and fail open for the new form; CI covers it.
2. The pool's redaction of printed lines does not see a key-and-address form (carried from the first look; AP-65 or a
   follow-up, a risk that already existed).
3. Three forms are still not found and are named in `tools/README.md` and the module text; compliance reads for them.

## Workflow observations

None for compliance.
