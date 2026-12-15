---
ticket: AP-18
stage: review
role: reviewer
result: merge
commit: d6f317aa5af931b49d3a866ec2deee7958ceb13d
model: claude-sonnet-5-5
tokens_out: total 30965
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Merge. Every Definition-of-Done item has proof from records 24 to 28; the only change since the reviewed commit 6eede23
is the merge of main (AP-34 guard, board key fix), which touches none of the show code. No blocking finding.

## What was done

Read the ticket, the diff against `base`, the diff `6eede23..HEAD`, records 27 and 28. Did not start the show, a container or a browser.

## Evidence

Definition of Done (13 items):

| Item | Proof |
|---|---|
| The agent invents (5 items) | tests and reviews 09, 14, 18, 19, 22, 27, 28; `services/runner/agent/` and `lab/` are unchanged since by `git diff 6eede23 HEAD` |
| The viewer follows (3 items) | same; `services/web/live/` unchanged since |
| One command starts, one prints the address, real browser, one stops | `27-test.md` rows 1-3, 15-16 (headless Chrome at the printed address); `show` unchanged since 566c7b9 |
| Public-address service only, known host, check seen to fail | `27-test.md` rows 5-7; failing check in `24-build.md` |
| Only the screen in the picture; private-data check of agent text | earlier test records; code unchanged |
| ADR-003 timing, versions, fixed container | `27-test.md` rows 8-11 |
| Load measured | earlier test records; code unchanged |

Own runs on d6f317a: `python3 -m unittest services.runner.test_show` 53 OK; `python3 -m unittest discover -s tools/tests -p 'test_*.py'` 74 OK; `python3 tools/board.py validate` valid (27 tickets).

Step 3: grep of the added lines for tailnet names, home paths, key blocks, tokens, mail addresses found nothing. The guard
changes in `.claude/` (AP-34 private_data.py, settings.json deny entries, finish skill, reviewer, tester, pm) only add denials
or requirements; no hook is loosened. The merge commit changes no show code. The run-record template lost its tokens_in line; this record follows it.

## Decisions and open points

None blocking.

Notes:
- `tools/check_private.py files` warns the private list is empty on this machine, so names are not checked here; CI has its own run.
- The address was tried only from the server itself (record 27); another device was not.
- The branch carries many changes beside the ticket (board renames, `tools/board.py`, pm agent, rules and workflow wording, AP-34 files). None is in a DoD item; they come from the maintainer-feedback work and from AP-34 and tighten only.

## Workflow observations

The diff against base is large because AP-34 sits on this branch through the merge; merging AP-34 first would keep it smaller.
