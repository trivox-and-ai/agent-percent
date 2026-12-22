---
ticket: AP-67
stage: compliance
role: compliance
result: clear
commit: 6990793bb482bc22d3c8c2738ba5c49d32e0c163
model: sonnet
tokens_in:
tokens_out: total 29106
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The change tightens the privacy check; no private value is published and nothing needs a licence. The one
loosening (three general IPv6 ranges in the worker script's exception) has the maintainer's recorded answer.

## What was done

Read the ticket, the plan-stage record, and `git diff base...HEAD` (17 files, records included). Ran
`python3 tools/check_private.py commits base..HEAD` (no finding; it warned that the private list is absent in this clone, so
names were not checked) and `files` (no finding). CI on the commit: success.

- Touches: the address pattern and its tests, one test-data line in `services/runner/test_show.py`, the tools README, a
  request, a session record, a decision and the run records. No new place where data is written, sent or shown; no secret
  passed as an argument.
- Exception: three values added to `EXCEPTED` as constants in pieces, still one path compared for equality, no file, line or
  folder added. `infra/worker/install-worker.sh` is not in the diff; its IPv6 line holds only the loopback, which passes by
  rule, and the three general ranges, which the exception covers. Nothing personal found in the lines read.
- Authority: `admin/requests/2026-12-22-worker-script-ipv6-ranges.md` is answered (option a) from the admin dialogue; the
  decision file supersedes the 2026-12-21 one in part and names the session. The answer matches the maintainer's message to
  the coordinating session ("Yes and yes").
- Rewritten test data is joined at run time (`"fe80" + "::1"`); no refused value appears plainly in a record or file.
- The `::/3` allowance applies only to two-colon matches, so nothing refused before now passes. The README and docstring state
  the fail-open of an old installed hook and the remaining gap (an address directly after a colon).
- Plan conditions 1 to 4 of the plan-stage record: done.

## Evidence

CI run on 6990793: success. `check_private.py commits base..HEAD`: no finding. `check_private.py files`: no finding.

## Decisions and open points

Notes only: after the merge, each clone needs `python3 tools/check_private.py install` again, as the README says; the
private list is not checked here, so names are covered only where the maintainer's list is present.

## Workflow observations

None.
