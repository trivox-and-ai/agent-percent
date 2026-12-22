---
ticket: AP-69
stage: compliance
role: compliance
result: clear
commit: 3ae24e80f4026b4a819548c299f0f0c4f9e4ea6f
model: sonnet
tokens_in:
tokens_out: total 27212
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The change reads the public pull-request lists and keeps one small state file of public branch names, flags and times.
It adds no new log, page or stream output, no credential, no money and no licence. The first look's points were done.

## What was done

Read the ticket, `03-compliance-plan.md`, and `git diff base...HEAD` (the job `infra/prod-server/board-status`, its tests, the
decision file, the pm's board changes, the new request, `seen_to_fail.py`). Ran the private-value check and searched the added
lines for credential words, addresses and absolute paths.

1. Touches: public GitHub lists (no login), `git ls-remote` output (now with `refs/pull/*/head`), and `known.json` in the job's
   state folder. No personal, viewer, game or credential data.
2. Ends up: `known.json` only (not in Git, not on the page, not on the stream). Output stays fixed words (`large`, `api`).
3. Less: page 100 to 30, memory capped at 1,000 branches and 256 KB, gone branches dropped, calls still at most 36 an hour.
4. Failure: an unsound or unreadable memory counts as empty; a write failure is let go; an oversize answer ends with a fixed
   word; no answer body is echoed. The memory is read through the safe reader with cases for pipes, links and wrong types.
5. The new request `admin/requests/2026-12-21-automatic-clean-up.md` asks the maintainer before any deletion and names no
   private value. Nothing in the diff deletes public content or loosens a guard.
6. `seen_to_fail.py` runs the tests in a sub-process and shows no environment or secret. The added lines hold no token,
   address or absolute path (only `tokens_out` frontmatter fields).

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: no finding; warning that the private list is empty, so names and
  streets are not checked (the maintainer fills it).
- `python3 tools/check_private.py files`: no finding, same warning.
- Search of added lines for credential words, addresses and absolute paths: nothing but `tokens_out` fields.
- The CI run was not named in the prompt; not quoted.

## Decisions and open points

- Note: the empty private list means a person's name or street could not be machine-checked; I read the diff by eye and found none.
- Note: the 1 MiB-per-entry answer limit (30 MiB total) rests on others' reports, as the decision says; it is a size limit, not a
  privacy question.

## Workflow observations

None.
