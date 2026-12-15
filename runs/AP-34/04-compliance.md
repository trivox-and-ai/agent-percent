---
ticket: AP-34
stage: compliance
role: compliance
result: clear
commit: d9979d0
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 25595
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The change only narrows what agents may read: two deny rules, one hook pattern with its own message, tests and records.
No token, login name or personal value is written anywhere. No licence, platform term or money is touched. Clear.

## What was done

Read the ticket, `03-compliance-plan.md` and `git diff base...HEAD`, and ran `python3 tools/check_private.py commits base..HEAD`.

- **New places where data is written, sent or shown:** none. The denial message names the folder and the safe command
  (`gh auth status`) and repeats nothing from the call.
- **Tests and records:** they use only folder and file names (`hosts.yml`, `GH_CONFIG_DIR`), a dummy path and the
  prefix name `github_pat_`; the home path in the tests is split in the source and names no one. The tests feed the hook
  text and never open the token file. A grep of the added lines for token shapes, absolute home paths and addresses found
  only those names.
- **Secrets in arguments:** none.
- **What the plan check asked for:** done. The note to check records for a real token or login name was met; the docstring
  says what is not stopped (a name put together from pieces, a content search through the home directory) and what covers
  it (`tools/check_private.py`, AP-4/AP-8); the tests were seen to fail first (25 failures, then OK).
- **Less data, shorter keeping:** nothing is kept.

## Evidence

`check_private.py commits base..HEAD`: exit 0; the only output is the known warning that the private list is empty
(`admin/requests/2026-12-14-private-list.md`). That warning means names and streets are not checked by pattern; I read the
diff by eye for them and found none.

## Decisions and open points

Notes, not blocks:

- The `hosts.yml` name is denied everywhere, so a future file of that name will be refused. Accepted in the plan.
- The timing test of the data hook fails on a loaded server with or without this change (build record); for the retro.
- Both skipped-step and the wrong-key faults are already recorded in the build record.

## Workflow observations

The first look came after the build; recorded in the build record. The result of this look does not depend on it.
