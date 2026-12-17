---
ticket: AP-53
stage: plan
role: planner
result: done
commit: f712902d08b3a237a1fed3638a58855b0248399d
model: sonnet
tokens_out: total 78276
started: 2026-12-17
ended: 2026-12-17
---

## Summary

`snapshot()` in `infra/prod-server/deploy` walks the results with `rglob`, which itself hides folders it cannot open,
and then wraps the copy in `except OSError: pass`. Whatever it cannot read is not in the copy, `results-check` compares
what is there, and the record says `ok`. The fix is one rule: **`snapshot()` accounts for every entry it meets. Each
one is copied, skipped for a stated reason that `results-check` shares, or named as not copied.** The deploy record then
cannot say `ok` for a comparison that was smaller than the results.

Read for this plan: the ticket and its comments, `runs/AP-45/10-plan-decision.md` (its last paragraph), the shape of
`runs/AP-45/04-plan.md`, `snapshot()` and `switch_and_check()` in `deploy`, `record()`, `results-check` (the walk and
the skip list), `World` and the snapshot test of `test_deploy.py`, and the unreadable-file cases of `test_checks.py`.
Nothing is run against the live show; no code is changed by this plan.

## The fix

1. **`snapshot(folder)` returns the list of what it did not copy**, as paths relative to the results folder. It walks
   with `os.scandir` and `lstat` (`follow_symlinks=False`), never `rglob`, `is_file` or `stat()` through a link, and
   never opens anything that is not a regular file. A folder that cannot be listed is named once, as the folder.
2. **The copy of a file is all or nothing.** A copy that failed halfway is removed from the snapshot and the file is
   named. The hard link of a large file that fails (another device, a refused link) is named, not dropped.
3. **A name that vanishes between the listing and the copy (ENOENT, ENOTDIR) is not a loss.** The show is still
   running and rewrites files (`live.new`); `results-check` treats an entry missing from the old folder as nothing to
   keep. Not named, not an error. Every other `OSError` is named.
4. **The skip list is the one of `results-check` (AP-45)**, nothing more and nothing less: the top-level files
   `level.json`, `live.jpg`, `live.new`, `watched`, `beat.json`; the top-level **folder** `in` (not a file called `in`);
   files ending `.pid` or `.log` at any depth. Skipped means not read and not named, as in `results-check`.
   Today's code skips `relative.parts[0] == "in"`, which also drops a top-level *file* `in` and a whole `in` that is a
   link, and copies the rewritten top files: that is the disagreement the ticket's last DoD item asks about (below).
5. **`switch_and_check()`** keeps the list in `fields["not_copied"]`. After the restart, `results-check` still runs on
   what was copied (a real loss among the copied files is still found), and the verdict is:

   | `results-check` exit | nothing left out | something left out |
   |---|---|---|
   | 0 | `ok` | `not-run` |
   | 1 | `failed` | `failed` |
   | 2, missing tool, other | `not-run` | `not-run` |

   A comparison of less than the results is never `ok`. `failed` still wins, because a loss found is a loss.
6. **`record()`** adds two fields to the `checks` object, nothing at the top level (the key-list test of the record is
   untouched): `not_copied_count` (a number, from the same `number()` filter) and `not_copied` (up to 20 strings). Both
   are `null` when no snapshot was taken (group `nothing`, as `results_check` is today) and `0` / `[]` when everything
   was copied.
7. **A name enters the record only through one function** `named(relative)`: the path under the results folder with `/`
   between parts, undecodable bytes and control characters escaped as `\xNN` (same rule as `shown()` in
   `results-check`), each name cut at 200 characters, at most 20 names, the rest only counted. No absolute path, no
   file content, no error text. Not even `str(error)`: only the fact of the failure.

## What snapshot() meets, and the result of each

Result column: **copied** (in the snapshot, compared later), **skipped** (by the shared list, not read, not named),
**named** (in `not_copied`, record `not-run` unless `results-check` fails).

| # | Entry in the results folder | Today | After | Notes |
|---|---|---|---|---|
| 1 | regular file, readable, up to 8 MB | copied | copied | unchanged |
| 2 | regular file, readable, over 8 MB | hard link | hard link; named if the link fails | |
| 3 | regular file, mode 000 (cannot open) | left out, `ok` | **named**, `not-run` | the ticket's row |
| 4 | file whose copy fails (target full, I/O error) | left out, `ok` | **named**, partial target removed | test uses a target the copy cannot write |
| 5 | file with an undecodable name (bytes not UTF-8) | copied | copied; named as `\xNN` if it fails | the name is escaped in the record either way |
| 6 | file name with a newline or other control character | copied | same, escaped as `\x0a` in the record | |
| 7 | folder that cannot be listed (mode 000) | hidden by `rglob`, `ok` | **named** as the folder; its contents unknown | |
| 8 | folder, readable | walked | walked | |
| 9 | folder where the old state had a file | not a snapshot matter | n/a | the snapshot copies what is there at the start. If the *new* folder has a folder where the old had a file, `results-check` already says `FAILED missing in the new folder`. Stated so it is not asked again |
| 10 | named pipe, socket, device | skipped (`not is_file`) | **named**, never opened | opening a pipe would block |
| 11 | link to a regular file | skipped | **named**, never followed | `results-check` would call it `not a regular file`: the two agree |
| 12 | dangling link | skipped | **named** | |
| 13 | link out of the folder (to a file or folder elsewhere, a loop) | skipped (the folder link was walked by `rglob` in old Pythons) | **named**, never followed | |
| 14 | entry gone between listing and copy | left out | not named | point 3 above |
| 15 | top-level `level.json`, `live.jpg`, `live.new`, `watched`, `beat.json` | copied | skipped | as `results-check` |
| 16 | top-level folder `in` and everything under it | skipped | skipped | as `results-check` |
| 17 | top-level *file* called `in` | skipped | copied | `results-check` compares it like any other file (AP-45); the snapshot must hold it |
| 18 | `films/1/watched`, `a/level.json` (the listed names deeper down) | copied | copied | compared like any file (AP-45) |
| 19 | `*.pid`, `*.log` files at any depth | copied | skipped | as `results-check` (handles of live processes). Skipped unreadable ones are not named |
| 20 | a folder named `x.log` | walked | walked | the suffix rule is for files only, as in `results-check` |
| 21 | the results folder itself missing | return, results-check refuses (2): `not-run` | same | no change |
| 22 | the results folder itself cannot be listed | `ok` on an empty copy | **named** as `.`, `not-run` | |

## The agreement with `results-check` after AP-45 (the ticket's last item)

Found: **they disagreed in two ways, and one of them hid a real loss.**

- *The folder `in`.* Both skip the top-level folder `in`: they agree. The snapshot's rule was wider, though: it skipped
  anything whose first part is `in`, so a top-level **file** `in` was left out of the copy while `results-check` (AP-45
  compares a file named `in` like any other) would compare it. Because the old folder is the copy, such a file was never
  compared. Row 17 fixes it.
- *The top-level names and `.pid` / `.log`.* `results-check` skips them, the snapshot copied them: harmless on the
  success path, but an unreadable `watched` would now be named and turn the record to `not-run` for a file the check
  ignores. Rows 15 and 19 make the two lists one.
- To keep them one, the test reads both lists out of the two scripts and fails when they differ (see check C).
  `deploy` is a script of its own and cannot import `results-check` (no file extension, run by path); a copy of three
  constants plus a test is cheaper than a shared module, and AP-45 made the same choice for `public-name`.

## The checks (every one with its broken version, applied by a committed script)

Tests go in `infra/prod-server/test_deploy.py`, class `TheDeploy` or a new class `TheSnapshot`. The world is the
existing `World`: stubs for `systemctl`, `docker`, `git`; a throw-away home; no container, no show, never the live
show. Cases that rely on a mode (3, 7) fail loudly when the suite runs as root, as `test_checks.py` already does.
The broken versions are new rows in `infra/prod-server/seen_to_fail_deploy.py` (its `MUTATIONS` list): each row is one
replacement applied to a copy of the tree in a temporary folder, with the test named beside it. The existing row of
that file, the test that the unchanged copy passes, is the "seen to fail" guard.

| Check | Test | Broken version (row in `seen_to_fail_deploy.py`) | Must fail |
|---|---|---|---|
| A. The ticket's row, by `deploy` | `test_an_unreadable_results_file_is_named_and_the_check_is_not_ok`: a world with `results/best.json`, `results/films/1/a.json` mode 000 and one readable file; run a deploy that restarts the show (a runner change). Record `checks.results_check == "not-run"`, `not_copied == ["films/1/a.json"]`, count 1. | `except OSError: pass` back in `snapshot()` (the list stays empty) | A |
| B. Everything copied still passes | the existing deploy tests, unchanged (they assert `results_check` ok where they do), plus `test_a_deploy_that_copied_everything_records_ok_and_an_empty_list`: `ok`, `[]`, `0`. | `results_check` forced to `not-run` always | B and the existing ones |
| C. The two skip lists are one | `test_the_snapshot_skips_what_results_check_skips`: reads `SKIPPED_TOP_FILES`, `SKIPPED_TOP_FOLDERS`, `SKIPPED_SUFFIXES` out of `results-check` (by `ast`, nothing run) and the same three out of `deploy`, and asserts equality; then runs `snapshot()` on a folder with one file of each name (row 15 to 20) and asserts exactly what is copied. | `"watched"` removed from `deploy`'s list | C |
| D. A top-level file `in` is held | in C's folder: file `in` is in the snapshot, the folder `in/x` is not, `films/1/watched` is | the old `relative.parts[0] == "in"` | C |
| E. Unreadable folder | `test_an_unreadable_folder_is_named_as_the_folder`: `results/films` mode 000 gives `["films"]`, `not-run`. | `rglob` back in place of the scandir walk | E |
| F. Pipe, link, dangling link, link out, never followed | `test_a_link_a_pipe_and_a_dangling_link_are_named_and_not_opened`: a `mkfifo`, a link to a file, a dangling link, a link to a folder outside (its file must not appear in the snapshot) and a link loop. All named; the deploy returns (a test that blocks on the pipe is killed by the suite's limit, which is the failure); no content of the linked file in the snapshot. | `stat()` / `is_file()` instead of `lstat`: the pipe or the link is followed | F |
| G. Failed copy leaves nothing half | `test_a_failed_copy_is_named_and_leaves_no_partial_file`: `shutil.copy2` replaced in the loaded module by one that writes half and raises `OSError`; the name is in the list, the target is not in the snapshot. | partial target not removed | G |
| H. A vanished entry is not a loss | `test_an_entry_that_vanishes_during_the_walk_is_not_named`: the copy function in the module removes the source then raises `FileNotFoundError`; `not_copied == []`, `ok`. | every `OSError` named (the ENOENT branch removed) | H |
| I. Names in the record, nothing else | `test_the_names_of_what_was_not_copied_are_escaped_cut_and_relative`: an unreadable file whose name holds `\xff` and a newline, one of 300 characters, 25 unreadable files: names are `\xNN`-escaped, cut at 200, at most 20 listed and the count is 25; the record holds no home path, no host and none of the file's content (the existing `scan()` of the secrets runs on the new record text, with the made-up secrets the world already uses). | `named()` returning `str(path)` (absolute) | I |
| J. The verdict table | `test_a_failed_comparison_wins_over_not_run`: file 3 unreadable and a copied file changed after the snapshot (a stub for `results-check` or the real one on a changed file): `failed`. And the `2` and missing-tool rows: `not-run`. | `failed` branch mapped to `not-run` when `not_copied` is non-empty | J |
| K. The record keys | the existing key-list test keeps its top-level list; a new assertion on `checks`: keys are exactly `public_check`, `downtime_seconds`, `results_check`, `not_copied`, `not_copied_count`; with group `nothing` both new keys are `null`. | `not_copied` written at the top level | K |
| L. `README.md` agrees | the README test already runs the commands; `README.md` rows of "The record" and `results-check` are updated to the same words (point below). | not a mutation: the README test and the review check the text | |

Every mutation row is checked by `seen_to_fail_deploy.py <name>` before the build is called done; the run takes
minutes per row, so it runs detached as the file's header says. The tests of rows A to K use stubs only.

## Documents the build also touches

- `infra/prod-server/README.md`: "The record" paragraph names `not_copied` / `not_copied_count` and the `not-run`
  rule; line 69 (the snapshot step) says that what could not be copied is named and makes the check `not-run`; the
  `results-check` row says the old folder is a snapshot that names what it left out.
- `STATUS.md`: AP-53 moves; `last_updated` bumped. `CHANGELOG.md` one line.
- Grep for `results_check`, `not-run`, `downtime_seconds` and `snapshot` over `STATUS.md`, `docs/`, `board/` and the
  service READMEs, per rule 7. Found today outside `runs/`: only `infra/prod-server/deploy` reads `downtime_seconds`;
  nothing in `services/web` reads the `checks` object, so the page's `/deploys` shows two more fields and breaks
  nothing. The builder confirms the grep and records what it found.

## What this does not do

- It does not make the deploy refuse or roll back because something was not copied. The record says `not-run` and names
  the paths; the deploy's health gate is unchanged (AP-24's decision).
- It does not change `results-check` (AP-45's work, merged), `downtime`, `public-check`, or the runner. No new files
  under the results folder.
- It does not compare an empty folder (the snapshot makes folders only for the files in them; `results-check` does not
  look for empty ones). A deleted empty folder is not caught; the ticket does not ask for it.
- It does not check what a link or pipe *held*; it names it.
- It does not read anything from the live show's results or run against it. The first real deploy after the merge is
  the live proof, and AP-46 records it.
- It does not decide whether a named path is a problem: a human reads the record. A real runner that starts writing
  links or pipes into its results would make every deploy `not-run` until the runner or the skip list changes; that is
  the visible, intended result.

## What would make me revisit this

- `results-check` skip list changed on `main` before the merge (check C reads both, so it fails first).
- The runner begins to write pipes, links or `.sock` files into `results/`.
- The record's size limit (1 MB log, `RECORDS_BYTES`): 20 names of 200 characters is at most 4 KB per record, in bounds.

## For the decider (open choices, with the one taken)

- `not-run` and not `failed` when a file could not be copied and the rest matches: `failed` says a loss was found,
  and none was; `not-run` says the comparison was not whole. The ticket allows both.
- `results-check` still runs when something was left out, so a loss in the copied files is still `failed`.
- Duplicate three constants instead of a shared module: see "The agreement".

## Blockers

None. No money, account, licence or rule change. No container, no show.
