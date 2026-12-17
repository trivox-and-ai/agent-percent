---
ticket: AP-45
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 4dc0ff567f0d458f971c8a9b63db72476b7f89e7
model: opus
tokens_out: total 99027
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Approved with ten conditions. The plan groups the eleven rows into kinds of fault and fixes each kind in one place: one
helper for the public name, one plural function, one leak check on the test base that covers every run. Each row has
its own broken versions, one for each case. Each Definition-of-Done item has a check that runs before the merge, and the
plan says what it cannot prove. Four things are wrong or too weak:

- Row 4 reads "the best at the start of the deploy" the wrong way round. The old folder is the copy that stays as it
  was. The new show rewrites `best.json` in the new folder. The plan's design stops checking the start's best.
- Row 5 fixes the unreadable file but not the unreadable folder. `Path.rglob` skips such a folder without a word, so
  `results-check` says `ok` without comparing what is inside it. That is the same kind of fault.
- Row 3's "counts at the time of the one before it" gives the wrong count if it means a clamp.
- The new `public-name` helper, if it is missing, makes `sh` print its path, home folder included.

Row 12 finds prose commands by a list of first words, so it can miss a command. `show-log` drops lines that hold the
first public name but not lines that hold the others.

## What was done

I read `CLAUDE.md`, `RULES.md`, `docs/workflow.md`, the first part of `.claude/skills/finish/SKILL.md`, the ticket,
`runs/AP-45/04-plan.md` and `05-compliance-plan.md`, and `runs/AP-48/06-plan-decision.md` for the shape. I also read
`downtime`, `results-check`, `public-check`, `show-log`, the head of `show-checkout` (the `--move-from` copy), the
cutover and proof sections of `infra/prod-server/README.md`, the test names of `test_checks.py`, the head of
`test_readme_commands.py`, the results-check lines of `runs/AP-43/06-review.md`, `13-review.md` and `14-test.md`, and
where the runner writes `best.json`, `level.json`, `beat.json`, `watched`, `live.jpg` and `in/`. I ran `grep` and
`sed`, and one `Path.rglob` probe on a folder in my scratch directory. I ran none of the four scripts, nothing against
the live show and nothing that prints the machine's name. I did not write the proposal. There is no difference in
`infra/prod-server/` between 4dc0ff5 and `base`.

## Evidence

- **Row 4 is backwards.** At the cutover, `show-checkout --move-from` stops the old show, ends its page, agent and lab,
  and copies the results. After that, nothing writes to the old folder (README: "the old folder is kept"; "the old
  results in the development checkout are never touched"). The running show is the new one, and it writes `best.json`
  in its own folder whenever it beats the record (`services/runner/agent/agent.py` around line 422). The README's
  proof 3 expects "ok: counts; the same an hour later". So the file that moves after the start is **`new/best.json`**,
  and `old/best.json` is the best at the start. That is why today's code fails: `best.json` is in the byte-for-byte
  loop. Its story check (the old best is found in the new story) is the right check. The plan swaps this check for one
  on `new/best.json` and stops checking the old best when the two differ. A new folder that has lost the start's best
  from its story would then pass. The skip list confirms the reading: it names the files the *new* show rewrites.
- **Unreadable folders.** On this machine (Python 3.14.4), `rglob("*")` over a folder with a `chmod 000` subfolder
  returned only the readable file. It raised no error. An old folder with an unreadable subfolder therefore passes
  without its files being compared. Row 5 catches `OSError` around reads, but this error never reaches a read. Same
  kind of fault: a failure the code was not written for.
- **The clock step.** Suppose a step back is handled by setting `now = last`. One step of 3 s in a log of one sample a
  second then makes the next three samples step back too, because each is still before the old time. The note says
  4, not 1, and the time stays stuck. The plan's test asserts a count of 1. That catches this only if samples after
  the step are still earlier than the time before it, and the plan does not say so.
- **The helper.** `. "$(dirname "$0")/public-name"` on a missing file makes `sh` print "cannot open <full path>". The
  plan's promise ("no text of the path") needs a check that the file is readable before it is sourced. If the helper
  is missing, `show-log` must stop. It must not show the journal unfiltered.
- **Prose commands (row 12).** The README has 50 distinct inline code spans and no fenced block. A span that starts with
  a word not on the plan's list (`journalctl`, `sed`, `tr`, `cat`, `rm` ...) would never be read. That is a list of
  what to look for, so it is never complete. The finish skill asks for the opposite: allow what is known to be good,
  deny the rest.
- **More than one public name.** `runs/AP-43/14-test.md` case 27: only the first name of the list is filtered. Every
  name of the list is public, and the Definition of Done says no check prints a public name.
- **The line argument.** Today `--lines="${1:-20}"` passes the argument as one word, so `--output=json` cannot become
  an option. The plan's broken version ("passed through unchecked") would put the text `--output=json` inside
  `--lines=...`. A test that looks for that text in the recorded arguments would still find it there and fail, but for
  the wrong reason.
- **The rows the plan gets right:** 1, 2, 6 (the runner writes all five names at the top of the folder only, and `in/`
  is a folder), 7, 8, 9 (as compliance noted), 10 and 11. The base-level leak check with its own broken version (v) is
  sound.

## Decisions asked of the decider

1. **"The best at the start of the deploy"** is `old/best.json`: the copy taken after the old show stopped, which
   nothing writes to afterwards. `new/best.json` is the show's current best and may move. Condition 1 gives the rule.
2. **The 12-hour threshold** is approved. It is a rule that defines what a step means, not a figure measured on the
   machine. The pass of the tests does not depend on any measured value. It is right because the watcher in the
   README takes one sample about every 2 s (`sleep 1`, `curl -m 1`). The only step back of more than 12 h is
   midnight. A smaller step back is a clock step: an NTP step, or the one-hour step when summer time ends, which is
   the likeliest real one. The rule fails only if the watcher pauses for more than 12 h across midnight. The docstring
   says so.
3. **Leap seconds:** accept `60` in the seconds field, as the plan does. On Linux, `date +%T` prints `:60` only with
   the `right/` zone files. When it does, refusing would throw away a cutover log that cannot be taken again, while
   reading `23:59:60` costs at most one second. A repeated `23:59:59` (the kernel's usual leap) is a gap of 0 and needs
   nothing.
4. **The line argument:** `show-log` takes at most one argument, and it must be all digits (`^[0-9]+$`). Anything
   else, an empty string included, ends with `usage: show-log [lines]`, exit 2, before `systemctl` or `journalctl` is
   called. This tightens the check and needs no request.

## Decision

Approved. These conditions bind the build and the tester:

1. **Row 4, the right way round.** Take `best.json` out of the byte-for-byte loop. When `old/best.json` exists: (a) it
   is a JSON object, and its event (`better`, same `id`, `time`, `reached`) is in the whole new `story.jsonl`, as
   today; (b) `new/best.json` exists and is a JSON object; (c) if it differs from the old one, its event is also a
   `better` event of the new story, and the `ok:` line says `the best moved on after the start`. No best in the old
   folder: ok, as today (tester case 16). Tests with one broken version each: the old byte compare (a moved best
   fails); (a) removed (an old best missing from the new story passes); (b) removed (a new folder with no
   `best.json` passes); (c) removed (a moved best found in no event passes); and the plan's own design, which checks
   only the new file (the old-best-missing case passes). Rewrite the row and its "cannot prove" item in the build
   record. The check cannot tell whether the new best is really better than the old one. Say so in the docstring.
2. **Unreadable folders, not only files.** Walk the old folder so that an unreadable folder is reported (for example
   `os.walk` with an `onerror` that adds the folder), as `FAILED unreadable: <relative name>`, exit 1, with no error
   text. The row 5 test gets a `chmod 000` subfolder of the old folder that holds a file, and one of the new folder.
   Broken version: `rglob` as it is today, which exits 0. Root guard as the plan says.
3. **Clock steps by differences, not by clamping.** Keep the raw time of the previous sample. The difference to the
   next one gets 86400 added if it is below −43200 (midnight), and is set to 0 and counted as one step if it is
   between −43200 and 0. The time moves on by that difference. The test log goes on after the step with at least
   three samples that are still earlier than the time before the step. The note still says `1`. Add a one-hour step
   back (summer time ending) and a step at exactly 12:00:00, which counts as a step. Broken version: a clamp
   (`now = last`), where the count assertion fails. A clock that jumps forward still counts as elapsed time. The
   docstring says this limit.
4. **The helper fails closed and prints no path.** `public-check` and `show-log` check that the helper is readable
   before sourcing it. If it is not, `name not set` and exit 2, and `show-log` prints no journal line. Test with the
   helper missing from a `PROD_SERVER_DIR` copy: no home path in stdout or stderr, no call to `journalctl`. Broken
   version: a bare `.`.
5. **Every public name is dropped.** `show-log` drops lines that hold any name of the `AGENT_PERCENT_HOST` list, in any
   letter case. `public-check` still asks the first. Test: the journal prints the second name. Broken version: only
   the first is filtered.
6. **Compliance's note on `uname`.** If `uname -n`, or its first label, is empty, that replacement is skipped and the
   step by position still runs. Test with a `uname` stub that prints nothing: every other line comes out unchanged.
   Broken version: the guard removed, which mangles every line. A very short first label may change other words too.
   That shows nothing private and is accepted.
7. **Row 12 lists what it accepts.** Read every inline code span and every line of a fenced block, as well as the
   indented blocks. Each must match a rule in `RULES` or `PROSE`, or one written rule for "not a command": a single
   word with no space that is not an executable under `infra/prod-server/` or `services/runner/`. Anything else fails
   the test. Drop the list of first words. Broken versions as the plan's 12a to 12d, plus a prose span
   `` `journalctl --user -u agent-percent-show` ``, which must be reported as not listed. The README sentence names
   these shapes.
8. **The line-argument test counts calls.** For each of `--output=json`, `-x`, `1;touch x`, an empty string and two
   arguments: exit 2, no file `x`, and the `systemctl` and `journalctl` stubs were called **zero** times (a call
   count, not a search of the arguments). The broken version is today's script: these cases call `journalctl` and
   exit 0.
9. **Seen to fail, and AP-24.** The build record lists every broken version (the plan's, those above and (i) to (v))
   with its failing test line, and shows the pass of the new code. All of `test_checks.py`, `test_readme_commands.py`
   and `test_show_checkout.py` pass. Before the build, and again before the merge, run
   `git diff base..origin/main -- infra/prod-server`. Search the AP-24 branch and `runs/AP-24/` for `outages` and for
   text that matches the `ok:` line. If AP-24 changed any of the four scripts or their tests, or reads either line by
   a pattern, bring the plan back to a decider before going on. Do not resolve that alone.
10. **The tester and the real journal format.** The tester runs its own cases on stubs in a temporary home, with the
    made-up host name only. Once, on this machine, the tester runs the new filter over a real `journalctl --output=short`
    of a transient user unit it starts itself (`systemd-run --user`). It never uses the show's unit. It prints only
    counts: lines in, lines out, lines that still hold the answer of `uname -n` (expected 0). It never prints the lines
    or the name. If no user journal can be read, the test record says so and the limit stands as the plan states it.
    It is then not a Definition-of-Done item, because the item asks for a test, and the stub test is that test.

## Options I did not choose

- **Send the plan back** because of row 4. I did not: the fix fits in one row, condition 1 states it in full, and the
  rest of the plan holds.
- **Refuse `:60`.** This follows "allow what is known to be good" more closely. I did not choose it because a refused
  log cannot be taken again, while reading `:60` costs at most one second.
- **Switch the README's watcher to `date -u`**, which would remove summer-time steps. That is a change to a cutover
  command that AP-24 may also use, so it is out of scope here. Condition 3 makes the summer-time step harmless anyway.

## What would make me revisit this

- AP-24 merges a change to these scripts, or a deploy procedure in which the old folder keeps being written after the
  start. That would change the reading in condition 1.
- A watcher whose samples can be more than 12 h apart.

## What this decision cannot see

- **The live show and its journal.** Nothing here was run against them. AP-24's and AP-46's deploys are the first real
  runs, and their output is read before it is shown.
- **Whether a new best is better than the old one.** Whether a moved best is really better, by `reached` or by time,
  is the runner's rule. The check does not judge it.
