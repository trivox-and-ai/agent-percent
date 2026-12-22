---
ticket: AP-82
stage: plan
role: developer
result: done
commit: db69ce79fd89b872264b03fbdc105bb3e822c7a6
model: opus
tokens_out: total 112565
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The exporter writes `dev-state.json` and its temporaries into its markers folder, keeps reading `story.jsonl` from the
results folder, and stops counting its own file as a bad marker. The page finds the same folder by the same three-step
rule, read from its own environment at each request. Nothing under `services/runner/` changes, so the merge is one
`page` deploy, with no exporter running yet. Ten broken versions, one committed script.

## What was done

Read `.claude/rules/RULES.md`, `CLAUDE.md`, `docs/workflow.md` (stage 6 and the escalation table),
`.claude/skills/finish/SKILL.md` (read in full; its first paragraph is checked below), the ticket,
`runs/AP-77/04-decision.md`, `runs/AP-47/01-plan.md` and `runs/AP-47/03-plan-decision.md` (from the branch
`agent/AP-77-devstate-install`), and `runs/AP-82/01-test-intent.md` (in this worktree, not yet committed). In the code:
`tools/devstate.py` (docstring, `RESULTS`, `NAME`, `TEMPORARY`, `marker_folder`, `markers`, `operational`, `state`,
`publish`, `export`, `main`), `tools/tests/test_devstate.py` (`World`, `Item5NothingPrivate`, `Limits`, `Route`),
`services/web/live/serve.py` (`RESULTS`, `dev_state`, `Page.do_GET`, `main`), `services/runner/test_show.py` (`LabWork`,
the only class that calls the exporter: `devstate.publish(found, world.results, ...)`), `services/web/README.md`,
`infra/prod-server/results-check`, and in `infra/prod-server/deploy` the functions `changed()` and `render()` and the
constants `NOTHING` and `SETTINGS_KEYS`, plus the page, exporter and deploy units. Nothing was built or run.

### Changes

**`tools/devstate.py`**

- `publish(found, folder=None, check=None, now=None)`. The second parameter is the folder written into, and its default
  is `marker_folder()`. The temporary file, the rename and the leftover sweep all happen in that folder. The sweep stays
  `folder.glob(TEMPORARY + "*")`, capped at `LEFTOVERS_MOST`. It no longer runs `mkdir` on the results folder.
  `test_show.py` passes its results folder as the second positional argument and reads the file back from it. That
  still works unchanged, and it is a test-only use.
- `export(results=RESULTS, **given)` resolves the markers folder as it does today and then calls
  `publish(state(results=results, ...), folder, ...)`. It passes the markers folder, not `results`. `state` still reads
  `story.jsonl` from `results`.
- `markers()` skips the names `NAME` and `TEMPORARY*` before it counts or reads, because the folder now holds them too.
  Without the skip, every export would count its own previous file as a refused marker (`refused` +1 on the page). The
  temporaries do not end in `.json`, but the skip names them anyway, so the rule does not rest on a suffix.
- The docstring's `export` line and the paragraph "the file it writes and the monitor code it reads are found beside
  this file" change to: the file goes into the markers folder, and the story and the monitor code are read from the
  show's checkout.

**`services/web/live/serve.py`**

- A new `dev_state_folder()` uses the same rule as `marker_folder()`, copied rather than imported. Importing
  `tools/devstate.py` into the page would load `check_private` and the exporter's `sys.path` change into the page
  process, and it would make the item-3 test true by construction. The rule: `AGENT_PERCENT_DEV_STATE` when it is
  non-empty, else `XDG_STATE_HOME` when it is non-empty, else the home folder plus `.local/state`, and then
  `agent-percent-dev`. A comment names `tools/devstate.py`'s `marker_folder()` as its twin, and the item-3 test holds
  the two together.
- The `/dev-state` handler calls `dev_state(dev_state_folder() / "dev-state.json")` on each request. That costs two
  environment lookups and lets a test change the environment without reloading the module. `dev_state()` itself keeps
  `O_NOFOLLOW`, `O_NONBLOCK`, the regular-file check and `DEV_STATE_MOST` unchanged. `Page.results` stays for every
  other route.

**Tests: `tools/tests/test_devstate.py` only.** `tools/` is in `NOTHING`, so these files add nothing to the deploy.

- `World.export` reads the file from `self.marks`, not from `self.results`. `Limits.test_leftovers_...`,
  `test_a_file_over_64_kb...` and `test_two_exports_at_once...` move their reads and their seeded leftovers to the
  markers folder. No test is deleted, and the build record lists each changed test with its reason.
- `test_the_file_and_the_markers_stay_out_of_git` stops calling `check-ignore` on `results/dev-state.json`. Instead it
  asserts that the file a default export writes, `marker_folder() / NAME`, is outside the repository.
- New cases, listed under the items below.

**Documents:** the five that item 5 names, and `STATUS.md`. The last one gets the deferred unit comment (see
"Decisions").

### Item 1: the export writes only into the markers folder

- **Change:** `export` hands `publish` the markers folder, and `publish` makes nothing in `results`.
- **Check:** `Item1Place.test_an_export_leaves_the_results_as_they_were`. The `World` results folder holds
  `story.jsonl` (a `rest` event), `best.json` with its `better` event in the story, a subfolder with a file, and
  `watched`. The test runs one export first, which is the live case where the exporter was already running. It then
  copies the folder, walks it (names, modes, sizes, bytes, mtimes), runs a second export with `now` 30 s later, and
  walks it again. The test asserts:
  - the two walks are equal, and the folder holds no `dev-state.json` and no `TEMPORARY*`;
  - `infra/prod-server/results-check <copy> <results>`, run as a subprocess the way `test_checks.py` runs it, exits 0;
  - the markers folder holds `dev-state.json`, and its `operational.state` matches the seeded story.

  A second case reads the story with the markers folder given only through `AGENT_PERCENT_DEV_STATE` (no `marks=`).
  This proves the second half of the item, "still reads `story.jsonl` there", for the path the timer takes.
- **Seen to fail:**
  - Broken version 1: `export` passes `results` to `publish`. The second export rewrites `dev-state.json` with a new
    `written`, so the walks differ and `results-check` exits 1 with "changed". The first export is there so that this
    is a change, not only a new file: `results-check` does not count a file that exists only in the new folder.
  - Broken version 2: `state` reads the story from the markers folder (`operational(marks)`). The story case fails.
- **Failure paths fed:**
  - a missing markers folder (created, mode 700);
  - a markers folder that cannot be written (the export fails, with the fixed `main` words, and nothing appears in
    `results`);
  - a results folder with no `story.jsonl` (the file is still written, and the operational state is unknown);
  - a leftover temporary in `results` from the old layout (left alone: the new code never removes anything there).

### Item 2: the page reads from the markers folder

- **Change:** the handler reads `dev_state_folder() / "dev-state.json"`.
- **Check:** `Route.test_the_route_reads_the_markers_folder_not_the_results`. A real request goes to a loopback test
  server on port 0, as the existing route test does. `AGENT_PERCENT_DEV_STATE` points at a temporary markers folder
  that holds `{"state": "resting"}`. `Page.results` holds a `dev-state.json` with `{"state": "working"}`. The answer
  holds `resting`. With the markers file removed, the answer is `{"age": null, "state": null}`: the results folder's
  file is never served.
- **Safeguards at the new place** (`dev_state` on files in the markers folder), each giving the empty answer:
  - bytes that do not decode;
  - a JSON list;
  - an empty file;
  - a folder named `dev-state.json`;
  - a FIFO, under a 3 s test timeout, so a wait fails the test;
  - a link to nowhere;
  - a link to a good file;
  - a markers folder that does not exist.

  The existing `test_missing_large_linked_or_not_json_gives_nothing` stays unchanged.
- **Seen to fail:**
  - Broken version 3: the handler reads `self.results / "dev-state.json"`. The new route case fails.
  - Broken version 4: `dev_state` opens without `O_NOFOLLOW`. The existing link case and the new link-to-a-good-file
    case fail.

### Item 3: the page and the exporter name the same file

- **Check:** `Item3SameFile.test_the_page_and_the_exporter_name_the_same_file`. One subtest per environment, each
  under `mock.patch.dict(os.environ, ..., clear=True)` with `HOME` set to a temporary folder, so the real state folder
  of this user is never computed into a write:
  1. `AGENT_PERCENT_DEV_STATE` is set;
  2. it is unset and `XDG_STATE_HOME` is set;
  3. both are unset.

  The edge cases are set-but-empty `AGENT_PERCENT_DEV_STATE` with `XDG_STATE_HOME` set, and set-but-empty
  `XDG_STATE_HOME`. For each environment the test asserts that `devstate.marker_folder() / devstate.NAME ==
  serve.dev_state_folder() / "dev-state.json"`. It then runs a real export (`World` with no `marks=`) and serves the
  file through the page function, which proves both sides end at the file on disk.
- **A relative value:** both sides return it unchanged. Under the user manager both units start in the same working
  folder. AP-77's render writes only absolute test paths, and live units carry no value at all. The test asserts only
  that the two sides return equal values.
- **Seen to fail:**
  - Broken version 5: the page's folder name is `agent-percent-devstate`. Environments 2 and 3 fail.
  - Broken version 6: the page ignores `AGENT_PERCENT_DEV_STATE`. Environment 1 fails.
  - Broken version 7: the page ignores `XDG_STATE_HOME`. Environment 2 fails.
- **A text case:** no file `infra/prod-server/*.service` holds `AGENT_PERCENT_DEV_STATE=` outside a comment. The live
  page and the live exporter must name the same default (AP-77 decision, condition 6).

### Item 4: the clean-up removes only `.dev-state.json.devstate-*`

- **Check:** `Limits.test_the_sweep_removes_only_the_exporters_temporaries`. The markers folder holds:
  - `export.lock`;
  - a marker made by `begin("AP-900", "build", "developer")`;
  - `dev-state.json.old`, `.dev-state.json` and `.dev-state.jsonX`;
  - two leftovers, `TEMPORARY + "1"` and `TEMPORARY + "99999999"`;
  - a leftover that is a link to a file outside the folder;
  - a leftover that is a folder.

  After an export, the two real leftovers and the link are gone and the link's target is kept. The folder leftover is
  neither followed nor emptied (`unlink` fails and is passed over). Every other name is byte-equal. The marker is still
  read (the state is `working` while the `World` session is open). The existing five-at-a-time case keeps its count, in
  the markers folder.
- **The skip in `markers()`:** `Item1Place.test_the_exporters_own_file_is_not_a_marker`. Two exports in a row, and the
  second has `refused == 0` and the same `markers_refused` as the first.
- **Seen to fail:**
  - Broken version 8: the sweep is `folder.glob("*")`. The marker and `export.lock` are gone, so the case fails.
  - Broken version 9: `markers()` without the skip. `refused` becomes 1 on the second export, so the skip case fails.

### Item 5: the five documents

- **Changes:**
  - `tools/devstate.py`'s docstring, as above.
  - `tools/README.md`: "`export` writes `dev-state.json` into its markers folder (the user's state folder,
    `agent-percent-dev`, or `AGENT_PERCENT_DEV_STATE`), which the page reads at `/dev-state`".
  - `docs/monitoring.md`: the alarm lines go "into `dev-state.json` in the exporter's markers folder". "The page never
    reads the state folder itself" becomes "never reads the monitor's state folder itself", because the page now does
    read another state folder.
  - `infra/prod-server/README.md`: one sentence beside the devstate units naming the markers folder as the file's
    place. It also notes that no unit or `~/show.env` sets `AGENT_PERCENT_DEV_STATE` live: `deploy install` writes
    only the three keys of `SETTINGS_KEYS`.
  - `services/web/README.md`: "reads `/dev-state`, which the page server reads from the exporter's markers folder".
- **Check:** `Documents.test_the_five_documents_name_the_markers_folder`. In each of the five texts (for
  `devstate.py`, its docstring), the test splits sentences on `. ` and blank lines and asserts:
  - (a) one sentence names `dev-state.json` and `markers folder`;
  - (b) no text holds `results/dev-state.json`, and no sentence that names `dev-state.json` names `results`.

  `services/web/README.md` names the route rather than the file, so for it (a) accepts `/dev-state`. The tester also
  reads all five for the same claim in other words.
- **Seen to fail:**
  - Broken version 10: `tools/README.md`'s new sentence goes back to the base text. Rule (b) fails.
  - The test also runs once against the base tree in the script, where it must fail for `tools/README.md` and
    `tools/devstate.py`.

### The broken versions, applied

`tools/tests/seen_to_fail_devstate_place.py`, modelled on `seen_to_fail_ci_tests.py`:

- It copies the tree and applies each version as an exact-text replacement, asserted to occur once.
- It runs the named tests with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`, and asserts that they fail.
- Unchanged, it asserts that the same tests pass.
- The base-tree run reads the ref `base`.
- It has ten rows, one per broken version, and no group row.

### How the page finds the file

The page derives the file from its own process environment, by the rule both programs share. The live page unit and
the live exporter unit run under the same user manager as the same user, and neither carries
`AGENT_PERCENT_DEV_STATE`. `~/show.env`, which the page unit loads, holds only `SETTINGS_KEYS`, as `deploy install`
writes it. So both resolve the same default folder, with no new setting and no committed path. The folder never
appears outside the process:
- `/dev-state` answers only `{age, state}`;
- every failure is the empty answer;
- `dev_state` prints nothing;
- the exporter's terminal words stay the fixed ones of `main`.

A test copy (AP-77's suite) gets the same variable on both its units, from AP-77's `render()`.

### At the merge, on the server

The merge comes after `finish`'s three agree. The coordinator places it right after a thinking run of the live show
ends (the story's last event is a `rest`), with no heavy slot held. The deploy timer (`OnCalendar=*:0/5`,
`AccuracySec=10s`) picks up `main` within five minutes. `changed()` gives group `page`, because
`services/web/live/serve.py` and `services/web/README.md` change and every other path is under `NOTHING`. Nothing under
`services/runner/` changes, so the show is not restarted.

The page restarts once through the rolling deploy, with the stand-in holding the socket. `results-check` runs on the
snapshot, and no exporter writes, because AP-77 has not installed the timer. Before the next thinking run, the
coordinator reads the newest record of the page's `/deploys` answer, read-only and on loopback: group `page`,
`results_check` `ok`. A `failed` is the AP-79 question, and AP-77 waits for it. The live results folder is not cleaned:
a `dev-state.json` already there never changes and passes the comparison. `/dev-state` answers the empty state until
AP-77 installs the timer, which is what it answers today with no exporter installed.

### What it does not show

- It does not show the live page and the live exporter sharing a folder. No exporter runs until AP-77. That is AP-77's
  fifth item and H1, and AP-47's measurement after it.
- It does not show `results_check ok` with an exporter writing on the server. Broken version 1 shows it offline, and
  AP-77's suite (its condition 3) shows it live.
- It does not refuse a markers folder set inside the results folder. Only AP-77's test render sets the variable, to a
  folder outside the checkout, and the default is outside the repository by the existing test.
- It does not remove the stale `dev-state.json` in the live results, if one is there.
- It does not change the exporter unit's comment, which says the file is written beside the script. Changing a
  `.service` file makes `changed()` give `units` and `show` and restart the show. That line is recorded in `STATUS.md`
  for the next ticket that changes the unit (AP-77 is `nothing` and cannot take it either).

## Evidence

- `tools/devstate.py`:
  - lines 627 to 648: `publish` writes `results / NAME` through `results / TEMPORARY<pid>` and sweeps `results`;
  - line 651: `export` takes its lock in `marker_folder()`;
  - line 317: `markers()` lists every `*.json` of the folder, so `dev-state.json` would be read as a marker;
  - line 458: `operational(results)` reads `story.jsonl`.
- `services/web/live/serve.py` line 236: the handler reads `self.results / "dev-state.json"`. Lines 125 to 145:
  `dev_state` with `O_NOFOLLOW | O_NONBLOCK`, the `S_ISREG` check and the 64 KB cap.
- `infra/prod-server/deploy`:
  - line 559: `services/runner/` gives `show`;
  - line 562: `services/web/` gives `page`;
  - line 556: a `.service` under `infra/prod-server/` gives `units` and `show`;
  - line 108: `NOTHING` holds `tools/`, `docs/` and `infra/prod-server/`;
  - line 1307: `show.env` holds only `SETTINGS_KEYS`.
- `infra/prod-server/results-check` `check()`: it walks the old folder only, so a file that is only in the new folder is
  no failure. That is why the item-1 test exports before the copy.
- `services/runner/test_show.py` lines 3899 to 3904 (`LabWork`): `devstate.publish(found, world.results, now=...)`,
  then a read of `world.results / NAME`. The new signature keeps this valid, so the file is not touched.
- The tester's commands, none refused by `.claude/hooks/` (no `gh`, no `~` or `$HOME` with a wildcard, no private-list
  folder):
  - `PYTHONDONTWRITEBYTECODE=1 python3 -B tools/tests/test_devstate.py`;
  - `PYTHONDONTWRITEBYTECODE=1 python3 -B tools/tests/seen_to_fail_devstate_place.py`;
  - `PYTHONDONTWRITEBYTECODE=1 python3 -B services/runner/test_show.py LabWork` (node, no browser);
  - `PYTHONDONTWRITEBYTECODE=1 python3 -B infra/prod-server/test_checks.py`.

  Run one at a time, they are light.
- `python3 tools/check_private.py files` on this record: see the commit.

## Decisions and open points

- **Checked against the first paragraph of the finish skill:**
  - Each item has a check the tester runs in its own clone before the merge. None needs the live user manager.
  - One broken version per case, no group row.
  - The sweep allows one prefix, and the marker skip names exactly the exporter's own two forms.
  - Limits: the 64 KB cap on both sides and `LEFTOVERS_MOST` are unchanged and fed as before. Fifty markers
    (`MARKERS_MOST`) now leave out the exporter's own files.
  - Every file read is fed odd input: `dev-state.json` on the page side, and the markers folder, which now holds new
    names, on the exporter side.
  - No figure is an estimate.
  - Nothing is moved to a follow-up ticket: the live proofs already belong to AP-77 and AP-47 word for word.
  - No command changes the running server. The merge's deploy is the timer's own.
- **A copy, not an import, for the folder rule.** This agrees with the test intent's reading.
- **The exporter-unit comment is deferred** to `STATUS.md` (above).
- `runs/AP-82/01-test-intent.md` is not committed in this worktree. Whoever owns it commits it. This plan does not
  commit it.

## Workflow observations

- `changed()` makes a test file under `services/runner/` restart the show. A plan for a page-only ticket has to check
  that no test there needs editing. Here the second positional argument of `publish` was kept for that reason.
- A comment in a `.service` file cannot be corrected by a ticket whose deploy must not restart the show, so stale unit
  comments wait for a show-restarting ticket.
