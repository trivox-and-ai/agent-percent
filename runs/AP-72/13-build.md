---
ticket: AP-72
stage: build
role: developer
result: done
commit: 25cb2439ff0ed1fd5e1eb5ddafff3b9a2cbcd06d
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
