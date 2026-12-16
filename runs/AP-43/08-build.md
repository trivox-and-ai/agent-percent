---
ticket: AP-43
stage: build
role: developer
result: done
commit: 18fb5ab
model: sonnet
tokens_out: total 67550 (and the downtime round, not counted)
started: 2026-12-16
ended: 2026-12-16
---

# Build, second pass: CI failed on 7f47eac

## Summary

CI failed in `test_every_command_of_the_readme_is_run_clean_or_listed_with_its_reason` (FileNotFoundError, the working
directory `<home>/show/agent-percent`). Fixed, and the kind of fault fixed with it.

## The kind of fault

**A test that depends on the machine it runs on, outside its own temporary folder.** The test built a temporary home
and passed it to the commands as `HOME`, but the Python side expanded `~` with `os.path.expanduser`, which reads the
home of the process, not the test's. So the `cd ~/show/agent-percent` rule and the `assign` rule (`U=~/.config/...`)
resolved to the runner's real home.

- On CI that folder does not exist: FileNotFoundError.
- On this server it exists, and it is the live show's checkout. The lines after the `cd` (`git status --porcelain`, and
  every relative `services/runner/show ...`) ran with that checkout as working directory. They only read, so nothing
  was harmed, but the test passed here for the wrong reason and could have run a README command inside the live show.

Why it was possible: the check "no private text in the output" looked at output only; nothing checked where a command
ran or what path it named, and the test passed on the one machine where the stray path existed.

## The fix

- `expand_home(text, home)`: `~` and `$HOME` mean the test's home, used for `cd`, `assign` and the check.
- `paths_outside(command, cwd, root, variables)`: the working directory, and every absolute path a command names after
  expansion, must lie under the temporary folder (only `/dev/null` and `/proc/` are allowed). The run asserts it before
  each command executes.
- New test `test_every_command_runs_and_names_paths_inside_the_temporary_folder_only`: the guard itself against
  broken inputs (the real home as working directory, a path under another user's home, `/etc/passwd`, an unrelated
  folder), every README command checked as the run test sees it, and `Path.home()`, `os.path.expanduser('~')` and
  `os.environ['HOME']` read in a subprocess with the test's environment, all equal to the temporary home.

Seen to fail: with the `cd` expansion put back to `os.path.expanduser` and HOME set to an empty temporary folder, both
the run test and the new test fail ("working directory <empty home>/show/agent-percent ... reaches outside the
temporary folder"); restored, both pass.

## The other members of the kind

- `test_checks.py`: every script ran with the test's HOME but inherited the caller's working directory. Now
  `cwd=self.home`. No other outside path (stubs, settings, calls are all under the temporary root).
- `test_show_checkout.py`: the subprocess environment was filtered to PATH, LANG and TMPDIR, so HOME was missing for
  the `git` helper and the program could fall back to the real passwd home (git's global config was already pointed at
  a temporary file). Now HOME is the class's temporary folder. `run_script` already set HOME and the checkout, the
  config and the origin all under the temporary root; the `/proc/<pid>` reads are of processes the test started.
- `test_readme_commands.py` `git()` helper: already had HOME set to the temporary folder.

## Results

Three files (`test_checks.py`, `test_show_checkout.py`, `test_readme_commands.py`), run with `nice`:

- as the user, on this server: 50 tests, OK
- with HOME an empty temporary folder (as CI sees it): 50 tests, OK

The live service, `~/show`, port 8018 and the lab container were not touched or read.

## Two faults of `downtime` (from the tester's notes on 7f47eac)

- The "still down" message printed an empty number when the first sample of the log was already down (`total` was
  never set) and "1 outages". It now prints `total + 0` and "1 outage" / "N outages".
- A blank line, or CRLF line endings, made the log "not a probe log" (exit 2). A trailing carriage return is now cut
  and an empty line skipped; a line that really is not a sample still exits 2.

Each has a test in `test_checks.py` (`test_the_still_down_message_has_a_number_and_the_right_plural`,
`test_a_trailing_blank_line_and_windows_line_endings_are_read`), both seen to fail on the old script first. The
success line ("1 outages" there too) is unchanged: its wording is asserted by the README's checks.

After this change, the three files: 52 tests OK as the user, 52 tests OK with an empty temporary HOME.
