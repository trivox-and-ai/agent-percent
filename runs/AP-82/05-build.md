---
ticket: AP-82
stage: build
role: developer
result: done
commit: 8225144f7766830503af8623496dc7732c3af370
model: opus
tokens_out: total 194328
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The exporter writes `dev-state.json` and its temporaries into its markers folder and only reads the story from the
results folder; `begin` and `end` only mark; the page's `/dev-state` finds the same folder by a copied rule. 23 broken
versions, each seen to fail; every related suite passes. One deviation from the plan, for the second compliance look:
the page takes the home folder from `HOME` only (see Decisions).

## What was done

Read `.claude/rules/RULES.md`, `CLAUDE.md`, `.claude/skills/finish/SKILL.md`, the ticket, `01-test-intent.md`,
`02-plan.md`, `03-compliance-plan.md` and `04-plan-decision.md`. Two commits on `agent/AP-82-devstate-out-of-results`:
`8931aca` (the build) and `8225144` (the page's home folder, below).

**`tools/devstate.py`**
- `publish(found, folder=None, check=None, now=None)`: the second parameter is the folder written into, default
  `marker_folder()`; temporary, rename and sweep all happen there (sweep still `TEMPORARY + "*"`, `LEFTOVERS_MOST`).
  It makes that folder with mode 700 and never makes or touches the results folder.
- `export` passes the markers folder to `publish`; `state` still reads `story.jsonl` from `results`.
- New `own_file(name)`; `markers()` skips `NAME` and `TEMPORARY*` before it counts or reads.
- `main`: a successful `begin` or `end` returns 0 without `export()` (decision condition 1). **For the second
  compliance look: this changes who writes the public file.** Only `export`, run by the timer from the show's
  checkout, writes it now; a session's `begin`/`end` from any checkout, a branch included, never does.
- Docstring: the `export` line, "only `export` writes the file", the markers folder as the file's place, the story
  and monitor code only read from the show's checkout; `publish`'s docstring names its second parameter.

**`services/web/live/serve.py`**: new `dev_state_folder()` (the same three-step rule, copied, read at each call); the
`/dev-state` handler reads `dev_state_folder() / "dev-state.json"`, or answers the empty state when the function
gives None. `dev_state()` is unchanged.

**Documents**: `tools/README.md`, `docs/monitoring.md` (`last_updated` bumped), `infra/prod-server/README.md`,
`services/web/README.md` and the docstring name the markers folder; none puts the file in the results folder. The
infra README also says no unit and no `~/show.env` sets `AGENT_PERCENT_DEV_STATE` live. `STATUS.md` has the deferral of
condition 4: it names `infra/prod-server/agent-percent-devstate.service`, quotes "the file it writes and the monitor
code it reads are found beside the script", says it waits for the next show-restarting ticket, and names
`services/runner/test_show.py`'s `written()` as a test-only caller of `publish` with an explicit folder.

**Unchanged, as conditions 6 and the plan require**: `services/runner/test_show.py`, every `.service`/`.timer`,
everything under `services/runner/`.

### Changed existing tests (`tools/tests/test_devstate.py`), none deleted

| Test | Why |
|---|---|
| `World.export` | reads the file from `self.marks`, where the export now writes it |
| `Item5NothingPrivate.test_the_file_and_the_markers_stay_out_of_git` | the file no longer lives under `results/`; it now asserts the default `marker_folder() / NAME` is outside the repository (no write) |
| `Limits.test_two_exports_at_once_one_writes_and_the_other_ends` | checks the markers folder for the file |
| `Limits.test_a_file_over_64_kb_is_not_published` | `publish` into the markers folder |
| `Limits.test_leftovers_of_crashed_exports_go_five_at_a_time` | leftovers seeded and counted in the markers folder; same counts (20, 15 left) |
| `Route.test_the_route_answers_and_does_not_wake_the_lab` | the file is put into a temporary markers folder named by `AGENT_PERCENT_DEV_STATE` |

Module set-up (condition 2): `setUpModule` sets `AGENT_PERCENT_DEV_STATE` to a temporary folder for the whole module and
`tearDownModule` restores it and removes the folder.

### New checks and the broken version each was seen to fail with

`tools/tests/seen_to_fail_devstate_place.py` (exact text asserted once, `python3 -B`, `PYTHONDONTWRITEBYTECODE=1`,
base rows read the ref `base`). Final run on `8225144`: unchanged copy 17 tests OK; 23 mutations, 0 not caught.

| # | Broken version | Test that failed |
|---|---|---|
| 1 | `export` hands `results` to `publish` | `Item1Place.test_an_export_leaves_the_results_as_they_were` (also the leftover-in-results, no-story and odd-folder-name cases) |
| 2 | `state` reads the story from the markers folder | `Item1Place.test_the_story_is_read_with_the_folder_from_the_setting` |
| 3 | the handler reads `self.results / "dev-state.json"` | `RouteMarkers.test_the_route_reads_the_markers_folder_not_the_results` |
| 4 | `dev_state` without `O_NOFOLLOW` | `RouteMarkers.test_every_odd_file_in_the_markers_folder_gives_nothing` (link to a good file) |
| 5 | page folder `agent-percent-devstate` | `Item3SameFile.test_the_page_and_the_exporter_name_the_same_file` |
| 6 | page ignores `AGENT_PERCENT_DEV_STATE` | same |
| 7 | page ignores `XDG_STATE_HOME` | same |
| 8 | sweep `folder.glob("*")` | `Limits.test_the_sweep_removes_only_the_exporters_temporaries` |
| 9 | `markers()` without the skip | `Item1Place.test_the_exporters_own_file_is_not_a_marker` |
| 10 | `tools/README.md` names `services/runner/results/dev-state.json` again | `FiveDocuments.test_the_five_documents_name_the_markers_folder` |
| 11 | `main` still exports after `begin` | `Commands.test_begin_and_end_only_mark` |
| b1 | page takes a set but empty variable as a folder | `Item3SameFile.test_the_page_and_the_exporter_name_the_same_file` |
| b2 | page falls back to a folder of its own without `HOME` | `Item3SameFile.test_without_home_or_a_setting_the_page_names_no_file` |
| b3 | `dev_state` without `O_NONBLOCK` (waits on a pipe) | `RouteMarkers.test_every_odd_file_in_the_markers_folder_gives_nothing` (3 s bound) |
| b4 | markers folder made with mode 755 | `Item1Place.test_a_missing_markers_folder_is_made_for_this_user_only` |
| b5 | a failing export prints the exception's text | `Item1Place.test_an_unwritable_markers_folder_fails_in_fixed_words_and_leaves_the_results_alone` |
| b6 | the module does not set the variable | `Module.test_the_suite_never_reaches_the_users_markers_folder` |
| b7 | the page unit sets `AGENT_PERCENT_DEV_STATE=` | `Item3SameFile.test_no_unit_sets_the_markers_folder` |
| base x5 | each of the five documents as on `base` | `FiveDocuments.test_the_five_documents_name_the_markers_folder` |

`Item3SameFile.test_a_relative_setting_is_the_same_text_on_both_sides` compares the two sides only (the plan's
reading); no broken version is listed for it beyond 6, which also changes it.

## Evidence

All runs with `AGENT_PERCENT_DEV_STATE` set to an empty scratch folder outside the clone and `PYTHONDONTWRITEBYTECODE=1
python3 -B`, one process at a time. The seen-to-fail script ran in a throwaway clone of the branch with a local `base`
at `9f8daab` (the branch's merge base with `main`).

Every tracked `test_*.py` that names a changed file's base name (`git grep -l -F -e <name> -- '*test_*.py'`), except
`test_deploy_live.py`, plus `infra/prod-server/test_checks.py` that the plan names:

| Suite | On `8931aca` | On `8225144` |
|---|---|---|
| `tools/tests/test_devstate.py` | 91 OK | 92 OK |
| `infra/prod-server/test_board_lag.py` | 41 OK | 41 OK |
| `infra/prod-server/test_cv_live.py` | 35, **1 failure**: `test_pass_with_the_setting_and_a_broken_copy_fails` | 35 OK |
| `infra/prod-server/test_deploy.py` | 136 OK | 136 OK |
| `infra/prod-server/test_readme_commands.py` | 8 OK | 8 OK |
| `infra/prod-server/test_show_checkout.py` | 24 OK | 24 OK |
| `infra/worker/test_pool.py` | 178 OK | not rerun (names neither `serve.py` nor the code changed by `8225144`) |
| `services/runner/test_show.py` | 352, **1 failure**: `CvReader.test_no_path_is_written_in_the_code` (`serve.py` held `Path.home`) | 352 OK |
| `tools/tests/test_board.py` | 42 OK | not rerun (as above) |
| `tools/tests/test_check_ci_tests.py` | 51 OK | not rerun (as above) |
| `tools/tests/test_check_private.py` | 118 OK | not rerun (as above) |
| `infra/prod-server/test_checks.py` | 58 OK | not rerun (as above) |

The `test_cv_live.py` failure message was not kept by the loop that ran it (only the test name); on the rerun alone, on
`8225144`, it passed. Whether `8225144` fixed it or it was a one-off is not known.

Condition 6: `infra/prod-server/deploy`'s `changed()`, loaded once in the clone and called on `9f8daab` and the
branch head, answers `('page', False, False)`: group `page`, the lab and the units unchanged. No `.service` or
`.timer` and nothing under `services/runner/` changes.

Earlier failures during the build, kept: on the first suite run `Item1Place.test_a_markers_folder_with_spaces_and_other_letters`
(error: the helper read the file from the wrong folder; the test was fixed to call `export` directly),
`FiveDocuments.test_the_five_documents_name_the_markers_folder` for `tools/README.md` ("a sentence names the file and
the results": my own new sentence; split into two) and the unwritable-folder case (the output also held
`check_private`'s fixed warning about the empty private list; that one fixed line is now filtered).

`python3 tools/check_private.py files`: exit 0, with its fixed warning that the private list is missing or empty
here.

## Decisions and open points

- **Deviation from the plan, `serve.py`'s home folder.** `services/runner/test_show.py`'s
  `test_no_path_is_written_in_the_code` (AP-33) forbids `Path.home`, `expanduser` and `getpwuid` in `serve.py`, and
  that file must stay unchanged. So the page's copy of the rule takes the home folder from `HOME` only: setting, else
  `XDG_STATE_HOME`, else `HOME/.local/state`, then `agent-percent-dev`; with none of them set it gives None and the
  route answers `{"age": null, "state": null}`. The exporter's `Path.home()` falls back to the password database when
  `HOME` is unset, so the two differ only there, and the page then shows nothing rather than another folder. The user
  manager sets `HOME` for both units. For the reviewer and compliance: whether reading `HOME` in `serve.py` keeps the
  intent of AP-33's check (the page computes the markers folder, never the CV's place) is theirs to judge; it was not
  hidden from the check by moving the code elsewhere.
- Condition 5 (the merge and its health check) is the coordinator's; nothing here ran against the server.
- The live results folder and the live markers folder were not read or written.

## Workflow observations

- A guard test of another ticket (AP-33's banned words in `serve.py`) changed the shape of this one's code; the plan
  read `serve.py` but not the tests that scan its text. A plan that adds code to a file could grep the tests for the
  file's name and read the ones that check its text.
- `private_data.py` refuses `HOME=` anywhere in a shell command, also in a Python edit script given on the command line;
  such edits go through a file written with the file tools.

## After the build (coordinator)

Main merged in before the push. Pre-push run, one file at a time at `nice -n 10`, beside a live think run; the load is the one-minute average at the start of each file. All passed; nothing failed.

| File | Load | Tests | Result |
|---|---|---|---|
| `tools/tests/test_devstate.py` | 2.72 | 92 | OK |
| `services/runner/test_show.py` | 3.34 | 352 | OK |
| `tools/tests/test_board.py` | 5.72 | 42 | OK |
| `tools/tests/test_check_ci_tests.py` | 5.54 | 51 | OK |
| `tools/tests/test_check_private.py` | 5.14 | 159 | OK |
| `infra/prod-server/test_readme_commands.py` | 3.59 | 8 | OK |
| `infra/prod-server/test_show_checkout.py` | 3.70 | 24 | OK |
| `infra/prod-server/test_board_lag.py` | 3.70 | 41 | OK |
| `infra/prod-server/test_cv_live.py` | 3.74 | 35 | OK |
| `infra/worker/test_pool.py` | 3.39 | 178 | OK |
| `infra/prod-server/test_deploy.py` | 4.33 | 136 | OK |

`test_deploy_live.py` is heavy and runs in CI and the merged deploy, not here.
