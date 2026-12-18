---
ticket: AP-62
stage: compliance
role: compliance
result: clear
commit: 95c0f98bf4ff1d02f5c730975d952594b0bb0612
model: sonnet
tokens_in:
tokens_out: total 29997
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Clear. Nothing private, outside or unlicensed gets out; no money. This look repeats the earlier one (`08-compliance.md`,
on 886d670) for the whole diff and covers what came after it: the retro's wording fix and its records.

## What was done

Read the ticket, `05-compliance-plan.md`, `08-compliance.md` and `git diff base...HEAD` (21 files, records and evidence
included). Ran the private-value check. Grepped the added record and test lines for home or scratch paths, addresses, token
shapes and phone-like numbers: only the word "token" in `tokens_out` lines and prose about the checker never printing
secrets. Read the delta from 886d670 to the head: `devstate.py` words two decider results "sent back" instead of "rejected"
(display text only), one new unit test comparing page verdicts with the template's result list, two cases in the by-hand
seen-to-fail script, and the retro, review, test and compliance records.

## Evidence

- CI run 50310341030 on this commit: success.
- `python3 tools/check_private.py commits base..HEAD`: exit 0, no finding. It warned that the maintainer's private list is
  missing or empty, so names and streets were not checked by pattern; I read the diff for those by eye and found none.
- New places where data is written, sent or shown since 08: none. The delta changes only two fixed display words and tests.
- Whole change: `tools/check_ci_tests.py` reads `git ls-files`, the workflow and the not-run list, writes nothing and prints
  repository paths and fixed sentences; the new CI steps have no `env:` and no secret; `finish/SKILL.md` passes plain words
  to `devstate.py`.
- `.github/ci-not-run.txt` has one entry (the live deploy test), which CI did not run before this ticket either; the file's
  header says only the admin dialogue may add entries. The loosening is not made worse.

## Decisions and open points

- Note: the private list is not installed on this machine, so the pattern check of names is blind here. The maintainer can
  run `python3 tools/check_private.py install`. Not caused by this ticket.
- Licences and money: nothing added from outside; a little more CI time, no spend.

## Workflow observations

None.
