---
ticket: AP-45
stage: plan-decision
role: decider
result: approved-with-conditions
commit: d992598b24f28a7c8cbae8515f824154c93fb4c0
model: opus
tokens_out: total 116555
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Approved again, with fifteen conditions. This second look was asked by condition 9 of `06-plan-decision.md`, which
AP-24's merge tripped (`07-pm.md`). The plan still holds against `main`: AP-24 changed none of the four scripts, and it
reads them in ways that the plan's design leaves working. The build has to do three more things:

- **Keep AP-24's reader and its test.** `deploy` reads the number at the start of `downtime`'s first line. Its test
  asserts the plural fault (`in 1 outages`). That assertion changes with row 2, and a new test makes sure the reader
  still gets the number.
- **Classify the deploy's README spans.** AP-24 added about twenty inline spans to the README. Row 12's reader will read
  them, and each one needs a rule.
- **Meet today's finish skill.** The plan does not list every file the four scripts read, and it does not test those
  files with undecodable bytes, another shape, a folder, a pipe or a link to nowhere. Condition 12 lists them with the
  cases. Three of them hang or leak today: a pipe makes `downtime`, `public-check` and `show-log` wait forever; a folder
  makes `downtime`'s `awk` print its path; and a file name that does not decode makes `results-check` end in a
  traceback.

Of the ten earlier conditions, 1, 2, 3, 5, 6 and 8 stand. 4, 7, 9 and 10 change. None falls.

## What was done

I read `CLAUDE.md`, `RULES.md`, `docs/workflow.md` and the first part of `.claude/skills/finish/SKILL.md` (as changed
today). I read the ticket, `04-plan.md`, `05-compliance-plan.md`, `06-plan-decision.md` and `07-pm.md`. On `main` (the
clone's `base`, 5791ff1, an ancestor of d992598, so the clone holds it) I read the four scripts and the AP-24 diff on
`infra/prod-server` from 97516cc. In `deploy` I read `snapshot`, `Probe`, `tool` and the check calls (lines
1027-1039). I also read the uses of the checks in `test_deploy.py`, `test_deploy_live.py` and
`seen_to_fail_deploy.py`, the `RULES` of `test_readme_commands.py` and its reader, and the README's inline spans
(listed with a script). I searched `services/`, `infra/`, `tools/`, `.github/` and `.claude/` for other readers of
`outages`, `seconds down` and the four names. I ran no script, no test, nothing against the live show, and nothing that
prints the machine's name. I did not write the proposal.

## Evidence against `main`

- **The four scripts are unchanged** from the plan's base. AP-24 added `deploy`, its units, `test_deploy.py`,
  `test_deploy_live.py`, `seen_to_fail_deploy.py`, six `RULES` lines and about 125 README lines.
- **`downtime`.** `deploy` (line 1031) runs it on its own probe log and keeps the first stdout line, cut to 200
  characters (`tool()`, line 931). It then takes `re.match(r"(\d+) seconds", line)`, and only when the exit code is 0.
  The plural fix changes a word after the number, so this reader keeps working. But `test_deploy.py:1249` asserts
  `^[1-3] seconds down in 1 outages`, which is the fault itself. That test will fail after row 2 and must change with
  it. No test checks that the deploy's record gets a number for `downtime_seconds`. A fix that reworded the line's start
  would set the field to null without a single test failing. The probe writes `time.strftime('%H:%M:%S')` in local
  time, once a second, so the summer-time step of condition 3 happens in the deploy's own log too.
- **`results-check`.** `deploy` (line 1036) runs `results-check <snapshot> <live results>` and reads only the exit code
  (0 ok, 1 failed, anything else not-run). The snapshot is taken before the restart, and the new show keeps writing the
  live folder. So "old is the start, new may move" is right for the deploy as well as for the README's cutover.
  Condition 1's reading holds. Nothing reads the `ok:` line.
- **`public-check`.** `deploy` runs it with `SHOW_ENV` set to `~/deploy.env`, a file that `deploy install` writes, and
  reads a line of exactly three digits. `test_deploy.py:720` asserts the call's form. The world in `test_deploy.py`
  copies only the files in `CARRIED` (line 48). If `public-check` needs the plan's new `public-name` helper and the
  helper is not carried, the world's `public-check` silently says `name not set`. The record then holds null, and no
  test notices, because none asserts `checks.public_check`.
- **`show-log`** is not run by the deploy. `show-checkout` only names it in a message.
- **The README.** It has 119 distinct inline spans and still no fenced block. AP-24 added commands that a reader runs
  (`systemctl --user disable --now agent-percent-deploy.timer agent-percent-monitor.timer`, line 162). It added
  commands it only names (`deploy auto`, `deploy install`, `git ls-remote`,
  `git diff --no-renames --name-only -z`, `docker image prune --filter label=agent-percent.project=1`,
  `monitor.py allows-build`, `show start`, `show stop`). It added fragments with a space that are not commands
  (`--filter label=agent-percent.project=1`, `X-Agent-Percent: page`, `{"updating": true}`). And it added one-word
  spans that are executables (`deploy`, `downtime`, `public-check`, `results-check`, `show-checkout`,
  `services/runner/guard`). Under condition 7's rule, only the one-word non-executables pass on their own. Every other
  span needs an entry.
- **Files the scripts read, as they are today:**
  - `downtime` checks `[ -r "$1" ]`, which a folder and a pipe both pass. On a folder, `awk` prints a warning that
    names the path. On a pipe with no writer, it waits forever.
  - `public-check` and `show-log` read the settings file with `sed`, so a pipe makes them wait.
  - When `show-log` has no name, it prints the journal unfiltered (`cat`). Its settings file is the policy of a filter
    that guards what goes on air. The skill says that for such a file, missing means deny.
  - `results-check` walks the old folder with `rglob` and `is_file()`. A pipe, a socket or a dangling link in the old
    folder is skipped without a word. A symlink is followed out of the folder. A file name that does not decode as
    UTF-8 is printed with `print()`, and a name with surrogates ends in `UnicodeEncodeError`. The runner makes no
    links and no pipes in its results (searched `services/runner`), so none of these is something the show writes.
- **Outside AP-45:** `deploy`'s `snapshot()` also uses `rglob` and `except OSError: pass`. An unreadable file or folder
  in the live results is therefore left out of the copy, and `results-check` then has nothing to compare. That is
  AP-24's code, and this ticket does not change `deploy`. It goes to the pm as a finding (see the end).

## Decision

Approved with conditions. They bind the build and the tester. The conditions of `06-plan-decision.md` are numbered
the same here.

1. **Stands.** Row 4 is judged the right way round, as worded in `06`. Checked against AP-24: the deploy's old folder
   is the snapshot taken before the restart. Add: `new/best.json` and `new/story.jsonl` count only when they are
   regular files (condition 12).
2. **Stands.** Unreadable folders as well as files: `FAILED unreadable: <relative name>`, exit 1, no error text.
3. **Stands.** Clock steps are taken from differences, not by clamping, with a one-hour step and a step of exactly
   12:00:00 among the tests. The deploy's probe log is in local time, so the summer-time step is real there too.
4. **Changes.** The public-name helper fails closed for **every** shape, not only when it is missing. It may be missing,
   a folder, a pipe, a link to nowhere, undecodable bytes, or another shape: for example, it runs but prints a line that
   is not a host name, or prints nothing. In each case:
   - `public-check` says `name not set`, exits 2 and calls `curl` zero times;
   - `show-log` exits 2, prints no journal line and calls `journalctl` zero times;
   - stdout and stderr hold no path of the home folder;
   - each case ends within its bound (condition 12).

   A `.` of the file fails the pipe case (it waits) and the garbage case (the shell prints its error with the path). A
   small program that prints the names, one per line, which the callers run with stderr discarded, passes them all.
   That is the recommended form. The broken versions are a bare `.` and a helper whose output is not checked.
5. **Stands**, with one addition. Every name of the `AGENT_PERCENT_HOST` list must be a host name: letters, digits,
   dots and hyphens, starting with a letter or digit. A list that holds anything else counts as not set, in both
   scripts. CR, quotes and spaces are cut first, as row 7 says. Test it with a name that holds bytes outside ASCII.
   Broken version: no check of the names (`curl` is called with the bytes).
6. **Stands.** The `uname` guard against an empty name.
7. **Changes.** The reader reads inline spans, fenced blocks and indented blocks. Each must match `RULES`, `PROSE` or
   the one "not a command" rule of `06`: a single word with no space that is not an executable under
   `infra/prod-server/` or `services/runner/`. The README as it is on `main` must pass, so `PROSE` gets an entry, with
   its reason, for each of these:
   - every one-word span that names an executable (`deploy`, `downtime`, `public-check`, `results-check`,
     `show-checkout`, `services/runner/guard`, ...);
   - every command the README only names (`deploy auto`, `deploy install`, `git ls-remote`,
     `git diff --no-renames --name-only -z`, `docker image prune --filter label=agent-percent.project=1`,
     `monitor.py allows-build`, `show start`, `show stop`, `show think`, `show-checkout --move-from`, ...);
   - every fragment with a space that is not a command, matched by its exact text and never by a pattern that starts
     with a punctuation sign (`--filter label=agent-percent.project=1`, `X-Agent-Percent: page`,
     `{"updating": true}`, ...);
   - the line-162 command `systemctl --user disable --now agent-percent-deploy.timer agent-percent-monitor.timer`,
     kind `silent`, reason "it stops units; never run here". It is never run.

   The lists above come from reading the README. The test decides: an unlisted span fails it. The README reader also
   gets the shapes of condition 12. If the README is missing, a folder, a pipe, a dangling link, or bytes that do not
   decode, the test **fails** with a plain message. It must not pass with no commands, and it must not wait. Broken
   versions: 12a to 12d of the plan, the `journalctl` span of `06`, and a reader that reads only indented and fenced
   lines, which makes the `deploy install` span pass unread.
8. **Stands.** The line-argument test counts calls.
9. **Changes.** The trip is decided here, so this record resolves it. The build record lists every broken version with
   its failing test line and the pass of the new code. That means those of the plan, of `06`, of this record, and
   (i) to (v). All of `test_checks.py`, `test_readme_commands.py`, `test_show_checkout.py` and `test_deploy.py` must
   pass in the builder's clone and in the tester's. `test_deploy_live.py` is not run: it starts real units. Before the
   merge, run `git diff 5791ff1..origin/main` on `infra/prod-server` and on `.claude/skills/finish/SKILL.md`. If that
   diff changes one of the four scripts, `deploy`'s lines that call them, the tests of either, the README test's
   `RULES`, or the skill's first paragraph, bring the plan back to a decider and do not merge.
10. **Changes (clarified).** The tester's run of the new filter over a real `journalctl --output=short` of its own
    transient unit stays extra evidence, not a proof of any Definition-of-Done item. It prints counts only, as in `06`.
    If the tester's own permissions do not allow `systemd-run --user`, the test record says so, and that is not a
    failure. The Definition of Done is proved by the stub tests alone, and the tester runs those in its own clone.
11. **New: AP-24's reader keeps working.**
    - The first line of `downtime` still starts `<seconds> seconds down in <n> outage(s), ...` on stdout, with exit 0.
    - `test_deploy.py:1249` changes to `^[1-3] seconds down in 1 outage,`. The comma makes sure that `outages` no
      longer matches.
    - A new test in `test_deploy.py` runs the real `downtime` on logs with 0, 1 and 2 outages. It takes the first line
      as `tool()` does and applies the pattern that `deploy` holds, read from its source the way line 720 reads the
      `public-check` call. It asserts the expected seconds each time.
    - Broken versions: (a) `downtime`'s line reworded so that it no longer starts with the number, which fails the new
      test; (b) row 2 left out, which fails the changed line 1249.
    - `deploy` itself is not changed.
12. **New: every file the code reads, in every shape.** The plan adds this list. For each file below, the tests feed:
    - bytes that do not decode as UTF-8;
    - content of another shape;
    - a folder;
    - a pipe with no writer;
    - a link to nowhere.

    In every case the result must be the one given below. Each case ends within a bound that the builder sets from the
    time a normal run of the script takes on this machine, measured and written in the build record. The bound is at
    least 5 s, and the case fails if the script is still running when it runs out. No traceback may appear, and the
    leak check of the test base applies to every case.

    | Script | File | A file that cannot be read, or has the wrong shape, gives |
    |---|---|---|
    | `downtime` | the log | the usage line, exit 2, no path (`-f` and `-r`, not `-r` alone); undecodable bytes in a line: `not a probe log`, exit 2, nothing quoted |
    | `results-check` | each entry of the old folder | a non-regular entry (a pipe, a socket, a symlink of any kind, a dangling link) outside the skipped places: `FAILED not a regular file: <name>`, exit 1, never followed or opened; skipped places are not read, whatever they hold |
    | `results-check` | each twin in the new folder | anything but a regular file: `missing in the new folder: <name>` |
    | `results-check` | `old/best.json`, `new/best.json`, `new/story.jsonl` | as conditions 1 and 12: undecodable bytes in `best.json` mean "not a JSON object"; an undecodable line of the story is skipped; a non-regular `new/best.json` is "not in the new folder" |
    | `results-check` | file names | a name that does not decode is printed with its bytes escaped (for example `backslashreplace`); one changed and one unchanged case |
    | `public-check`, `show-log` | the settings file (`SHOW_ENV`, `~/show.env`, and `~/deploy.env` as the deploy passes it) | `name not set`, exit 2; for `show-log` no journal line and zero calls (condition 14) |
    | `public-check`, `show-log` | the helper | condition 4 |
    | `show-log` | the journal's and `systemctl`'s output | lines with a byte `\xff` and a NUL, and a line not in `short` format (`-- No entries --`): the other lines still shown, a name line still dropped, the host still replaced; the filter runs with `LC_ALL=C` and does not drop or replace with `grep`, which would print "Binary file matches" instead of the lines |
    | `show-log` | the answer of `uname -n` | empty (condition 6); bytes outside ASCII; a name with the characters `.*[` matched as text, not as a pattern |
    | `test_readme_commands.py` | `README.md` | condition 7 |

    Files are opened only after a check that they are regular files. Better still, they are opened with `O_NONBLOCK`
    and checked again with `fstat`, so that a file swapped for a pipe cannot make the script wait. Broken versions, one
    for each script: the check removed, so that the pipe case runs out its bound or the folder case prints the path.
13. **New: the files touched grow.** Add `infra/prod-server/test_deploy.py`: line 1249, the reader test of
    condition 11, and `infra/prod-server/public-name` added to `CARRIED`. One world test of a deploy that passes must
    assert that `checks.public_check` in its record is a number, not null. Its broken version leaves the helper out of
    `CARRIED`, and the record is then null. The world has no `curl` stub. If the test would reach the network, the
    build puts a `curl` stub in the world's `bin`, which answers with a fixed code. `deploy` and
    `seen_to_fail_deploy.py` are not changed. The README rows of the four checks describe the new behaviour, the
    `downtime` row the clock-step rule included.
14. **New: `show-log` fails closed when it has no name.** Today it shows the journal unfiltered when the settings
    cannot be read. From now on it prints `name not set` and exits 2. `systemctl` and `journalctl` are called zero
    times. This tightens a check and needs no request. Broken version: today's `cat` branch, which prints a journal
    line that holds the name.
15. **New: the skill's other parts.**
    - Each refusal this plan adds counts its calls. That means the usage refusals, the `name not set` cases and the
      `FAILED` lines (one per entry fed).
    - The bounds of condition 12 are the only measured figures. The pass rests on no estimate.
    - Every check runs on stubs in the tester's own clone, with its own permissions. Nothing needs the live show, the
      user manager of the show or a deploy. No item goes to a follow-up ticket.

## Options I did not choose

- **Send the plan back** because of the new files and shapes. I did not. They are additions to the plan's tests and
  three small changes to the scripts: `-f` in `downtime`, an `lstat` walk in `results-check`, and the helper's form. The
  plan's design is unchanged and the conditions state them in full.
- **Change `deploy`** so that it reads `downtime` by its exit code and a field of its own. I did not: that changes
  AP-24's tested code for no gain. Condition 11 covers the reader.
- **Let `show-log` show the journal without a name**, as today, so that it still helps when the settings file is
  broken. I did not: it is the filter between the journal and the stream, and its own policy file missing means deny.
- **Treat a non-regular entry in the old folder as missing**, which is the skill's general rule for files that cannot
  be read. I did not: a missing old file would pass without a word. The ticket's own row 5 asks for a plain refusal
  when something cannot be read, and the runner makes no such entries.

## What would make me revisit this

- Any change of condition 9's trip list on `main` before the merge.
- A runner that writes links or pipes into its results (condition 12 would then refuse a real deploy).
- A deploy whose old folder is not taken before the restart.

## What this decision cannot see

- The live show, its journal and a real deploy. Nothing was run, as in `06`.
- How fast `curl` fails for a `.example` name in the test world, which is why condition 13 asks for a stub if the
  test would reach the network.

## For the pm (not a condition of this build)

`deploy`'s `snapshot()` skips files and folders it cannot read (`rglob`, `except OSError: pass`). `results-check` then
compares less than the live results held, and says ok. That is AP-24's code. A ticket of its own should make the
snapshot report what it could not copy, and record it as `not-run` or `failed`.
