---
ticket: AP-82
stage: test-intent
role: tester
result: done
commit:
model: sonnet
tokens_out: total 39676
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Five items, five proofs, each with a broken version that must fail. Everything is offline: unit tests in
`tools/tests/test_devstate.py`, `infra/prod-server/test_checks.py` and one committed `seen_to_fail` script. The build
must separate the export's two folders (it reads `story.jsonl` from `results`, but writes to the markers folder) and
give the page one named, importable way to compute the markers folder. Nothing here needs the heavy slot.

## What was done

Read the ticket, `AP-77-decision.md` (conditions 1 and 2, the table "Tests that must be seen to fail"), and the code
the ticket touches: `tools/devstate.py` (`RESULTS`, `TEMPORARY`, `marker_folder`, `publish`, `export`),
`services/web/live/serve.py` (`dev_state`, the `/dev-state` handler, `RESULTS`), `infra/prod-server/results-check`,
the page's unit (it has `EnvironmentFile=%h/show.env` and no markers setting), and the existing page tests
(`TestDevState`-style class near line 947 of `tools/tests/test_devstate.py`). No test was run: nothing is built.

## Evidence

Facts from the base that shape the cases: `publish(found, results, ...)` today writes the file, the temporary and the
sweep all in `results`, and `export(results=...)` passes the same folder to `state()` (reads `story.jsonl`) and to
`publish`. The handler reads `self.results / "dev-state.json"`. `dev_state(path)` takes a path, so the folder choice is
in the handler, not in the function. `serve.py` is loaded by tests with `load(...)`; it does not import `tools/`.

### Item 1: the export writes only into the markers folder

| Proof | Kind | What the build must expose |
|---|---|---|
| Run `export` with a results folder holding a `story.jsonl`, `best.json`, a subfolder, and a dated `watched`; markers folder set through `marks=` and, in a second case, through `AGENT_PERCENT_DEV_STATE`. Walk the results folder before and after: same names, sizes, mtimes, modes; no `dev-state.json`, no `.dev-state.json.devstate-*`. The file is in the markers folder, valid, and holds what `story.jsonl` said. | unit, real files | `export`/`publish` take the results folder (read) and the markers folder (write) as two separate things; the default for the write is `marker_folder()`. |
| `results-check <copy before> <results after>` exits 0 (run the real script as a subprocess, as `test_checks.py` does). | unit, subprocess | none beyond the above |
| Broken: `publish` writes into the results folder. Must give `results-check` exit 1 (a new `dev-state.json` is not in the old copy, but a changed one is: seed an old `dev-state.json` in the copy so the rewrite shows as "changed", which is the real live case) and the walk differs. | seen_to_fail | the single named broken version, applied by exact text, asserted once |
| Failure paths: markers folder missing (created, mode 0o700), unwritable (export fails without touching results; no temporary left anywhere), results folder missing or without `story.jsonl` (still writes, state says no story), a leftover temporary in the results folder from an older export is left alone (the new code never removes in the results folder), second export in a row replaces the file, a second export while the lock is held returns None and writes nothing. | unit | none |
| Odd input: markers folder name with spaces and non-ASCII; `AGENT_PERCENT_DEV_STATE` empty string (treated as unset, as `marker_folder` does); a results folder that is a link. | unit | none |
| Content over 64 KB or a finding: still the "not known" file, still in the markers folder. | unit (existing cases moved to the new place) | existing tests that read `results / devstate.NAME` must be changed to read the markers folder, not deleted |

### Item 2: the page reads from the markers folder

| Proof | Kind | What the build must expose |
|---|---|---|
| Start the page's handler (or its folder function) with `AGENT_PERCENT_DEV_STATE` set to a temp folder holding a good `dev-state.json`; a different file with different content in the results folder. `/dev-state` serves the markers file only. | unit, handler call or a real request on a localhost test server on a free port | a function in `serve.py` such as `dev_state_path()` that reads the environment at call time (or a module value the test can set); the handler uses it. If the folder is fixed at import, the test loads `serve.py` afresh per environment. |
| Only a file in the results folder, none in the markers folder: answer is `{"age": null, "state": null}`. | unit | none |
| Safeguards kept at the new place: link (`O_NOFOLLOW`), directory, FIFO (must not wait: run with a timeout), file over 64 KB, not JSON, JSON that is not an object, empty, a link as the markers folder itself, markers folder missing. All give the empty answer, none blocks, none shows an error text. | unit, with a timeout of a few seconds on the FIFO case | the existing `dev_state(path)` stays as it is (its current cases stay in the suite unchanged) |
| Broken: the handler reads `self.results / "dev-state.json"`. The "left in results is not served" case must fail. | seen_to_fail | as above |
| Broken: `dev_state` without `O_NOFOLLOW`. The existing link case must fail. | seen_to_fail | stays in the suite |
| Same request twice gives equal answers apart from `age`. | unit | none |

### Item 3: the page and the exporter name the same file

| Proof | Kind | What the build must expose |
|---|---|---|
| For each of the three environments, set it in a clean `os.environ` copy (`HOME` set to a temp folder too, so the default is not the real one): (1) `AGENT_PERCENT_DEV_STATE=<x>`; (2) it unset, `XDG_STATE_HOME=<y>`; (3) both unset. Compute the file the exporter writes (`marker_folder() / NAME`, and confirm by a real export that the file appears there) and the file the page reads (the page's function, and confirm by writing a file there and getting it served). The two paths are equal; (3) ends in `.local/state/agent-percent-dev/dev-state.json` under `HOME`. | unit | both sides expose their folder as a function; no hidden state |
| Edge: `AGENT_PERCENT_DEV_STATE` set and empty, with `XDG_STATE_HOME` set (falls to XDG, on both sides); `XDG_STATE_HOME` empty (falls to HOME, on both sides); a relative path in the variable (both sides give the same string; a relative path resolved against different working directories is a note for the plan, not a pass). | unit | none |
| Broken: the page's default folder is `agent-percent-devstate`. Cases (2) and (3) must fail. | seen_to_fail | |
| Broken: the page ignores `AGENT_PERCENT_DEV_STATE`. Case (1) must fail. | seen_to_fail | |
| By reading: `agent-percent-page.service` and its `EnvironmentFile` template carry no `AGENT_PERCENT_DEV_STATE` line (the decision's condition 6 keeps it out of live units). A text test over `infra/prod-server/*.service` is cheap and gets a case too. | unit (text) | none |

### Item 4: the clean-up removes only `.dev-state.json.devstate-*`

| Proof | Kind | What the build must expose |
|---|---|---|
| Put into the markers folder: `export.lock`, a marker file named like a real session marker (take the name form from `begin`), a file `dev-state.json.old`, a file `.dev-state.json` (no suffix), a file `.dev-state.jsonX`, two leftover temporaries `.dev-state.json.devstate-1` and `.devstate-99999999`, a leftover that is a link to a file outside the folder, a leftover that is a directory. After an export: both real leftovers gone, the link removed itself but its target kept, the directory not removed or followed, everything else byte-equal. | unit | none |
| More than `LEFTOVERS_MOST` leftovers: only that many are removed per run, and the export still succeeds. | unit | existing constant stays |
| Broken: sweep matches every name (`glob("*")`). The marker and `export.lock` survival case must fail. | seen_to_fail | |
| Run the export twice; the second finds no leftovers and the folder's names are the same as after the first. | unit | none |

### Item 5: the five documents

| Proof | Kind | What the build must expose |
|---|---|---|
| A text test over `tools/devstate.py` (docstring and header), `tools/README.md`, `docs/monitoring.md`, `infra/prod-server/README.md` and `services/web/README.md`: none holds the text "dev-state.json" within the same sentence or line group as "results"; each of the first four-to-five that mentions the file also says "markers". Base has the phrase at `tools/devstate.py` line 6 and `tools/README.md` line 25; `docs/monitoring.md` and the two READMEs must be read once for the same meaning in other words. | unit (text) plus by reading | a rule narrow enough not to flag the true statement that the exporter reads `story.jsonl` from results |
| Seen to fail: base text must fail the new test (run it against base). | seen_to_fail | |
| By reading: the tester at the test stage reads the five documents for a sentence that implies the results folder in other words (for example "beside the story"). | by reading | |

### Cross-cutting

- Every changed existing test is listed in the build record with why; none is deleted to get green.
- The whole of `tools/tests/test_devstate.py`, `infra/prod-server/test_checks.py` and the readme-commands test run once
  at the test stage, one suite at a time, with `AGENT_PERCENT_DEV_STATE` set to a scratch folder and `HOME` pointing at
  a scratch folder, so the real markers folder of the development sessions is never written.
- The "seen to fail" script is one committed file, base ref `base`, each broken version by exact text, asserted to
  apply once, `python3 -B`, one row per broken version of the decision's table (six rows for this ticket).
- Out of this ticket and not tested here: the live deploy record (`results_check ok`), which is read after merge by
  the coordinator (decision condition 2), and AP-77's render test. The tester says at test stage that the live
  `ok` was not proven by a case.

## Decisions and open points

- Open for the plan: how the page learns the folder. The cases above hold for a function in `serve.py` that
  duplicates `marker_folder()`'s three-step rule, and equally for an import from `tools/`. A duplicate is what item 3
  guards; an import would make that test trivially true and would couple the show's checkout to `tools/`, so the
  duplicate with the test is the better reading.
- Open for the plan: the relative-path edge in item 3.
- Open for the plan: whether the export should refuse when the markers folder is inside the results folder (a setting
  that points back). The ticket does not say; a case is added if the plan decides.

## Workflow observations

- `export(results=...)` serves two purposes (read the story, write the file); a ticket that moves one of them needs
  that said in its first paragraph. The DoD does say it ("still reads `story.jsonl` there"), which helped.
