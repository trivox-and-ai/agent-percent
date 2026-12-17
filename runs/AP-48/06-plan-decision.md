---
ticket: AP-48
stage: plan-decision
role: decider
result: approved-with-conditions
commit: bd5be902e56ee29e5afc7b3e8435346cc8c0b8a9
model: opus
tokens_out: total 73385
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Approved with seven conditions. The plan names the kind of fault, not only the case: a file is visible under its
final name before it is whole, and a leftover temporary file has a name a reader picks up. It lists every file the
monitor writes and one helper, `write_whole`, covers the three call sites. It says what it cannot prove. Four things
are wrong or too weak. The way the tests stop a write can miss the helper's own write and pass with nothing stopped.
The plan says `cap()` deletes a leftover `.tmp`, but it does so only when the folder is over its cap. A killed
`file-requests` leaves a half request in `admin/requests/` that the next run trusts, which is this same fault. Test 6's
broken version cannot happen.

## What was done

I read the ticket, `runs/AP-48/04-plan.md`, `runs/AP-48/05-compliance-plan.md`, `infra/monitor/monitor.py` (at
`save_state`, `write_hold`, `outbox`, `file_requests`, `open_request`, `history`, `cap`, `trim_readings`, `run`,
`round` and `brief`), the class list of `infra/monitor/test_monitor.py`, the runner of `infra/monitor/seen_to_fail.py`,
`.gitignore`, the AP-24 ticket and `runs/AP-24/08-pm.md`. I did not write the proposal. I ran nothing but `grep` and
`sed`.

## Evidence

- **The kind of fault is named, and so is its second form.** The plan's table covers every write in `monitor.py`:
  `write_text` at 400, 668, 896, 965, 1076 and 1157, `write_bytes` at 1120, and the appends at 366, 891, 1023 and
  1069. I found no write that the table leaves out.
- **The tests could pass with nothing stopped.** The plan stops a write by replacing `Path.write_text` and
  `write_bytes` "for one name". With the fix, the write goes to `alarms-public.json.tmp`, not to the final name. If
  "one name" means the final name, the stop never fires, the previous file stays whole and the test passes without
  testing anything. The same thing happens if `write_whole` writes with `open()` or `os.write` and never calls
  `write_text`. The tests on `main` (1, 3, 4) would still fail correctly, so seeing them fail there does not catch this.
- **`cap()` is not a clean-up of leftovers.** At lines 1093 to 1100 it deletes `*.tmp` only while the folder is over
  `cap_mb`, and only at the top of the state folder. A leftover from a kill stays when the folder is under its cap. For
  `alarms-public.json` and `state.json`, the next round's write reuses the same temporary name and renames it, so the
  leftover goes. An outbox leftover `<key>.md.tmp` stays until that condition is written again, which may never happen
  (compliance note 1). Test 5 relies on "or `cap` does", which is wrong.
- **A raised `OSError` is not a kill.** `write_whole` removes its temporary file when the write raises. A kill skips
  that step. The plan's tests raise, so they test the clean-up path. They do not test what a kill leaves behind,
  which is what the ticket is about.
- **`admin/requests/` has the same fault.** The plan says nothing reads the file before `file-requests` ends. A
  killed command never ends. At line 965 the request is written in place, and the outbox text is moved to `filed/`
  only afterwards (line 966). A kill between the two leaves a half request under its final name, with the outbox text
  still waiting. On the next run, `open_request` (line 974) reads that half file. If its frontmatter got as far as
  `status: open`, the outbox text is moved to `filed/` as "already open", so the half request is the one that counts.
  If not, line 961 keeps the text in the outbox for the rest of the day because "a file of that name exists". Both
  times a later reader trusts a half file. The plan's worry about a stray `.tmp` in a tracked folder does not hold up:
  `write_whole` removes it on an error, a kill leftover named `*.md.tmp` does not match the `*-server-*.md` glob, and
  commits name explicit paths (RULES 5).
- **The hold markers and the appends are rightly left alone.** AP-22 and AP-24 test whether the markers exist and
  never read their text. The appends never empty a file, and `history` and `measure` already drop a torn last line.
- **Test 6's broken version is impossible.** "A `.tmp` left in the show's results folder when the folder is read-only":
  no temporary file can be made in a read-only folder, so this mutation cannot produce the stray file the test looks for.
- **`seen_to_fail.py` catches a stale mutation.** Line 192 asserts that each mutation's text appears exactly once.
  If AP-24 changes the same lines, the run stops instead of passing quietly.
- **The overlap with AP-24 is small.** AP-24's ticket expects at most a `brief` line in `monitor.py`. That function is
  separate from `round`, `outbox`, `save_state` and `file_requests`.

## Decision

Approved. These conditions bind the build and the tester:

1. **A stop that is seen to fire.** The test stub stops every write of the file under test, whatever name it goes to
   (the final name or its temporary name), at the level that `write_whole` really uses. It counts how often it fired,
   and each of tests 1 to 5 asserts that it fired at least once. One extra `seen_to_fail.py` mutation, in which
   `write_whole` writes by a method the stub does not intercept, has to make those tests fail on the assertion that
   the stub fired.
2. **A kill, not only an error.** Tests 1, 2 and 3 each get a kill case. A half `<name>.tmp` is put in place the way a
   kill leaves it (no clean-up), next to a whole previous file. The test then checks that the final file is the
   previous one, byte for byte, until the next write. After the next write, the final file is the new one and whole,
   and for the state folder no `<name>.tmp` remains. Test 5 does not rely on `cap()`. The build record corrects the
   plan's sentence about `cap()`.
3. **Outbox leftovers (compliance note 1).** A `<key>.md.tmp` left in `outbox/` is either deleted by named code with a
   test (for example `file-requests` or the round deletes `outbox/*.md.tmp` older than one round), or the build record
   says that it stays until the same condition is written again, that no glob reads it and what it costs. The builder
   chooses and records why.
4. **`admin/requests/` through `write_whole`.** `file_requests` writes the request file with `write_whole`. A test
   stops that write half-way and shows that no file is under the final name, the outbox text is still waiting, and the
   next `file-requests` run files the whole text. The test must be seen to fail on `main`'s in-place write (a
   `seen_to_fail.py` mutation). The test folder is temporary and is not tracked (compliance note 2).
5. **Test 6: a real broken version or none.** Either test 6 gets a mutation that can actually happen and that it is
   seen to fail on, or it is dropped and the reasons for the unchanged files live only in the build record (the
   ticket's item 2 allows that). The build record copies the plan's table, corrected by conditions 2 to 4.
6. **Seen to fail, quoted.** Tests 1, 3 and 4 (and the new test from condition 4) are run against `main`'s
   `monitor.py` before the helper exists, and their failure lines are quoted in the build record. All new mutations go
   into `seen_to_fail.py`. Its full run, in the background, ends with every mutation caught, and the build record
   quotes its last lines. All of `test_monitor.py` passes. No test output and no log line prints a request's text
   (compliance note 2).
7. **Merging beside AP-24, and the tester.** Whichever of AP-48 and AP-24 merges second merges `main` in, then runs
   `test_monitor.py` and `seen_to_fail.py` again on the merged tree before it merges. The tester runs at least one case
   of their own with a second process: a reader that reads `alarms-public.json` in a loop while rounds run in a
   throw-away folder. They report how many torn reads they see on `main` and on the branch. If `main` shows none, the
   record says the tear was not reproduced and does not count that run as proof.

## What this decision cannot see

- **Machine crashes.** Without `fsync`, a crash or power loss can still leave a zero-length file. The plan says so and
  gives a reason (the file is rewritten every minute). I accept that and do not make it a condition.
- **The live server.** No test runs on the production side. AP-46 is the first time the real state folder is used.
