---
ticket: AP-61
stage: compliance
role: compliance
result: clear
commit: c886e12cd1cd4aa7d2c5a886b88f7bebbb5b1c5a
model: sonnet
tokens_out: total 34688
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Clear. Nothing private or unlicensed gets out, and nothing new is spent. Since the last clear (5547bc3) the change only
added hardening in the fetcher and the board tool (a file counts as missing unless it is a regular file) and merges of
main.

## What was done

Read the ticket, the two earlier compliance records (`05-compliance-plan.md`, `08-compliance.md`), `git diff base...HEAD`
(31 files) and the delta from 5547bc3 to this commit for `infra/prod-server/board-status`, `tools/board.py`,
`services/web/live` and the AP-61 records. Ran the private check. Nothing else was run.

## Evidence

- CI run 50320290738 on this commit: success.
- `python3 tools/check_private.py commits base..HEAD`: exit 0, with a warning that the private list is missing or empty,
  so names and the like are not checked by it. I searched the AP-61 records, the request and the decision by hand for
  token shapes, key headers, addresses, phone-like numbers: the only hits are made-up values assembled at run time in
  the existing deploy tests (fake host, fake login), which are not real.
- Data flow unchanged from the first look: public GitHub data (branch names, file names under `board/`, pull request
  state) read without a login; written only as `{key: in-progress | in-review}` plus fixed fields to a state folder of
  mode 700 outside every checkout; shown as a column and a `source` word. No `Authorization` header, empty credential
  helper, no secret in an argument.
- New in the delta: `read_regular` and `open_lock` open files with `O_NOFOLLOW` and `O_NONBLOCK` and accept only regular
  files; the state folder, `wait.json`, `columns.json`, the lock and the checkout's `tools/check_private.py` are all
  refused if they are a link, a pipe or a folder. Failure writes `ok: false` and prints a fixed word (`state`, `lock`,
  `scan`, `write`). This reduces what a hostile file in those places could do; it adds no output and no data.
- The scan loads the checkout's own `tools/check_private.py` by reading it (capped at 1 MB) and executing it. The file is
  from the show's checkout of main, which has passed review; it is not outside input. Note only.
- Request `admin/requests/2026-12-18-push-at-in-progress.md`: open, asks the maintainer, holds no private value, nothing
  waits on it.
- Licences and terms: standard library and `git` only; unauthenticated public REST use within GitHub's documented limit
  (the fetcher makes at most 3 calls a run and stops after a 403 or 429). Money: none.
- First look's six conditions were checked in the second look at 5547bc3 and the code for them is unchanged.

## Decisions and open points

Notes, not blocks:
- The maintainer's private list is missing on this machine, so names and streets are not scanned. It was so before this
  ticket; the maintainer fills it with `tools/check_private.py install`.
- Pushing a branch earlier makes a plan public earlier; that is the open request, and this change pushes nothing earlier.
- An abandoned pushed branch shows its ticket for up to 7 days; the branch is already public.

## Workflow observations

None for compliance.
