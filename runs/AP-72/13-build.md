---
ticket: AP-72
stage: build
role: developer
result: done
commit: 25cb24313b1217bc60ddaf1b1ca1fa922d1c0609
model: opus
tokens_out: total 0 (written by the coordinator; the pm passes are counted in runs/AP-86/)
started: 2026-12-23
ended: 2026-12-23
---

## Summary

The admin dialogue of 2026-12-23, applied on the branch `agent/admin-push-failures` from `main` at 883d0c3. It holds
three answers from the maintainer and the tickets they and a new idea produced. It is recorded under AP-72 because its
first answer settles AP-72's retro proposal 2. Two of the answers loosen a gate. The maintainer gave each one in the
dialogue (`RULES.md` §4), and each has a session record and a dated decision.

## What was done

| Commit | What | Source |
|---|---|---|
| 62b434c | finish step 1: a pre-push failure in a test of code the branch does not change lets the push go only behind an open Bug at P1 (or when the test also fails on `base` under the same load); AP-80 and AP-81 raised to P1; decision, session, request answered | maintainer, "1 - yes, but then the bug should be opened high prio" |
| 0c6c350 | worker jobs and the server's heavy slot are decided case by case in each plan decision; every retro reflects on worker use; `docs/workflow.md` and `.claude/agents/supervisor.md`; Task AP-85 (the pool follows the per-job choice); decision, session, request answered | maintainer, "3 - decide based on situation..." |
| abb1894 | Story AP-86, visitor counts kept on this server, written by the pm (`runs/AP-86/01-pm.md`); the request on what is collected | maintainer's idea |
| 378894d | visitors counted without an identifier; people told apart only after a consent dialog; decision, session, request answered | maintainer, "yes, deal with consent dialog" |
| 1e5b343 | AP-87 (the Lab's views as tabs) and AP-88 (a Visits tab), AP-86 carries the dialog, notes on AP-19, AP-31, AP-32 and the Lab epic (`runs/AP-86/02-pm.md`) | maintainer, metrics on the Lab screen |
| 25cb243 | the two pm records carry stage `product-review` | the pre-push run, below |

`board.py rank` was not run. The pm's intended places are in its records: AP-86 after AP-59 and AP-23, AP-87 directly
before AP-32, AP-88 right after AP-86.

## Pre-push run

One file at a time at `nice -n 10`, each started only when no other test file ran, beside the live show's thinking and
other agents. The load is the one-minute average at the start of each file.

| File | Load | Tests | Result |
|---|---|---|---|
| `tools/tests/test_devstate.py` | 3.66 | 92 | **2 failures**, then OK after 25cb243 |
| `tools/tests/test_board.py` | 4.66 | 42 | OK |
| `infra/worker/test_pool.py` | 4.65 | 178 | OK |
| `infra/prod-server/test_readme_commands.py` | 2.77 | 8 | OK |
| `tools/tests/test_check_private.py` | 3.03 | 159 | OK |
| `infra/prod-server/test_cv_live.py` | 4.48 | 35 | OK |
| `services/runner/test_show.py` | 4.77 | 352 | OK |
| `infra/prod-server/test_deploy.py` | 3.24 | 136 | OK |

The failures were this branch's own:
- `Item2RecordsAndScan.test_every_stage_of_the_run_records_is_accepted`: "Lists differ: ['pm'] != []".
- `Item2RecordsAndScan.test_every_stage_and_role_pair_of_the_records_is_marked_by_begin`: "Lists differ: ['pm by pm'] != []".

The two pm records said `stage: pm`, because the coordinator's prompt told the pm so. The project's name for that
stage is `product-review`. 25cb243 fixes both records, and `test_devstate.py` then passed (92 tests). The first three
files ran before 1e5b343 and 25cb243; those two commits change only board files and records, which the five later files
cover. `test_deploy_live.py` is heavy and runs in CI.

## Round 2 (coordinator)

Test 15 said `fail` on three surfaces: AP-86 allowed one stored "no" word against the consent decision, AP-88 asked for
different people over a week and a month that AP-86 cannot count, and the heavy-slot answer was missing from
`infra/worker/POOL.md`, AP-65, AP-85's list, `RULES.md` section 6, `docs/workflow.md` and `STATUS.md`. The kind of fault:
a decision written down but not propagated to every surface (`RULES.md` section 7). It was possible because the
coordinator wrote the decisions and checked only the files it had just touched. Members of the kind tried: every
surface that names the heavy slot (`grep -rn -i 'one heavy job'`) and every ticket that names the request; the visitor
decision against AP-86, AP-87 and AP-88. All are fixed in the commit after the test record; AP-86 now stores nothing for a
visitor who declines, so the dialog may be asked again on a later visit.

Pre-push for the fix, one file at a time at `nice -n 10`, beside a think run: `tools/tests/test_devstate.py` (load 3.95,
92 tests), `tools/tests/test_board.py` (4.15, 42), `infra/worker/test_pool.py` (3.04, 178), all OK.

## Round 3 (coordinator)

Compliance 16 said `block`: AP-86's fourth Definition-of-Done item still allowed a remembered "no". It is the same kind
of fault as round 2, a second time, so the way of working changes, not only the case: round 2 read the files it had
changed, and round 3 searched every term of the decision across `board/`, `docs/`, `admin/` and `STATUS.md`
(`grep -rn -i 'remembered\|day is folded'`), and that search now finds nothing. The item now says that nothing is left,
"not even a word that remembers "no"". It also says "once the day closes (also after a crash or a restart)" instead of
"once the day is folded" (compliance 16, note; compliance 14, note 1). The round 2 tester was stopped before it reported,
because its commit was already known to need a change.

## Round 4 (coordinator): what three rounds have in common

Test 15, compliance 16 and test 19 each found a place that the visitor decision should have changed and did not:
first the tickets, then one item of a ticket, then an older decision (`2026-12-15-cv-no-phone-no-images.md` item 5,
"No analytics"), `STATUS.md` and the page's own guards in `services/runner/test_show.py`. What they share: the visitor
decision changes a promise the page made in many places, and each round looked for the decision's words rather than for
the old promise. The design of the search changes: round 4 searched for the promise itself (`analytics`, `tracker`,
`cookie`, `localStorage`, `sessionStorage`, `sendBeacon`) across `docs/`, `services/`, `STATUS.md`, `README.md`,
`CLAUDE.md` and the rules. That search finds the old decision, the CV spec decision (it only defers analytics to the
private folder, which stays true), `test_show.py`, `seen_to_fail_page.py` and CLAUDE.md (the word "tracker" there means
STATUS.md).

- The new decision now says which part of item 5 it supersedes and which part stays: no cookie, no third party.
- What cannot be met on a documents branch moves to the ticket it belongs to. AP-86 gets an item that changes the page's
  guards in `test_show.py` to allow exactly the consented storage and events to this server, and still refuse a cookie,
  any other address and storage before consent, each change seen to fail.
- `STATUS.md` names the visitor counting, its decision and AP-86 to AP-88.

Test 19's notes are left to AP-86's plan: AP-88 hides small counts that the report does not, and "different people" is
defined per day only.

Pre-push for round 4, one file at a time at `nice -n 10`: `tools/tests/test_board.py` (load 3.91, 42 tests),
`tools/tests/test_devstate.py` (4.47, 92), `infra/worker/test_pool.py` (3.81, 178), all OK.
