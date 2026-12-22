---
ticket: AP-82
stage: compliance
role: compliance
result: clear
commit: e1466207692eef6dbdd0c4f4740d4246c4ec3050
model: sonnet
tokens_out: total 27173
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The change moves the exporter's `{age, state}` file into its own markers folder and points the page at the same
folder. No new data, no new outbound place, no dependency, licence or spend.

## What was done

Read the ticket, the plan-stage record and `git diff base...HEAD`. Checked the four things the first look asked for:
no unit or `show.env` sets `AGENT_PERCENT_DEV_STATE` (the infra README says so; grep finds only that line); five
documents say "markers folder"; the page's folder rule is a copy of the exporter's with no import; the stale unit
comment is filed in `STATUS.md`. The folder is made with mode 700, `begin`/`end` only mark, the sweep removes only the
exporter's own temporary prefix, and markers skip the exporter's own files. The page serves the empty answer when no
folder is found. Added lines hold no home path, address, email or token (only the `tokens_out` field names).

## Evidence

- `python3 tools/check_private.py commits base..HEAD`: no finding, with the warning that the private list is missing
  or empty, so names and streets were not checked by the tool. I read the diff for them by eye and found none.
- `python3 tools/check_private.py files`: same warning, no finding.
- No CI run was named in the prompt. No test suite was run (not allowed here).

## Decisions and open points

Notes, not blocks:
- The private list is missing on this machine; the maintainer may run `tools/check_private.py install`.
- The stale unit comment waits in `STATUS.md` for a deploy that restarts the show anyway.

## Workflow observations

None.
