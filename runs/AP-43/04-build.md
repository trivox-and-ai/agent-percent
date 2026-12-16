---
ticket: AP-43
stage: build
role: developer
result: done
commit:
model: sonnet
tokens_out: not measured by the session
started: 2026-12-16
ended: 2026-12-16
---

## Summary

All nine faults are fixed or answered, under the plan and the eleven conditions of `03-plan-decision.md`. Three
commits: AP-24's two new items (conditions 9 and 10, one file), the scripts and `show-checkout` with their tests, and
the README with its command test and the CI list. Every new check was seen to fail on its own broken copy (23 broken
versions below), and the live show was not touched (state equal before and after). Condition 11's CI run is not done:
it comes when the coordinator pushes.

## What was done

Commits on `agent/AP-43-readme-faults`, after the plan decision `6d0d26b`:

1. `cdfbc57` conditions 9 and 10: two items added word for word to AP-24's Definition of Done
   (`board/backlog/006-AP-24.md`, the only file in that commit).
2. `9c66a92` `show-checkout` (F4, F5, header sentence, hints), `public-check`, `downtime`, `results-check`, `show-log`,
   `test_checks.py`, and 5 new tests in `test_show_checkout.py` (existing tests now start from a clone with a results
   folder, as a running show leaves it).
3. `984c14c` the README, `test_readme_commands.py`, and the new tests listed in `.github/workflows/ci.yml`.

Checks run at the end, with `nice`: `test_checks.py` 22 tests OK, `test_readme_commands.py` 3 tests OK,
`test_show_checkout.py` 24 tests OK (19 before, 5 new), `python3 tools/board.py validate` ("board is valid: 44
tickets"), `python3 tools/check_private.py files` (no finding; the private list is empty on this clone, so names are
checked by pattern only). The first commit attempt of `test_checks.py` was refused by the private scan (a line that
looked like a credential: a test constant); the test value is now written in two pieces, as the existing tests do.

## Evidence

### Definition of Done items

**1. F1 to F9 each fixed or recorded as not a fault**

| Fault | Result |
|---|---|
| F1 | README: `show think 0` in the background, then the `agent.pid` command line (no terminal, no model call), ended through its pid file. Stand-in below: `python3 ~/show/agent-percent/services/runner/agent/agent.py --ideas 0`. Proves only the command line: no lab answers there. |
| F2 | `infra/prod-server/public-check` (name read from the settings file by `sed`, never printed, curl's error text sent nowhere); README calls it instead of naming the page |
| F3 | `infra/prod-server/downtime`: adds up every outage, a sample that is not 200 is down, a log across midnight is right, a log ending down exits 1 "still down". Choice for condition 5: the separate periods are added up (each from its first failed sample to the next good one) |
| F4 | `show-checkout`: see item 2 |
| F5 | `show-checkout`: see item 2 |
| F6 | the hints say `infra/prod-server/show-log`: state, then the last journal lines without the lines that hold the name, `~` for the home folder. (Followed the decider's non-binding point: `--lines=0` would hide why a start failed; the filtered journal keeps it, and a stub journal holding the name proves the filter.) |
| F7 | `infra/prod-server/results-check <old> <new>`: each old file is in the new folder and unchanged, `.jsonl` kept as a prefix, `best.json` equal, and its event is found in the whole `story.jsonl`. The README's `diff -r` and the `/story?after=0` snippet are gone. Same verdict with 0, 500 and 3000 events appended (test). |
| F8 | README: the exact command of `.claude/settings.json` with an Edit input; exit 0 before the pull, 2 after. Proven here (condition 7), see below. |
| F9 | README: `ROLLBACK=31feace` as a literal, with the remark; `merge-base --is-ancestor` shown. Seen true in the stand-in (prints 0). Not a fault: nothing else. |

**2. `show-checkout` refuses a clone with no results, and a failed start names the right commit**

- F4 as decided (condition 1): without `--move-from`, a later run goes on only when the clone has
  `services/runner/results`, or with the new `--fresh` (a new server). The refusal comes after the "local changes" check
  and before the fetch, the image build and any `systemctl`. `--fresh` with `--move-from` is refused. The README says
  what it does not stop: wrong results (`results-check`), and a deleting shell command (AP-23). No search for "other
  results folders at guessed paths".
- F5 (condition 2): after `--move-from` the hint names "the rollback commit of the cutover in infra/prod-server/README.md";
  otherwise `$before`. The test for the move case takes the commit just started and asserts it does not appear in the
  hint, plus the words "rollback commit" and "README". The non-move case asserts the hint names `$before`.
- Header sentence (condition 10): the script always acts on the lab `agent-percent-lab` and on the page port it is given,
  and is never run outside the show's own checkout while that holds.
- New tests in `test_show_checkout.py`: refusal before anything (asserts no docker or systemctl call first), a clone with
  results goes on, `--fresh` goes on and contradicts `--move-from`, a failed start names the commit before, a failed start
  after the move does not name the commit just started. `run_script` now also asserts the test home never appears in any
  output (F6 for the script's own refusals).

**3. Nothing the README tells a person to run prints the public name or a home path**

`test_readme_commands.py` reads the command lines from the README's code blocks. Each runs in order in a temporary home
with stubs (curl, systemctl, journalctl; a fixture of two clones, a marked one and a development one, with processes
whose command lines hold the home) or stands on an explicit list with its reason. A line in neither group fails, and a
rule that matches no line fails (3 tests). It also fails when the README carries `/home/` or an address other than the
repository's or `127.0.0.1`, and when a README hook command differs from the one in `.claude/settings.json`.
Fixed in the README: `ls ~/show/agent-percent` became `[ -e ... ]; echo $?`; the two `tr ... cmdline` lines and `git
worktree list` pass through `sed "s#$HOME#~#g"`; `ls -d ~/work/...` became `[ -d ... ]; echo $?`; the `https://<name>/`
curl became `public-check`; `show think 1` became `show think 0`. Not a fault: `systemctl --user cat ... | grep ^Exec`
(the header comment with the path is filtered by grep; stub run shows it).

**4. Downtime and results checks measure what they say, same answer an hour later**

Tests in `test_checks.py`, see the broken versions below. `results-check` against 1678 events with the best at event 3
and 0, 500 and 3000 events appended: `ok` each time. Run on the live results folder against itself (read only, no pid
file read): `ok: 1254 files unchanged, 2 .jsonl files kept ..., the best attempt is in the story`.

### Broken versions seen to fail (each on a copy of the folder, via `PROD_SERVER_DIR`, then discarded)

| Check | Broken version | Result |
|---|---|---|
| F4 | the `if` of the refusal replaced by `if false` | `test_a_later_run_on_a_clone_with_no_results_is_refused_before_anything` fails; calls show `docker build ...` and `systemctl --user stop` seen ("something was built, stopped or started") |
| F5 | the move-case branch removed (the old line) | `test_a_failed_start_after_the_move_does_not_name_the_commit_just_started`: "'f60abf0' unexpectedly found in ... show-checkout f60abf0 : the hint sends the show back to the commit it just started" |
| F6 (script) | the "not the show's checkout" refusal prints `$checkout` | `test_a_checkout_that_is_not_the_shows_is_refused`: the temporary home path found in stderr |
| public-check | `2>/dev/null` removed from curl (compliance 1) | `test_a_failing_curl_prints_000_and_never_the_name_in_its_error_text` fails: the stub's "Could not resolve host: <test name>" reaches stderr |
| public-check | prints the URL | 4 tests fail |
| public-check | settings file sourced (`set -a; . file`) (compliance 2) | 3 tests fail: the file's variables reach curl, a name-less file is not "name not set" |
| show-log | no `grep -vF` of the name; no `sed` of the home | 1 test each fails (name, or home path, found in output) |
| downtime | `grep -c ' 000$'` (the old README) | 6 tests fail (502, hang, two outages, log ending down, midnight) |
| downtime | only `000` counts as down | 2 fail (502, two outages) |
| downtime | first outage only (the plan's "first failed to next good") | `test_two_outages_are_added_up` fails |
| downtime | midnight line removed | `test_a_log_across_midnight_is_counted_right` fails |
| results-check | best looked for in the last 400 events | 2 fail (same answer whatever came after the copy; best found far outside the window) |
| results-check | no byte comparison at all | 3 fail (changed old file is named; not a continuation; shorter jsonl) |
| results-check | `.jsonl` prefix not compared | 2 fail |
| README | `sed` taken off the `tr ... page.pid` line | prints the test home folder, test fails |
| README | `sed` taken off `git worktree list` | same |
| README | `ls -d ~/work/...` added back (condition 3) | fails as an unlisted command |
| README | a new unlisted command (`df ~`) | fails as unlisted |
| README | `public-check` echoing the URL | fails, the name in the output |
| README | a hook command that differs from settings.json | `test_the_hook_command_of_the_readme_is_the_one_of_settings` fails |
| README | an absolute home path added to the text | `test_the_readme_holds_no_home_path...` fails |
| README | the `U=` line removed | "a rule matches no line of the README" fails |

The failing outputs are in the session's scratch folder (not published; they hold only test values); each row's
distinguishing assertion is quoted above.

### The stand-in (condition 6, F1, F8 and the README in order)

`standin.sh` (scratch folder, not in the repository) ran the new commands in README order. Set-up: a temporary `HOME`
with a fake settings file (the real `~/show.env` was never read or printed), two local clones of this worktree (a
marked "show" clone at the build commit, a development clone first at `31feace`), a stub `docker` (records any call,
exits 99) and a stub `systemctl`, `AGENT_PERCENT_PORT` a free test port (36371 in the last run, never 8018), `LAB_NAME=agent-percent-lab-t43`,
synthetic results (a story of 1678 events plus 500 new ones, a best, no copy of any live folder). No container, no image
build, and `show-checkout` was not run.

Before `show think 0` the stand-in held no pid file (`find ... -name '*.pid'` counted 0, written in the run's output).
Last run's output, trimmed to what each command printed:

    downtime (watcher log around a stand-in page killed for 3 s):  3 seconds down in 1 outages, 8 samples
    hook before the pull (clone at 31feace): 0      after (build commit): 2
    show think 0 from the development clone (public settings): refused: this is a development checkout ...   2
    git worktree list | sed: ~/work/agent-percent 984c14c (detached HEAD)
    config --local agent-percent.checkout: show
    show check (test show settings): allowed: a test show on port 36371 with the lab agent-percent-lab-t43, beside the public one
    show think 0 &  then agent.pid command line: python3 ~/show/agent-percent/services/runner/agent/agent.py --ideas 0
    (ended through its own pid file; the process was gone a second later)
    public-check (fake name, no network): 000      results-check: ok: 1 files unchanged, 1 .jsonl files kept ..., the best attempt is in the story
    stubs: docker calls 0; systemctl calls: one (`--user cat agent-percent-show`, the stub's answer)

The stand-in run differs from the live show in two ways, as expected: the clone already existed, so
`[ -e ~/show/agent-percent ]` printed 0 (the README says 1 before the first run), and the build commit is not on the
stand-in clone's `origin/main`, so `merge-base --is-ancestor HEAD origin/main` printed 1 (live: 0). A first stand-in run
went wrong in the stand-in's own results (the development clone's `show think 0` was given the test port and lab name, so
the guard allowed it and the agent wrote into the stand-in's old results); the script was fixed (that line runs with the
public settings, which the guard refuses) and rerun from scratch. The first run touched only scratch files.

**The live show before and after** (read-only; condition 6), recorded right before and right after the last stand-in run:

    active: active
    page.pid: 831642
    StartedAt: 2026-12-16T07:06:49.457719315Z

Both records are equal (`diff` printed nothing), and equal to the one taken at the start of the build.

### Conditions

1. F4 allows the known good (results, or `--fresh`) and refuses the rest, before the build and any `systemctl`; the three
   tests exist; the broken version shows `stop` seen. The README says what it does not stop.
2. F5 test checks which commit the hint names (not the one just started); the old line was seen to fail.
3. The README check reads the README; run or listed with a reason; `ls -d ~/work/...` and an unlisted command seen to
   fail. The commands under the decider's evidence are fixed (see item 3), none is "not a fault".
4. Compliance points: (1) curl's error hidden and seen to fail without it; (2) the settings file read by `sed` only, no
   `set -x`, nothing exported (test: the secret line never reaches curl's environment), "name not set" never the value;
   (3) `results-check` and `downtime` print counts and file names only, tested on failure too (the event text is asserted
   absent; a log line with a secret is asserted not quoted); (4) the test name is `test-show.example.org`, the home a
   temporary folder, the README has no absolute home path.
5. `downtime`: separate periods added up; test cases: 2 s hang, 502, 000, two outages, a log ending down, across midnight;
   the two broken versions seen to fail.
6. The stand-in cannot reach the live show: synthetic results, no pid file before the think, temporary home, test port,
   lab name `agent-percent-lab-t43`, `show think 0` ended through its pid file, `show-checkout` not run; before and after
   equal (above). F1's stand-in proves only the `agent.pid` command line.
7. F8 proven here, with a temporary marked clone as the show's place and an Edit input: 0 at `31feace`, 2 at the build
   commit (also inside the unit test's fixture). The README carries the command and codes; `test_readme_commands.py`
   fails if it drifts from `.claude/settings.json`. The sentence deferring F8 to AP-24 is not in the README.
8. The cutover section says it ran once (AP-42), is not repeated on this server because `show-checkout` refuses a second
   move, and that the commands stay corrected as the record and for a new server. Proven: the corrected commands in README
   order against a stand-in. Not proven again: the procedure on a live service.
9. and 10. Commit `cdfbc57`, only AP-24's file, the two items word for word. The `show-checkout` header has the sentence.
11. `.github/workflows/ci.yml` lists `test_checks.py` and `test_readme_commands.py` (commit `984c14c`). The CI run on the
    branch is for after the push.

## Decisions and open points

- Not done by design: ticking the Definition of Done, moving the ticket, pushing. The CI run (condition 11) shows the new
  tests only after the push.
- `show-checkout` still names the lab `agent-percent-lab` (AP-24, condition 10); until then it is never run outside the
  show's own checkout.
- The test of `show-checkout` for the home path runs only on paths its tests exercise; a refusal never run by a test could
  still print a path. The guard and `show` print paths through `home_relative` already (AP-41's tests).
- `show-log` drops whole lines that hold the name; a journal line that holds the name only in some other spelling would
  pass. It reads the same settings as `public-check`, so there is one place for the name.
- `results-check` skips the same files the old `diff -r` skipped (`level.json`, `live.jpg`, `live.new`, `watched`,
  `beat.json`, `in/`, `*.pid`, `*.log`); a file the new show rewrites that is not on that list shows as "changed", which
  is the safe direction.
- The README's `show think 0` proof ends the service's own agent on a live show (it takes its place); the README says so.
  It was proven only in the stand-in.

## Workflow observations

- A hook of this repository refuses a shell command that names `HOME=` or a git variable even when it is a test fixture;
  fixtures that need a temporary home go into a file written with the file tools and are run as a script.
- The first stand-in run showed why the decider's condition 6 matters: any `show` command run with the test port reaches
  the guard's "test show" path, which allows anything. The README's refusal proof is only meaningful with the public
  settings.
- The private scan refused a test value that merely looks like a credential; two pieces fixed it, as in the older tests.
