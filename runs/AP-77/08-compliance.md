---
ticket: AP-77
stage: compliance
role: compliance
result: clear
commit: 61b9b9849c97ba1fcdd7de19f7d746a4b1ec619d
model: sonnet
tokens_out: total 115338
started: 2026-12-23
ended: 2026-12-23
---

## Summary

Clear. The change lets the deploy install AP-25's exporter and adds tests and documents. Nothing private and nothing
without a licence gets out; no money is spent. What both first looks asked for is done.

## What was done

Read the ticket, `02-compliance-plan.md`, `06-compliance-plan.md`, and `git diff base...HEAD`: `deploy`, the tests,
the live suite, the old-script diff in testdata, the four documents, the board files and the records of AP-77 and AP-47.
Scanned the added lines for server paths, mail and network addresses, token and key shapes and drop-in values. Read in
`tools/devstate.py` where the exporter takes its settings and what it says it writes and prints.

1. Touches: the deploy's unit lists, the test render of the exporter's and the page's units, tests, documents. From the
   merge on, the live exporter runs and the page shows its state: ticket, stage, agents and the monitor's public
   sentences, filtered, as AP-25 built and cleared it. This is the one new thing shown, and it was asked for.
2. Ends: `dev-state.json` in the exporter's markers folder, served at `/dev-state`. A test render uses a folder in the
   test state folder, served by the test page. Nothing goes to another company.
3. Less: one file, rewritten each run. The deploy neither reads nor writes the drop-in. No secret is passed as an
   argument.
4. Failure: the deploy and the exporter print fixed words; the live suite's step 3b prints only systemd result fields;
   the new tests compare rendered live units with a fixed message, so a failure shows no server path.

Notes of the first looks:

- No drop-in value and no live drop-in path is in any added line; the documents name only the kinds of setting.
- Tests use scratch or test state folders; the suite reads no unit environment.
- The page unit's extra line appears in test renders only; a test holds the live half, with a broken version listed.
- The page gets no new route or listing (no file under `services/` changes).

Licences, platform terms and money: nothing added, nothing spent.

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: exit 0, with its warning that the private list is missing or
  empty, so names and streets are not checked by it.
- Commit authors and committers in `base..HEAD` (27): the project's account with a no-reply address only.
- CI: the prompt names pull request 85 and no conclusion, so none is quoted.
- No test suite was run.

## Decisions and open points

Notes, none blocks:

1. Before the merge the coordinator's drop-in must hold the three settings of decision condition 2, the public host
   name included (the exporter's filter uses it), mode 600, and never `AGENT_PERCENT_DEV_STATE`. This look did not
   open or check it.
2. The live `/dev-state` answer is first seen after the install; AP-47's decision (condition 10) has its second look
   compare it with the kinds of value the drop-in holds.
3. The private list was absent here, so names were checked by reading only.

## Workflow observations

None.
