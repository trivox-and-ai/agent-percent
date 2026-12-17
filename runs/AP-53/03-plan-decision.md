---
ticket: AP-53
stage: plan-decision
role: decider
result: approved-with-conditions
commit: da79ddfcacb2df61ca1284889d4a77824ca462a9
model: opus
tokens_out: total 95612
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Approved, with nine conditions. The plan's rule is right: `snapshot()` accounts for every entry it meets, and a
comparison of less than the results is never `ok`. Its account of today's code holds against `da79ddf`, and a run
in this clone confirms three of its rows. One row is wrong, and the build must fix it. A **large** unreadable file
is not "named if the link fails". The hard link succeeds, because the deploy owns the file, so `results-check` reads
the link and says `FAILED unreadable`. The same fault would give `not-run` for a small file and `failed` for a large
one (condition 2). The skip lists have to agree in behaviour, not only in their constants (condition 1).

## What was done

- Read `CLAUDE.md`, `RULES.md`, `docs/workflow.md`, the opening of the `finish` skill, the rolling-release decision
  (`497f074`; it is not on this branch's history, so it was read from that commit), the ticket, the plan and the
  compliance record.
- Read `snapshot()`, `open_regular()`, `record()` and `switch_and_check()` in `infra/prod-server/deploy`, all of
  `results-check`, `World` and the snapshot test in `test_deploy.py`, the mode-000 guard in `test_checks.py`, and the
  runner of `seen_to_fail_deploy.py`.
- Ran `test_checks` in the clone: 58 tests, OK. Ran `test_deploy.Records` and `test_deploy.TheDeploy` (stubs, no
  container) as well: 15 tests. The first run gave 2 failures and 1 error, and I did not capture their names. A second
  run of the same 15 tests on the same tree passed in 188 s. These tests depend on timing and can fail when the machine
  is under load. That is older than AP-53 (see "For the pm").
- Loaded today's `deploy` by path in a scratch folder (outside the clone), ran `snapshot()` on a made-up results
  folder, then ran `results-check` on the copy. Nothing touched the live show.

## Evidence against `da79ddf`

A scratch results folder held five entries: `films/1/a.json` (mode 000); `locked/b.json` inside a mode-000 folder; a
top-level **file** `in`; a 9 MB sparse `big.bin` (mode 000); and readable `best.json` and `story.jsonl`. Today's
`snapshot()` copied `best.json`, `big.bin`, `films`, `films/1` and `story.jsonl`:

- `films/1/a.json` was left out without a word (plan row 3, the ticket's row). An empty folder `films/1` was left behind
  because `mkdir` runs before the copy.
- The folder `locked` was hidden by `rglob` (row 7).
- The top-level file `in` was left out by `relative.parts[0] == "in"`, while `results-check` compares a file `in` (row 17,
  the ticket's last DoD item). Confirmed.
- `big.bin` was hard-linked although no one can read it, and `results-check` said `FAILED unreadable: big.bin`. Plan
  row 2 does not cover this (condition 2).

The plan's other claims hold. `results-check` skips with `skipped(name, folder)`: top-level names of any type, the
folder `in` only when it is a folder, and the suffixes only for entries that are not folders. `open_regular()` already
exists in `deploy`. The only mode-000 guard is in `test_checks.py` (it fails when run as root). Under
`seen_to_fail_deploy.py`, a mutated run that runs past `MUTATION_SECONDS` counts as caught. Nothing under `services/`
reads `checks`: `/deploys` serves `deploys.json` as `application/json`, so the two new fields are JSON-escaped there.

## Decision

Approved with conditions. They bind the build. The conditions marked **(tester)** are the ones the tester runs or
checks in its own clone. The notes of `02-compliance-plan.md` bind the build too.

1. **(tester) One skip rule, compared by behaviour.** `deploy` gets a function `skipped(name, folder)` with the same
   meaning as the one in `results-check`, including its three quirks. A top-level `watched` that is a folder or a link
   is skipped. `in` is skipped only when it is a folder. A link or pipe named `x.log` is skipped. Check C loads
   `results-check` by path (`SourceFileLoader`, as `World.load` loads `deploy`) and asserts three things. The three
   constants are equal. Both functions give the same answer on a table of at least the names of rows 15 to 20, each as
   a file, a folder and a link, at the top and one level down. `snapshot()` copies exactly the expected set. Comparing
   the constants alone does not count. The broken version adds a row to `seen_to_fail_deploy.py`: `deploy`'s function
   skips `in` whatever its type.
2. **(tester) Unreadable means unreadable, small or large.** `snapshot()` opens every regular file it means to keep
   with `O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC` and checks `S_ISREG` with `fstat`, as `open_regular()` and
   `results-check` do. A file is copied or linked only after it opens. A large file that does not open is named, not
   linked, and so is a small one. `ELOOP` (an entry replaced by a link after the listing) is named. Only `ENOENT` and
   `ENOTDIR` count as gone. There is a new test with a mode-000 file over `SNAPSHOT_COPY`: lower the limit through
   `world.load(SNAPSHOT_COPY=...)`, or use a sparse file. The test expects `not-run` and the name. Broken version: the
   open check skipped for linked files.
3. **(tester) The mode-000 cases mean something, or they fail.** Each test that relies on a mode (A, E, I, J,
   condition 2) does three things. It fails, never skips, when `os.geteuid() == 0`, as `test_checks.py` does. Right
   after the `chmod`, it asserts that opening or listing really raises `PermissionError`, so a filesystem that ignores
   modes fails the test instead of passing it. It restores the mode with `addCleanup`, so the temporary folder can be
   removed.
4. **(tester) Every stub counts its firings.** Checks G and H replace the copy function in the loaded module. The
   stubs count how often they fired, and the tests assert that count, as the `finish` skill asks. The stubs patch
   whatever function the build really copies through (after condition 2 that may not be `shutil.copy2`).
5. **(tester) No test can hang the suite.** Check F runs `snapshot()` with a deadline of its own, for example a worker
   thread joined with a timeout and a cleanup that opens the pipe's other end. The failure is then an assertion and not a
   hang. The suite has no per-test limit outside `seen_to_fail_deploy.py`, and a tester running the plain suite must not
   be left waiting.
6. **(tester) A record holds names only, under the results folder.** Check I stays as planned. Its broken version
   (`named()` returns `str(path)`) must fail. The tester also reads one record from check A. It must hold no path
   outside the results folder, no file content and no error text. The tester checks the deploy's printed lines in the
   same way (compliance note 3). The build writes down where the names are printed, if anywhere.
7. **The record says what a rollback holds.** When the snapshot was taken but the deploy rolled back, `results_check`
   stays `null`, as today, and `not_copied` keeps what the snapshot left out. The README's "The record" paragraph says
   so, and one assertion in an existing rollback test pins it. With group `nothing`, both new fields are `null`, as the
   plan says.
8. **Merge order with AP-46: nothing waits.** The first live deploy (AP-46) goes ahead without AP-53, as the pm's
   comment and the rolling-release decision allow. The runner writes no unreadable files today. If AP-46 or any other
   change to `infra/prod-server/` reaches `main` first, the builder merges `main` before `finish`. It then runs
   `test_deploy.py`, `test_checks.py`, `test_readme_commands.py` and every new mutation row again, and records the
   rerun. Neither the build nor the tester runs anything against the live show. With a rolling release, AP-53 goes live
   by itself. The first deploy that runs the new code is the one **after** the deploy that installs it, because the
   running process keeps the old code. The close stage points to the first public record that carries `not_copied` as
   the live evidence. If no such record exists yet, the close stage says so.
9. **(tester) Every broken version is seen to fail.** The build adds one row to `seen_to_fail_deploy.py` for each of
   checks A to K and conditions 1 and 2. Each row uses the exact-text replacement that the runner asserts occurs once.
   The build record lists each row with the test that failed. The tester runs those rows by name (detached, as the file
   says) and lists their output.

## Answers to the planner's three questions

- **`not-run` or `failed` for what was not copied: `not-run`, as the plan says.** `failed` means a loss was found; here
  none was, and the record shows why the comparison was not whole by naming the paths. The plan's table keeps `failed`
  above `not-run` when the copied part shows a loss, and that is right. With condition 2, the same fault gets the same
  word whatever the file's size.
- **Copied constants with an equality test, or a shared module: copied, with the test of condition 1.** A shared
  module would make `deploy` import a sibling file from a checkout that `deploy` itself switches during the run, which
  is a coupling with no gain. Equal constants are not enough, though: the two lists disagreed through the predicate
  (`parts[0] == "in"`), not through the constants. So the test compares the two functions' answers.
- **The other places it touches: accepted as listed.** These are the deploy README (the record paragraph, line 69 and
  the `results-check` row), `STATUS.md`, `CHANGELOG.md` and the rule-7 grep. `seen_to_fail_deploy.py` comes on top of
  these, and the plan names it in its checks. Add the README note of condition 7. Do not touch `results-check` or its
  docstring: AP-45 owns them and the plan rightly leaves them alone. Nothing in `services/web` changes.

## Options I did not choose

- Sending the plan back for row 2. The fix is local to the copy step, and condition 2 says what it must do.
- Making the deploy roll back, or raise an alarm, when something was not copied. The ticket asks for an honest record,
  not a new gate, and AP-24's health gate is the gate.

## What would make me revisit this

- `results-check`'s `skipped()` changes on `main` before the merge (condition 1's test fails first).
- The runner starts to write links, pipes or files it cannot read into `results/`.
- AP-46's live record shows `results_check` other than `ok` for a reason this plan does not name.

## What this decision cannot see

The live show's results folder (it was not read, by design). Whether some filesystem on the server ignores modes:
condition 3 turns that case into a loud failure, not a silent pass.

## For the pm (not a condition of this build)

- `test_deploy.Records` with `TheDeploy` failed once in this clone (2 failures, 1 error), then passed unchanged on a
  second run. The likely cause is timing under load from parallel agents. The builder and the tester name any such
  failure and run it again alone. A test that only passes on a second try is still worth a ticket.

- A file over `SNAPSHOT_COPY` is hard-linked, so the "copy" shares its inode with the live file. A change made in place
  to a large file, or a large `.jsonl` that grows in place, is invisible to `results-check`: both sides change together.
  This is older than AP-53 and is not in its ticket. It is worth a Bug ticket if the runner ever keeps large results
  files.
- `results/updating` is written after the snapshot and removed only after `results-check`. A marker left behind by a
  failed deploy would be copied and then rewritten, which reads as `changed: updating`. The marker is not on the skip
  list. Worth a look when AP-46 shows the first live records.
