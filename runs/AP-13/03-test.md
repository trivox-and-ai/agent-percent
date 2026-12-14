---
ticket: AP-13
stage: test
role: tester
result: fail
commit: c0e54c0e7f9c13caa65078ef6780095579e99e01
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 73857
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Fail. One case showed wrong behaviour in the "nothing but records changed" check: a new code file whose name only
begins with a record name (`STATUS.md.py`) is treated as a record, and `move done` accepts it. Everything else held:
every refusal listed in the ticket fired, and the happy path closed and passed `ready`.

## What was done

Cases were written from the Definition of Done before running. Each ran in a throwaway clone of the repository at the
tested commit, with a ticket AP-13 whose items were ticked and with fabricated review, test and retro records. Nothing
in the real board was changed and nothing was pushed. `setup` below means: reset the clone to the tested commit, tick
all items, write a `merge` review, a `pass` test and a settled retro that name the tested commit, and commit them.

## Evidence

| # | Case (after setup unless stated) | Expected | Happened |
|---|---|---|---|
| 1 | Happy path: `move AP-13 done` | moved | moved |
| 2 | Commit, then `ready AP-13` | ready, names HEAD | `ready to merge at <HEAD>` |
| 3 | Run `ready` again, then `move done` again | `ready` repeatable; second move refused | ready again; `already in done` |
| 4 | Review result `change` | refused | refused: result is change, not merge |
| 5 | Review result `park` | refused | refused |
| 6 | Test result `fail` | refused | refused: result is fail, not pass |
| 7 | Test `result:` empty | refused | refused: result is empty |
| 8 | Test result `Pass` (capital) | refused | refused |
| 9 | Review record missing | refused | refused: no review record |
| 10 | Test record missing | refused | refused: no test record |
| 11 | Older review `merge`, newer `04-review` `change` | latest wins, refused | refused |
| 12 | Older `change`, newer `merge` | accepted | accepted |
| 13 | `09-review` merge and `10-review` change | numeric order, refused | refused (names 10) |
| 14 | Edit `tools/board.py`, uncommitted | refused naming the file | refused |
| 15 | New untracked `tools/new.py` | refused | refused |
| 16 | Same edit staged | refused | refused |
| 17 | Same edit committed after the record commit | refused | refused |
| 18 | Delete `docs/workflow.md` | refused | refused |
| 19 | Rename `docs/workflow.md` to `docs/w2.md`, committed | refused | refused, names both |
| 20 | New `.github/workflows/ci.yml` | refused | refused |
| 21 | New file with spaces, quotes, accent in name | refused | refused, name shown intact |
| 22 | New file with a newline in its name | refused | refused (name printed over two lines) |
| 23 | Edit only `STATUS.md`, `CHANGELOG.md`, `runs/AP-13/retro.md`, `admin/sessions/*`, `docs/decisions/README.md` | accepted as records | accepted |
| 24 | New file under gitignored `credentials/` | ignored | accepted (ignored by git) |
| 25 | **New file `STATUS.md.py` in the root** | refused: it is code, not a record | **accepted: `moved: in-review -> done`** |
| 26 | New script `runs/AP-13/evil.py` | refused, or a stated limit | accepted (everything under `runs/` counts as a record; see Decisions) |
| 27 | `commit:` is a short hash | refused | refused: needs the full hash |
| 28 | `commit:` is 40 `a`s | refused | refused: names no known commit |
| 29 | `commit:` line missing | refused | refused |
| 30 | `commit:` upper-case full hash | refused | refused |
| 31 | `commit:` is `--output=/tmp/x` | refused, no file written | refused, no file written |
| 32 | `commit:` is a commit from before the build | refused (code differs) | refused, lists three changed files |
| 33 | Review at a later commit than the test, code changed between | refused | refused, names the test record |
| 34 | Test record without frontmatter | one-line refusal | refused: no frontmatter |
| 35 | Test record is random bytes | one-line refusal | refused: not UTF-8 text |
| 36 | Test record is an empty file | one-line refusal | refused: no frontmatter |
| 37 | Test record with a 20 MB body | no hang, no crash | accepted in about a second |
| 38 | `result: "pass"` quoted | accepted | accepted |
| 39 | `result: pass # fail` | comment ignored, accepted | accepted |
| 40 | Test record with CRLF line endings | accepted | accepted |
| 41 | No `retro.md` | refused | refused |
| 42 | Retro `result: fail` | refused | refused |
| 43 | Retro row with empty Outcome | refused naming the row | refused: proposal 1 has no outcome |
| 44 | One Definition-of-Done item unticked | refused naming it | refused |
| 45 | `ready` while the ticket is in-review | refused | refused: not in done |
| 46 | `ready AP-99`, `ready ../x`, `ready ""` | refused | refused: no such ticket (three times) |
| 47 | Closed, then code committed after the review, `ready` | refused | refused, names the file |
| 48 | Closed and committed, then a stray untracked file, `ready` | refused | refused: uncommitted changes |
| 49 | `ready AP-11` (closed earlier, its review has no `commit:`) | refused with a reason | refused: names no known commit |
| 50 | `move` to `todo` and back to `in-review` | not affected by the new checks | moved both ways |
| 51 | Existing suite in the clone (`python3 -m unittest discover -s tools/tests`) | pass | 22 tests OK |
| 52 | `board.py validate` | valid | `board is valid: 13 tickets` |
| 53 | Mutation: `move` skips `check_records` | the suite fails | fails (11) |
| 54 | Mutation: `ready` skips `check_records` | suite fails | fails (1) |
| 55 | Mutation: oldest record used instead of the latest | suite fails | fails (1) |
| 56 | Mutation: `changed_since` returns nothing | suite fails | fails (3) |
| 57 | Mutation: diff against HEAD instead of the recorded commit | suite fails | fails (5) |
| 58 | Mutation: result not compared | suite fails | fails (1) |
| 59 | Mutation: test record not required | suite fails | fails (5) |
| 60 | Mutation: `ready` ignores a dirty tree | suite fails | fails (1) |
| 61 | Mutation: `tools/` added to the record prefixes | suite fails | **still passes (22 OK)**; case 14 shows the real behaviour is correct, but no test pins that code under `tools/` is refused |
| 62 | `runs/AP-13/evidence/tests-before.txt` and `tests-after.txt` | before: failing, after: passing | before: 7 failures of 21; after: 22 OK |
| 63 | by reading: `.claude/agents/tester.md` is a fresh-context agent that writes its own cases and records pass or fail | present | present, `result: pass` or `fail` required |
| 64 | by reading: `finish` skill runs reviewer and tester after a build and merges without asking when both agree and CI is green | present | steps 2 and 6 say so, with `ready` and `--match-head-commit`, no `--admin` |
| 65 | by reading: what still goes to the maintainer is written down | present | `docs/decisions/2026-12-14-merge-without-asking.md` lists it |

Cases run: 65 (rows 1 to 65). Failed: 1 (row 25). Not run: none. By reading: rows 63 to 65.

An earlier setup script of mine ran in the wrong directory for one step and committed a fake record set to the real
checkout. I reset that branch to the tested commit and removed the stray file; the checkout was clean at the tested
commit afterwards, and the only difference now is this record.

## Decisions and open points

- **Failure (row 25).** `RECORDS` in `tools/board.py` is matched with `startswith`, so `STATUS.md.py`,
  `CHANGELOG.md.sh` or `STATUS.md/anything` count as records. Matching the exact names `STATUS.md` and
  `CHANGELOG.md` and the directories with a trailing slash would close it. Definition-of-Done item 4 ("anything but
  records changed") does not hold for this input.
- **Limit, not counted as a failure (row 26).** Everything under `runs/`, `admin/`, `docs/decisions/` and `board/`
  counts as a record whatever its type, so an executable file there passes. Whether that is acceptable is a decision
  for the decider.
- **Test gap (row 61).** No test shows that a change under `tools/` is refused, so widening the record list to
  `tools/` goes unnoticed by the suite.
- Item 7 and item 2 were checked by reading only. That CI is green is enforced by GitHub, not by `ready`; not tested.

## Workflow observations

- The tester was told to work in the checkout but change nothing there; a throwaway clone is the only safe place for
  cases that move tickets, and the setup script must stop when its `cd` fails.
