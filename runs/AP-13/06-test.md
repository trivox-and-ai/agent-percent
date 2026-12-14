---
ticket: AP-13
stage: test
role: tester
result: pass
commit: 2d10d8d2aaeeafe88b8d53e0cf34146fbffde4aa
model: sonnet
tokens_in:
tokens_out: total 43824
started: 2026-12-14
ended: 2026-12-14
---

## Summary

All 53 cases run; none showed wrong behaviour. `move done` and `ready` refuse every stale, missing, failed, damaged or code-changed case and accept record-only changes.
The agent, skill and decision-file items were checked by reading.

## What was done

Each case ran in a fresh clone at the tested commit, with a ticket in `in-review`, ticked items, a review, a test and a retro whose commits were set per case.
Base setup: review `merge` and test `pass` at the tested commit, retro `done`. "Move" is `tools/board.py move AP-13 done`; "ready" is `tools/board.py ready AP-13`.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | Move, all records agree | moved to done | moved |
| 2 | Ready on that uncommitted result | refuses, uncommitted | refused, uncommitted changes |
| 3 | Move again after closing | refuses | refused, already in done |
| 4 | Test result `fail` | refuses | refused |
| 5 | Review result `change` | refuses | refused |
| 6 | No test record | refuses | refused |
| 7 | No review record | refuses | refused |
| 8 | Code file edited, uncommitted | refuses, names file | refused, names `tools/board.py` |
| 9 | New untracked code file | refuses | refused |
| 10 | Code edit committed | refuses | refused |
| 11 | `docs/workflow.md` edited | refuses (not a record) | refused |
| 12 | `docs/architecture.md` edited | refuses | refused |
| 13 | STATUS, CHANGELOG, retro, board note, admin request, docs/decisions file changed | accepted | moved |
| 14 | `.py` file in `docs/decisions/` | refuses | refused |
| 15 | `.sh` in `runs/AP-13/evidence/`; `.py` in `runs/AP-13/` | refuses | both refused |
| 16 | `.md` in `runs/AP-13/evidence/` | accepted | moved |
| 17 | `.claude/rules/RULES.md` changed | refuses | refused |
| 18 | Test file `tools/tests/test_board.py` changed | refuses | refused |
| 19 | Filename with newline; filename with spaces and accent | refuses, names file | both refused, correctly named |
| 20 | `.PNG` upper-case extension in evidence | n/a (judgement) | refused (strict, harmless) |
| 21 | `commit:` short hash | refuses | refused, needs full hash |
| 22 | `commit:` empty | refuses | refused |
| 23 | `commit:` line missing | refuses | refused |
| 24 | `commit:` all-zero unknown hash | refuses | refused, unknown commit |
| 25 | `commit:` holds shell text `;touch pwned; $(touch pwned2)` | refuses, nothing executed | refused, no files created |
| 26 | Commit set to the initial repository commit | refuses, lists changed files | refused |
| 27 | Test record is binary | refuses in one line | refused: not UTF-8 text |
| 28 | Test record empty | refuses | refused: no frontmatter |
| 29 | Test record without frontmatter delimiters | refuses | refused |
| 30 | Older test pass, latest test `fail` | refuses | refused |
| 31 | Older test `fail`, latest `pass` | accepted | moved |
| 32 | Test file named `2-test.md` (bad name) | not counted, refuses | refused, no test record |
| 33 | Retro missing | refuses | refused |
| 34 | Unknown key | refuses | refused, no such ticket |
| 35 | Run from another working directory | works on the tool's own checkout | moved |
| 36 | Ready on ticket not in done | refuses | refused |
| 37 | Ready with a tracked edit uncommitted | refuses | refused |
| 38 | Ready with an untracked file | refuses | refused |
| 39 | Ready, closed and committed | ready, prints hash | ready at HEAD hash |
| 40 | Ready, code committed after close | refuses | refused, names file |
| 41 | Ready, code file renamed after close | refuses | refused, names both paths |
| 42 | Ready, code file deleted after close | refuses | refused |
| 43 | Ready, test result set to `fail` and committed | refuses | refused |
| 44 | Ready, only a record committed after close | ready | ready |
| 45 | Ready, accented evidence filename | ready | ready |
| 46 | Ready on a different branch with the same commit | ready | ready |
| 47 | Ready, unknown key | refuses | refused |
| 48 | Ready, no key argument | usage error | usage error, exit 2 |
| 49 | `validate` on the board | valid | valid, 13 tickets |
| 50 | Definition of Done: tester agent file (`.claude/agents/tester.md`) | fresh-context, own cases, records pass or fail | by reading: it says so |
| 51 | `finish` skill runs reviewer and tester, merges without asking when both agree and CI green | steps present | by reading: steps 2 and 6 say so; `--admin` is forbidden |
| 52 | Refusals have tests seen to fail first | before and after evidence | by reading: `evidence/tests-before.txt` shows failures, `tests-after.txt` shows 23 tests OK |
| 53 | What goes to the maintainer is written down | present | by reading: decision file "What still goes to the maintainer instead" |

## Decisions and open points

- A record edited after it was committed is still a record: the checks do not notice a test result changed from `fail` to `pass` by hand. This follows the design, which trusts records. Not a failure.
- Case 20: `.PNG` upper case is treated as code. Strict, so safe.

## Workflow observations

- My first run of the scripts removed the working directory under them; the tool itself was not at fault. All results above come from the corrected run.
