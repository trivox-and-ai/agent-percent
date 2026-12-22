---
ticket: AP-69
stage: compliance-plan
role: compliance
result: clear
commit: 565a4176567e41579bcb900f78cd213e2561c33f
model: sonnet
tokens_out: total 32042
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Clear. The design reads public GitHub data and adds one small state file of public branch names and times. It writes nothing new to a
log, a page or the stream, spends no money and adds no licence. The pm's board changes and the new request are clear too.

## What was done

Read the ticket, `01-pm.md`, `02-plan.md`, the request `admin/requests/2026-12-21-automatic-clean-up.md` and the branch's diff
against `base`.

1. **What the design touches.** Public pull-request lists of this repository (unauthenticated, 60 calls an hour), `git ls-remote` output,
   and a new `known.json` in the job's state folder. No personal data, no credential, no viewer or game data. The job uses no login; the
   one by-hand check uses the session's own `gh` login, which is not passed as an argument and is not printed.
2. **Where it ends up.** `known.json` holds branch names, an open/closed/none flag and times. The branch names are public already and the
   file stays in the state folder, not in the repository or on the page. Output stays as fixed words (`read <n> branches`,
   `unreadable (large)` or `(api)`); no answer body is echoed. The by-hand step asks for no path in its quotes.
3. **Less, or shorter.** The page size falls from 100 to 30 and the limit is bounded. The memory is capped at 1,000 branches and 256 KB,
   and entries for branches that are gone are dropped. The calls stay at 36 an hour at most, so it spends no more of the public quota.
4. **On failure.** A memory that cannot be read counts as empty and one that cannot be written is let go. An answer over the limit ends
   with a fixed word. The run's state files are read with the existing safe reader, with new cases for pipes, links and wrong types.
   Nothing private goes into an error message.

Money, licences and platform terms: none added. The 65,536-character figure comes from a community list, not from GitHub's terms. The
plan marks it as "taken from others", and a wrong guess ends in a refusal, not a leak. The plan stays within the API's published rate
limit and makes no scraping.

The pm's changes: board moves, comments, the `STATUS.md` lines and the run record hold no private value
(`python3 tools/check_private.py commits base..HEAD` gave a warning only that the private list is missing, and no finding). The new
request asks the maintainer to allow the monitor to delete this project's own build cache and old tool versions. That is a deletion of
this project's own non-public files, it stays within "cleanup only within this project", and it is filed as a request with `blocks:
AP-57`. It is the right route and needs no change.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: only the warning that the private list is missing or empty. No finding.
- The CI run was not named in the prompt.
- The record's own `python3 tools/check_private.py files` run and `ls -l` are in the reply of this stage.

## Decisions and open points

Notes, not blocks:

- The private-values list is still missing, so the check cannot see names or streets. That has an open request from before.
- At the build, check that the new decision `docs/decisions/2026-12-21-board-status-remembers-branches.md` and the test fixtures hold no
  real description text or private value: the plan builds 65,536-character fakes, which must be generated, not copied from a real pull request.
- At the build, check that the by-hand quote (the `columns.json` and `known.json` contents) shows no path and no private value.
- The idea of a monitor warning for a failing job is rightly left for the pm to file as a Task.

## Workflow observations

None.
