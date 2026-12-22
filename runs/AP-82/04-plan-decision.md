---
ticket: AP-82
stage: plan-decision
role: decider
result: approved-with-conditions
commit:
model: opus
tokens_out: total 123537
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Approved with conditions. The move, the copied folder rule held by a three-environment test, the narrowed sweep, the
marker skip and the deferred unit comment are sound. One gap is binding: after the move, `devstate.py begin` and `end`
(which today also export) would write the live page's file from whatever checkout a session runs, a branch included.
They must only mark. Further conditions fix the test environment, the tester's commands and the merge's health check.

## What was done

Read `.claude/rules/RULES.md`, `CLAUDE.md`, `docs/workflow.md` (stage 6, "The decider", escalation),
`.claude/skills/finish/SKILL.md` (read in full), the ticket `board/backlog/003-AP-82.md`, `AP-77-decision.md` (the copy at
the top of the clone; not part of the change), `runs/AP-82/01-test-intent.md`, `02-plan.md`, `03-compliance-plan.md`,
`docs/templates/run-record.md`. In the code: `tools/devstate.py` (docstring, `RESULTS`, `NAME`, `TEMPORARY`,
`marker_folder`, `markers`, `publish`, `export`, `begin`, `end`, `main`), `services/web/live/serve.py` (`RESULTS`,
`dev_state`, `Page.do_GET`), `infra/prod-server/results-check` (docstring, skip lists, `skipped`),
`infra/prod-server/deploy` (`NOT_YET_INSTALLED`, `NOTHING`, `SETTINGS_KEYS`, `changed()`, `record()`, the
`results-check` call), `infra/prod-server/agent-percent-devstate.service`, `tools/tests/test_devstate.py` (`World`, the
`main` and out-of-git cases), `services/runner/test_show.py` (`written`, the `begin` cases), `tools/README.md`, and
`.claude/hooks/private_data.py`, `show_checkout.py`, `merge_email.py`, `usage_guard.py` (by name and docstring), and
`.claude/agents/tester.md`. Nothing was built, run against the server, committed or pushed.

### Options considered

1. **Approve as written.** Rejected: the plan names `export` as the only writer of the moved file, but `main` runs
   `export()` after every successful `begin` and `end` (`tools/devstate.py`, end of `main`). See finding 1.
2. **Send back.** Rejected: the gap is one code path with a clear fix and a clear seen-to-fail case; the rest of the
   plan stands. A send-back would cost a full plan round for a line.
3. **Approve with conditions.** Chosen.

### Findings

1. **`begin` and `end` become live writers (binding).** Today a session's `python3 tools/devstate.py begin ...` exports
   into `services/runner/results/` of the checkout it runs from (the development repository or a clone), which no
   page serves. The docstring states the rule this keeps: the exporter runs from the show's checkout of `main`, "never
   in the development repository, which may stand on a branch nobody has reviewed". After the move, the same call
   writes `dev-state.json` into the default markers folder, which is exactly the file the live page will serve (the
   sessions and the page run as the same user; `session()` relies on that). So: (a) a branch's unreviewed filter would
   publish directly; (b) before AP-77 the page would show exports that AP-77's ordering assumed do not exist ("while no
   exporter runs yet" would be false from the merge on); (c) after AP-77 the file would alternate between the timer's
   export (the show's story and monitor) and a session's export (the session checkout's story, normally none), so the
   operational line would flicker. Condition 1 removes the immediate export: the file is then written only by
   `export`, run by AP-77's unit from the show's checkout. The cost is a delay of up to 20 s on the page, once AP-77
   is in.
2. **Copy, not import, of the folder rule.** Accepted. An import would load `check_private` and a `sys.path` change
   into the page process and make item 3's test true by construction. The copy is guarded by item 3 with three seen
   to fail versions (5, 6, 7), one per branch of the rule, and the edge cases (empty variable, empty `XDG_STATE_HOME`,
   relative value) are compared on both sides. That is the right guard for a duplicate.
3. **The unit comment and `test_show.py` left unchanged.** Honest, and recorded, on two terms. `changed()` gives
   `units` and `show` for any `.service` name under `infra/prod-server/`, installed or not, and `show` for any path
   under `services/runner/`, so either edit would restart the show and break the page-only shape AP-77's decision
   requires. `test_show.py`'s `publish(found, world.results, ...)` stays valid because the second parameter becomes
   "the folder written into"; it writes into a temporary test world, so nothing claims the show writes there. The
   stale sentence is in the unit's comment ("the file it writes and the monitor code it reads are found beside the
   script"); its first half becomes false. Condition 4 makes the `STATUS.md` entry concrete enough to be found.
4. **A stale `dev-state.json` in the live results folder.** Never served after the change: the page serves only named
   files from `results` (`level.json`, `story.jsonl`, `live.jpg`, `deploys.json`) and `/dev-state` reads the markers
   folder (item 2's test, seen to fail with version 3). Harmless to `results-check`: a file that no longer changes is
   equal in the snapshot and after it. A rollback to the previous commit would read it again, which is today's
   behaviour and shows no private value (the file was filtered when written). Removing it is not needed and would be a
   write in the show's checkout; the plan rightly does not.
5. **Tests and the real markers folder.** After the move, the user's default markers folder holds the live file. A
   test that calls `export` or `main` without `marks=` and without the variable would overwrite it. `World` always
   passes `marks=`, and item 3 patches `HOME` with `clear=True`, but nothing stops a future case. Condition 2.
6. **The tester's environment.** The test intent's cross-cutting rule asks for `HOME` pointed at a scratch folder.
   `private_data.py` denies any shell command that holds `HOME=` (`GIT_SETTINGS`). The tests must set `HOME` themselves;
   the shell sets only `AGENT_PERCENT_DEV_STATE`. Condition 3.
7. **Step 1 of `finish` finds more test files than the plan names.** `git grep -l -F` on the changed base names finds,
   besides the plan's four: `tools/tests/test_check_ci_tests.py`, `test_board.py`, `test_check_private.py`,
   `infra/prod-server/test_board_lag.py`, `test_deploy.py`, `test_deploy_live.py`, `test_show_checkout.py`,
   `test_cv_live.py`, `infra/worker/test_pool.py`. All are light: `test_deploy_live.py` does nothing without
   `AGENT_PERCENT_LIVE=t24` (its docstring and line 524), `test_cv_live.py` uses temporary folders and a server of its
   own on a free port, `test_show.py` stubs `docker` and needs only `node`.
8. **The merge.** `changed()` on the plan's paths gives `page` (`services/web/` changes; `tools/`, `docs/`,
   `infra/prod-server/README.md`, `STATUS.md` are in `NOTHING`; no `.service`; nothing under `services/runner/`), so
   the show is not restarted. `results-check` runs because the group is not `nothing`. The plan names the reading of
   the deploy record but no command; condition 5 sets one.

### Checked against the first paragraph of the finish skill

- Each Definition-of-Done item has an offline check the tester runs in its own clone; none needs the live user manager
  or the heavy slot. The live `results_check ok` is placement evidence of the merge, not an item: the ticket's items
  are all offline, and the live proof with an exporter writing is AP-77's fifth item word for word (AP-77 decision,
  condition 4).
- One broken version per case (ten, plus version 11 of condition 1), no group row; applied by one committed script,
  exact text asserted once, `python3 -B`, `PYTHONDONTWRITEBYTECODE=1`, base ref `base`.
- The sweep allows one prefix; the marker skip names the exporter's own two forms. Allow-known-good, as required.
- Limits: the 64 KB cap on both sides, `LEFTOVERS_MOST` and `MARKERS_MOST` (the skip comes before the count) are fed.
- Files read: `dev-state.json` (page) and the markers folder (exporter) are fed undecodable bytes, other shapes, a
  folder, a FIFO and links.
- No figure the pass rests on is an estimate. No command changes the running server; the merge's deploy is the timer's.

## Conditions

Role marks: B the build, T the step-2 tester, C the coordinator.

1. **(B) `begin` and `end` only mark.** In `main`, a successful `begin` or `end` returns 0 without calling `export()`.
   The docstring's line "`begin` and `end` also export at once" and the `tools/README.md` paragraph say that only
   `export` writes the file, and that the page shows a mark at the next export. A new case runs `devstate.main` with
   `["begin", "AP-900", "build", "developer"]` and then `["end", "AP-900", "build"]`, with `AGENT_PERCENT_DEV_STATE` set to
   a temporary folder: exit 0, the marker appears and goes, and the folder never holds `dev-state.json` or a
   `TEMPORARY` name; the results folder is not touched. Broken version 11: `main` keeps the export after `begin`; the
   case must fail. The build record names this for the second compliance look, as a change to who writes the public
   file.
2. **(B) No test reaches the user's markers folder.** `tools/tests/test_devstate.py` sets `AGENT_PERCENT_DEV_STATE` to a
   temporary folder for the whole module (module set-up with its clean-up), and one case asserts that
   `devstate.marker_folder()` lies inside that folder while the suite runs. Item 3's cases keep their own
   `mock.patch.dict(..., clear=True)` with `HOME` set to a temporary folder.
3. **(T) Commands, one at a time, each alone, never with `HOME=` on the line** (`private_data.py` denies it; the tests
   set `HOME` themselves). From the clone's top folder, with `<scratch>` written as a literal path of a new empty folder
   outside the clone:
   - `AGENT_PERCENT_DEV_STATE=<scratch> PYTHONDONTWRITEBYTECODE=1 python3 -B tools/tests/test_devstate.py`
   - `PYTHONDONTWRITEBYTECODE=1 python3 -B tools/tests/seen_to_fail_devstate_place.py`
   - `AGENT_PERCENT_DEV_STATE=<scratch> PYTHONDONTWRITEBYTECODE=1 python3 -B services/runner/test_show.py`
   - `PYTHONDONTWRITEBYTECODE=1 python3 -B infra/prod-server/test_checks.py`
   - and each other file of finding 7, the same way; `test_deploy_live.py` without `AGENT_PERCENT_LIVE` (it must report
     that it did nothing), never with it.

   None is a `gh` command, none names the private list's folder, `.config`, `hosts.yml` or `XDG_CONFIG_HOME`, none has
   `~` or `$HOME` followed by a wildcard, none edits the show's checkout. The tester's own rule (`tester.md` step 3)
   already asks for the variable set to a scratch folder.
4. **(B) The deferral in `STATUS.md`** names the file `infra/prod-server/agent-percent-devstate.service`, quotes the
   half sentence that is now false, says it waits for the next ticket whose deploy restarts the show anyway, and names
   `services/runner/test_show.py`'s `written()` as a test-only caller of `publish` with an explicit folder. `publish`'s
   docstring says its second parameter is the folder it writes into.
5. **(C) The merge and its health check.** The merge is a heavy step: merge right after a thinking run of the live show
   ends (the story's last event is a `rest`), hold the heavy slot, and start no thinking run until the record below is
   read. After the deploy timer has run (it looks every five minutes), run alone, read-only:

       python3 -c "import json,os; r=json.load(open(os.path.expanduser('~/show/agent-percent/services/runner/results/deploys.json')))[-1]; print(r['target'], r['result'], r['group'], r['restarted'], r['health'], r['checks']['results_check'])"

   Expected: `target` is the merge commit, `result` `deployed`, `group` `page`, `restarted` `['page']`, every health
   part `pass` or `skip`, `results_check` `ok`. Until the target is the merge commit, wait and read again; do not
   start the deploy by hand. `results_check` `failed` is the AP-79 question and AP-77 does not merge until it is
   answered; `rolled-back` is the deploy's alarm and the ticket is reopened as `finish` says. The record of this read
   goes into the close or a note of AP-82's kitchen. The command names only public fields of a public file; it was
   checked against `private_data.py` (no `gh`, no `.config`, `~/show/` is not followed by a wildcard) and
   `show_checkout.py` (it denies edits only).
6. **(B) Nothing else under `services/` or any `.service`/`.timer` changes**, so the group stays `page`. The build
   record shows `changed()`'s answer on the branch's own path list (the existing own-paths case of
   `infra/prod-server/test_deploy.py`, or a one-off call in the clone).

## Heavy slot

No build or test step needs it. Only the merge (condition 5) is placed as a heavy step, from the merge until the
deploy record is read.

## Evidence

- `tools/devstate.py` `main`: after a successful `begin` or `end` it falls through to `export()`; line 8 of the
  docstring says so. `export(results=RESULTS)` defaults to the checkout the script runs from.
- `tools/devstate.py` `markers()` lists every `*.json` in the folder (so `dev-state.json` would be read as a marker
  without the plan's skip).
- `services/web/live/serve.py` `Page.do_GET`: `results` is read only for `level.json`, `story.jsonl`, `live.jpg`,
  `deploys.json` and today's `dev-state.json`.
- `infra/prod-server/deploy`: `NOTHING` holds `tools/`, `docs/`, `infra/prod-server/`; `changed()` puts any
  `infra/prod-server/*.service` in `units` and `show`; `record()` writes `results/deploys.json` with `target`, `result`,
  `group`, `restarted`, `health`, `checks.results_check`.
- `.claude/hooks/private_data.py` `GIT_SETTINGS` matches `HOME=` in any shell command.
- `git grep -l -F -e devstate.py -- '*test_*.py'` (and the same for `serve.py`, `README.md`, `STATUS.md`): the files of
  finding 7.
- `python3 tools/check_private.py files` (it takes no path; it scans the clone, this record included): exit 0, with
  its warning that the private list is missing or empty here. The record names no path of this user's home beyond the
  default show checkout's `~/show/agent-percent`, which the hooks already name, and no host, address or user.

## What would make me revisit

- The page and the exporter cannot share the folder (a sandbox setting on the page unit, or the page under another
  user after AP-23): the file would then need a place both may reach, by an ADR.
- Someone needs a mark on the page faster than the timer's 20 s: then an immediate export must run the show
  checkout's script, never the session's, and that is a ticket of its own.
- The deploy record of this merge says `results_check` `failed` or the deploy rolls back.
- A test or tool is found that writes into the user's markers folder without the variable.

## Decisions and open points

- Decided: approved with conditions 1 to 6. Nothing loosens a check; nothing goes to the maintainer.
- Condition 1 changes behaviour the plan did not name, within the ticket's aim (the file is written only by the
  exporter run from the show's checkout). It is not a change of the Definition of Done, so no new plan round; the
  second compliance look sees it in the build record.

## Workflow observations

- The plan listed the writers of the file from `export`'s signature and missed the command path that calls it. A plan
  that moves where a file is written could be asked to list every caller of the writer (`grep` the function and the
  command), not only the function.
- The test intent set an environment (`HOME=`) that a hook denies on the command line; a test intent's command rules
  could be checked against `.claude/hooks/` as the decider's are.
