---
ticket: AP-14
stage: compliance-plan
role: compliance
result: clear
commit: 1bc6b3c164f557c647829b0e0a91a23f4828ca0a
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 20988
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Verdict: `clear`. The second plan closes the one block of `02-compliance-plan.md` (the shell could print the private
list) and writes in the three build conditions. Nothing is sent, nothing is added, nothing costs money.

## What was done

Read the ticket, `02-compliance-plan.md` and `03-plan.md`, and compared them point by point.

## Evidence

- Block 1 (shell can read the list): `03-plan.md` now denies the directory to Read, Grep and Glob, and the shell hook
  denies any command that names the directory or the file, with a test of `cat`, `grep -f` and `cd`. Done.
- Condition 2 (no value in a message): no message or traceback shows an entry, a match or command text; entries are
  plain text, never patterns. Done.
- Condition 3 (finding does not name the entry): "a value from the private list" only. Done.
- Condition 4 (missing list): every run outside CI warns; the second look records whether it was present. Done.
- Notes carried: the CI limit and the other limits are named; AP-15 tests move to the new scan; entries too short are
  refused.
- The four questions again: touches repository files, commits, `gh` text, the private list; ends in terminal and CI
  log as file, line and kind only; cannot be reduced further; failure refuses with the kind of error only.
- Licences and money: standard library only, no account, no service, no cost.

## Decisions and open points

For the second look to check:
- A shell command can name the list indirectly (a variable, a glob, a wildcard path). The hook is a stop for mistakes,
  as the plan says; check that the denial covers the home-directory forms and that no test or message holds the real
  path of the list.
- `install` must create the list readable by its owner only; check the mode.
- Short entries: the install text should say to avoid very short values, since matching ignores spaces and
  punctuation.
- Check by eye pictures and logs, and record whether the list was present when the scan ran.

## Workflow observations

The first look's block was resolved in one round; asking "who can read this, through the shell" was the useful question.
