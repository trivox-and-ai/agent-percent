---
ticket: AP-77
stage: compliance
role: compliance
result: clear
commit: a62e64a956c866c84ed66f3d4eab982a4d009467
model: sonnet
tokens_out: total 45597
started: 2026-12-23
ended: 2026-12-23
---

## Summary

Clear. Since look 08 (61b9b98) only one README sentence, the ticket's `blocked_by`, a round 2 note and the records 08 to
10 were added; no code or test changed. Nothing private and nothing without a licence gets out; no money is spent.

## What was done

Read the ticket, `06-compliance-plan.md`, `08-compliance.md`, `09-test.md`, `10-review.md`, the diff
`61b9b98..HEAD`, and `git diff base...HEAD` for `deploy`, the documents and STATUS.md. Scanned all added lines of
`base...HEAD` for home and temporary paths, mail and network addresses, private host suffixes, token and key shapes and
settings with values. Test and live-suite files are unchanged since look 08 and were not read again.

1. Touches: the deploy's unit lists, the test render of the exporter's and the page's units, tests, documents and
   records. From the install on, the page shows the development state AP-25 built and cleared.
2. Ends: `dev-state.json` in the exporter's markers folder, served at `/dev-state`; test renders use test folders.
   Records and the branch are public. Nothing goes to another company.
3. Less: as in look 08, nothing to remove. The new records carry unit names, load figures, times, test image names and
   the mode of the drop-in, none of its content, path or values.
4. Failure: unchanged since look 08 (fixed words; no drop-in value printed).

What the first looks asked for is done, as look 08 found; no file it rests on changed. The new README sentence (a hand
`deploy install` switches a stopped timer on again) tells a person how a stop can be undone and holds nothing private.

Licences, platform terms and money: nothing added, nothing spent.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: exit 0, with its warning that the private list is missing or
  empty, so names and streets are not checked by it.
- The scan of added lines: no hit.
- `python3 tools/check_private.py files`, run with this record written: exit 0, with the same warning.
- The five commits after 61b9b98: author and committer are the project's account with a no-reply address.
- CI: the prompt names pull request 85 and no conclusion, so none is quoted.
- No test suite was run.

## Decisions and open points

Notes, none blocks:

1. `07-build.md`, "Round 2", says the unit comment naming two drop-in settings instead of three joins the stale-comment
   item in STATUS.md. It does not: that item names only the half sentence AP-82 left. STATUS.md should get the second
   sentence, or the record's claim stays untrue.
2. Before the merge the coordinator's drop-in must hold the three settings, mode 600, and never
   `AGENT_PERCENT_DEV_STATE`. `09-test.md` checked the mode only; this look did not open it.
3. The live `/dev-state` answer is first seen after the install; AP-47's second look compares it with the kinds of value
   the drop-in holds.
4. The private list was absent here, so names were checked by reading only.

## Workflow observations

None.
