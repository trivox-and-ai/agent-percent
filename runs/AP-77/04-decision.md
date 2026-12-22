---
ticket: AP-77
stage: decision
role: decider
result: approved-with-conditions
commit: 69ce624378b20941ae5336943867ee69beaa0f4f
model: opus
tokens_out: total 103625
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Option **(b), split in two**. The exporter writes `dev-state.json` into its own markers folder, not into the show's
results, and the page reads `/dev-state` from there. That change restarts the page, so it goes into a new Task that
merges **before** AP-77, while no exporter runs yet. AP-77 keeps its title, "restarts nothing", and all four items. No
check is loosened. The read and write paths change, so both tickets need a new compliance look at the plan.

## What was done

Read `.claude/rules/RULES.md`, `docs/workflow.md` ("The decider", the escalation table), the first paragraph of
`.claude/skills/finish/SKILL.md`, the ticket, `runs/AP-47/01-plan.md`, `runs/AP-47/03-plan-decision.md`, and
`runs/AP-77/01` to `03`. In the code: `tools/devstate.py` (`marker_folder`, `publish`, `export`, `RESULTS`, `NAME`,
`TEMPORARY`), `services/web/live/serve.py` (`dev_state`, the `/dev-state` handler), `infra/prod-server/results-check`
(the docstring, `SKIPPED_*`, `skipped`), and in `infra/prod-server/deploy` the checkout guard, `NOTHING`, `changed()`,
`render()`, the skip lists and the `results-check` call. Also `infra/prod-server/test_deploy_live.py` (step 3b, the
records it reads), the page unit, `.gitignore`, `services/web/README.md`, and `.claude/hooks/*.py`.

### The proposal and the options

The builder's finding is correct. The exporter rewrites `services/runner/results/dev-state.json` every 20 s, and
`results-check` compares every file at the top of the results folder except the six that the show rewrites. So once
the timer is on, every deploy that restarts the show or the page would record `results_check: failed`.

- **(a) Add `dev-state.json` and `.dev-state.json.devstate-*` to the skip lists.** Rejected. This loosens a check
  (RULES §4, `docs/workflow.md`: only the admin dialogue may), so it would have to wait for the maintainer. It also
  answers the wrong question. The skip list is for "what a running show rewrites". This file is not a show result. It
  is the development system's state, written by a different program on a different schedule. Putting it in the
  results folder was the mistake.
- **(c1) The deploy stops the exporter's timer around the snapshot and the comparison.** Rejected. It couples the
  deploy to one unit and adds a stop and a start inside the restart path. It would also have to handle a timer that a
  person turned off, which `settle_units` already handles on its own. If any step fails, the result is a stopped
  exporter or a false `failed`.
- **(c2) Write into a new folder of the checkout outside `results/`.** Rejected. The checkout guard
  (`git status --porcelain`, `deploy` line 488) refuses a deploy over an untracked file. The new folder would need a
  new `.gitignore` entry, which widens what that guard passes over. It would also keep a live data file inside the
  show's code checkout.
- **(b) The exporter's own markers folder.** Chosen. `marker_folder()` already exists: by default it is the user's
  state folder, `agent-percent-dev`, and a test copy gets its own through `AGENT_PERCENT_DEV_STATE` (AP-77's C2). The
  folder already holds the exporter's lock, so its data file belongs beside it. `results-check` keeps checking
  everything it checks today, so nothing is loosened. The page and the live exporter run as the same user under the
  same user manager, so with no setting both resolve the same default folder. A test copy is kept apart by the same
  variable on both units.

### Why a split, and the order

`changed()` puts `services/web/...` in group `page`. A change to `serve.py` therefore restarts the page and fails
AP-77's item 2 ("this change's own list of changed paths gives `nothing`"). That item, and ruling B's bounded risk,
are binding (`runs/AP-47/03-plan-decision.md`, question 1). So the move goes into a ticket of its own:

1. **The move Task** (new key) changes `tools/devstate.py` and `services/web/live/serve.py`. Its deploy is group
   `page`. `results-check` runs at that deploy while no exporter runs, so the deploy itself shows the check passing
   over the new layout.
2. **AP-77** merges `main` once the move Task is in. It keeps only `deploy`, its tests, the live suite and the
   documents, so its group stays `nothing`.
3. **AP-47** measures, as before.

In the reverse order, every page or show deploy between the two merges would record a false `failed`. That is the
masking AP-79 warns about.

## Conditions

Role marks as in `runs/AP-47/03-plan-decision.md`: P is the pm, C the coordinator, B the build, and T/R the step-2
tester and reviewer.

1. **(P) File the move Task** with `python3 tools/board.py new`: type Task, P1, EPIC-03, source `agent:decider`.
   Title: `The development state is written beside the exporter's markers, not in the show's results`. Set AP-77's
   `blocked_by` to the new key. The Definition of Done, word for word:
   - [ ] `tools/devstate.py export` writes `dev-state.json` and its temporary files into its markers folder
         (`marker_folder()`) and creates, changes or removes nothing under `services/runner/results/`. It still reads
         `story.jsonl` there. A test shows that `results-check`, run on a copy of a results folder taken before an
         export and on the folder after it, exits 0. Seen to fail with the exporter writing into the results folder,
         which must give exit 1.
   - [ ] The page's `/dev-state` reads `dev-state.json` from the folder named by `AGENT_PERCENT_DEV_STATE`, or else
         from the same default folder as `marker_folder()`, with the same safeguards as today (`O_NOFOLLOW`, regular
         file, size cap). A test shows that a `dev-state.json` left in the results folder is not served. Seen to fail
         with the page reading the results folder.
   - [ ] A test shows that, for the same environment (`AGENT_PERCENT_DEV_STATE` set; unset with `XDG_STATE_HOME`
         set; both unset), the page and the exporter name the same file. Seen to fail with a different folder name in
         the page.
   - [ ] The export's clean-up of leftover temporary files removes only names that start with `.dev-state.json.devstate-`.
         A marker file and `export.lock` in the same folder survive an export. Seen to fail with a clean-up that
         matches every name in the folder.
   - [ ] `tools/devstate.py`'s docstring, `tools/README.md`, `docs/monitoring.md`, `infra/prod-server/README.md` and
         `services/web/README.md` name the markers folder as the place of the file. None of them says that the file
         is in the results folder.
2. **(C) The move Task's merge is a heavy step (a page deploy).** Place it as H0 is placed: right after a thinking run
   ends. Before the next run, read the deploy record read-only: group `page`, `results_check` `ok`. If it says
   `failed`, that is the AP-79 question, and AP-77 does not merge until it is answered. The live results folder is not
   cleaned. A `dev-state.json` already there never changes again, so it passes the comparison, and deleting it is not
   this Task's job.
3. **(B, AP-77) The amended build, after `main` is merged in:**
   - `render()` gives the page unit the same `AGENT_PERCENT_DEV_STATE` line as the exporter, for test settings only
     (the unit text that runs `serve.py`). A live render carries none. This stays in `deploy`, so the group stays
     `nothing`.
   - Step 3b of `test_deploy_live.py` checks `<test state>/dev/dev-state.json` instead of the test checkout's results,
     and checks that the test results hold no `dev-state.json`.
   - The step-3b stop of the test timer is removed. The deploys of steps 5 and 6 then run with the test exporter
     writing, and the suite asserts `results_check` `ok` on both records. If the suite's base run does not give `ok`
     there for some other reason, the build shows this from an earlier suite output and asserts `!= "failed"`
     instead, giving the reason.
   - The four documents of item 4 drop "writes `services/runner/results/dev-state.json`".
4. **(P) AP-77 gets a fifth item, a tightening:** `- [ ] The live deploy suite runs its show and page deploys with
   the test exporter's timer on, and each records results_check ok; the test exporter writes nothing under the test
   checkout's results. An offline test asserts that render() gives the test page unit and the test exporter the same
   markers folder, seen to fail with the line missing from the page unit.`
5. **(compliance) A new look at the plan for both tickets** before either build continues. The exporter's write path
   and the page's read path change. The page now reads a file from a folder that also holds the development
   sessions' markers. AP-77's look goes to `runs/AP-77/05-compliance-plan.md`. The move Task goes through its own test
   intent, plan and compliance stages, because a decider-filed Task gets no skip.
6. **Changes to `runs/AP-47/03-plan-decision.md`:**
   - **Condition 1:** add "AP-77 is blocked by the move Task", and item 5 above. The parts of the AP-47 plan that put
     the file in the results folder no longer bind.
   - **Condition 2:** the drop-in holds the three settings named there and **never** `AGENT_PERCENT_DEV_STATE`.
     Otherwise the live exporter and the live page would name different folders.
   - **Condition 4 (H0, AP-77):** unchanged, plus the ruling in condition 2 above for the move Task's merge.
   - **Condition 8:** the instruments must also not differ in `dev_state` and the `/dev-state` handler of
     `services/web/live/serve.py`. AP-47 measures only after both tickets have merged.
   - **Condition 9 (H1):** the suite's output also shows the two `results_check ok` lines.
   - **Conditions 3, 5, 6, 7, 10 and 11:** unchanged.

## Tests that must be seen to fail

Each test is a named broken version in a committed `seen_to_fail` script (exact text, asserted once, `python3 -B`, base
ref `base`).

| Ticket | Broken version | Must fail |
|---|---|---|
| move | `publish` writes into the results folder | the export leaves the results unchanged; `results-check` before and after exits 0 |
| move | the page reads `results/dev-state.json` | a file left in the results folder is not served; the page serves the markers folder's file |
| move | the page's default folder name differs (for example `agent-percent-devstate`) | the page and the exporter name the same file, for each of the three environments |
| move | the page ignores `AGENT_PERCENT_DEV_STATE` | the same case, with the variable set |
| move | the leftover sweep matches every name in the folder | a marker and `export.lock` survive an export |
| move | the page opens the file without `O_NOFOLLOW` | the existing link case of `dev_state` still fails (stays in the suite) |
| AP-77 | the page unit has no test markers line | render gives the test page and the test exporter the same folder |
| AP-77 | the page unit has a markers line in a live render | the same test, live half |
| AP-77 | a change to `serve.py` added to AP-77's own paths | the existing own-paths case gives `page`, not `nothing` |

The live assertion of condition 3 (steps 5 and 6, `results_check ok` with the exporter writing) is seen to fail
offline through the first row. A live run of the broken version would need a second heavy turn, so it is not required.
The record says that the live assertion was not seen to fail live.

## Evidence

- `results-check` lines 32 to 34: `SKIPPED_TOP_FILES` holds the five show files, and `SKIPPED_TOP_FOLDERS` holds `in`.
  The docstring says these are "what a running show rewrites at once at the top of the folder". `dev-state.json` is
  not in the list.
- `tools/devstate.py` line 47 (`RESULTS`) and lines 627 to 648 (`publish` writes `results / NAME` through
  `TEMPORARY`). Lines 256 to 260: `marker_folder()` is `AGENT_PERCENT_DEV_STATE`, or else the user's state folder
  plus `agent-percent-dev`. Line 651: `export` takes its lock in that folder.
- `services/web/live/serve.py` lines 22 and 236: `/dev-state` reads `self.results / "dev-state.json"`.
- `infra/prod-server/deploy`:
  - line 108: `NOTHING` holds `tools/` and `infra/prod-server/`;
  - line 563: `services/web/` gives `page`;
  - line 488: the refusal of a checkout with local changes;
  - lines 590 and 591: the test markers line, today for the exporter's unit only;
  - line 1200: `results-check` runs only when the group is not `nothing`.
- `.gitignore` line 35 ignores `services/runner/results*/` only.
- `infra/prod-server/test_deploy_live.py` line 333 checks the results folder. Lines 351 to 374 read each deploy's
  record, so step 5 and step 6 can assert `results_check`.
- `python3 tools/check_private.py files`: exit 0, with its warning that the private list is empty. This record names
  no path, user or host of the server.

## Commands set here, checked against `.claude/hooks/`

- `private_data.py`:
  - `python3 tools/board.py new`, `python3 -B <test file>` and the read-only `systemctl --user list-timers` and
    `list-unit-files 'agent-percent-t24-*'` are not `gh` commands.
  - None of them names the private list's folder, `.config/gh`, `hosts.yml` or `XDG_CONFIG_HOME`.
  - None of them has a `~` or `$HOME` followed by a wildcard. The markers folder is never typed as a home path with a
    wildcard.
  - No git command is set beyond `finish`'s own.
- `show_checkout.py`: nothing here edits the show's checkout. The move Task's live effect comes only through the
  rolling deploy.
- `merge_email.py`: no merge command beyond `finish` step 6.
- `usage_guard.py`: judges usage, not commands.

## Checked against the finish skill's first paragraph

- **Every item has a check before its own ticket's merge.** For the move Task: offline tests and its deploy record,
  read after the merge as placement evidence, not as an item. For AP-77: offline tests and H1.
- **Broken versions:** one row per case, above. No group row.
- **Nothing is denied by a list of bad names.** The exporter's clean-up allows exactly one prefix.

## What would make me revisit

- The page and the exporter cannot share a folder (a sandbox setting on the page unit, or a different user for the
  page after AP-23). The file would then need a folder both may reach, by an ADR.
- The move Task's deploy records `results_check: failed`. That means a loss of a different cause, which is AP-79's
  question.
- AP-74 merges first and derives the suite's roles from `UNIT_FILES`. Condition 3's render test then checks that
  derivation.

## Decisions and open points

- Decided: (b), split into the move Task and then AP-77, then AP-47. The skip list stays as it is, and nothing goes to
  the maintainer.
- Open for the pm: the new key, AP-77's `blocked_by` and its fifth item, and the changes to the AP-47 conditions in
  condition 6.
- AP-77's existing commits stay. Only the parts named in condition 3 change after `main` is merged.

## Workflow observations

- The plan of AP-25 put a non-show file into the show's results folder, and no stage compared that with the rule of
  `results-check`. A plan that writes under `services/runner/results/` could be required to name how `results-check`
  treats the file.
- This was the second time that `changed()`'s group decided a ticket's shape (after AP-47's split). A plan that
  touches `services/` could state its group in its first paragraph.
