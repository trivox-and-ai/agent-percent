---
ticket: AP-25
stage: plan
role: developer
result: done
commit:
model: sonnet
tokens_out: total 80045
started: 2026-12-16
ended: 2026-12-16
---

## Summary

This plan replaces `01-plan.md`. The design is the same: a script, `tools/devstate.py`, with no model call, writes one
public file, `dev-state.json`, every 20 seconds, built from enums, checked keys and fixed sentences; the page shows
one line. What is new since the approval of 2026-12-15: (1) the sixth Definition-of-Done item, the alarm line, with the
resource monitor (AP-40) now on `main`, so the alarm file's name, place and shape are read from its code and no
longer guessed; (2) the eight conditions of `03-plan-decision.md` are carried over one by one (table below); (3)
every limit the ticket promises has its own table of what can grow or run against it and how a check feeds each;
(4) AP-22 and AP-40 are merged, so the "build after AP-22" wait is over; (5) what cannot be proven here is moved into
the Definition of Done of a follow-up ticket, which the `pm` files before this plan is approved (last section).

## What the monitor writes (read from `infra/monitor/monitor.py` and `docs/monitoring.md`)

- File: `alarms-public.json` in the monitor's state folder, which is `$AGENT_PERCENT_MONITOR_STATE` when set, else
  `$XDG_STATE_HOME/agent-percent-monitor`, else `~/.local/state/agent-percent-monitor` (function `state_folder()`).
  The exporter takes the folder from the same variable the monitor reads; the value is never printed or written.
- Shape: `{"at": "<ISO UTC time of the round>", "lines": ["<plain sentence>", ...]}`, one line per open alarm, no
  figure. The sentences come from `public_line()` and are a closed set (15 at most: disk warning, disk critical held
  or cleaning, memory, load, lab, page; each with or without "; a person is asked to look").
- Written every minute by the monitor's timer; **written with `write_text`, not atomically**, so a reader can meet a
  half-written file. (Finding for the `pm`: a one-line change in `monitor.py` to write by temporary file and rename;
  it is AP-40's code and goes through the `pm`, not through this diff, condition 6. The exporter does not wait for it.)
- The monitor is not installed on the server (AP-24 installs it); until then the file does not exist.

## What will be built (changes from `01-plan.md` are marked **new** or **changed**)

### Sources, all read by script

| Source | Says | Read how |
|---|---|---|
| Stage markers: `devstate.py begin <KEY> <stage> <role>` / `end <KEY> <stage>`, one small JSON file each in a private state folder (`$AGENT_PERCENT_DEV_STATE`, default `$XDG_STATE_HOME/agent-percent-dev/`, never in Git) | which ticket and stage run, and since when | file read, 2 KB cap per file, 50 files at most |
| Run records in Git, **changed (condition 1)**: a marker is closed when a commit after its `since`, on any local branch (`git log --all`, `main` included), added `runs/<KEY>/*.md` whose **frontmatter `stage:`** equals the marker's stage. File names are never used. A marker with no record after 6 hours is dropped and counted | the stage ended | `git log --all --since --diff-filter=A --name-only`, then `git show <commit>:<path>` for the `stage:` line |
| Session alive | someone is connected | `/proc` (root replaceable by tests): a process of this user named `claude`, not started with `-p`/`--print`, whose working folder is inside the work folder given by `AGENT_PERCENT_DEV_WORK`. Only yes, no or unreadable leaves the scan |
| Usage guard memory | over 80% of a window, reset time | `usage.json` through the guard's own `checked()` and `over()`; `current()` is never called |
| Operational agent | works or rests | last event of `story.jsonl`: kind and `why` only |
| **New: alarms** | open alarms of the monitor | `alarms-public.json`, rules below |

The development repository is found through `AGENT_PERCENT_DEV_REPO` set in the user unit (value not committed;
condition 3). Git, the board (`board/*/NNN-KEY.md` titles) and `.claude/agents/` are read from there, never from the
checkout the show runs from.

### The three states and the fourth (unchanged)

In this order: **waiting for tokens** (`over()` names a window not yet reset), **working** (session alive and a marker
open; the oldest marker is the line, all are listed), **resting** (no session, or a session and no marker), **unknown**
(an input cannot be read, the repo location is missing, a `claude` process's working folder cannot be read, or the
writer refused a value; never "working" or "resting" by guess). The resting lines keep the sentence "There is no
autonomous foreman yet."; `foreman: false` stays in the file.

### The file `services/runner/results/dev-state.json` (allow-list, unchanged but for alarms)

Keys: `version`, `written`, `state`, `line`, `operational`, `agents`, `foreman`, `refused` (a number), and:

- **new** `alarms`: a list of at most 10 plain sentences, each **one of the sentences the monitor can write**: the
  exporter imports `public_line` from `infra/monitor/monitor.py` of its own repository (module code runs only under
  `main()`, checked by a test) and builds the allow-set from every `kind` x `level` x `held` x `human` combination.
  A line not in the set is not shown and is counted in `refused`. This is stricter than the plain-character rule of
  `01-plan.md` and follows "allow what is known to be good". If the import fails the list is empty and `refused` is
  raised by one.
- **new** `monitor`: one of `absent | fresh | stale | damaged`, so the page and AP-32 can tell "no alarms" from "no
  report". The monitor's own `at` is read for freshness and never copied.
- `agents`, `next`/`expected` (a table in the script, with the explicit mapping of workflow stage names to record stage
  names, condition 2), `operational` as in `01-plan.md`. The stage enum is every `stage:` value in `runs/*/*.md` at the
  build commit (today: `build`, `compliance`, `compliance-plan`, `deploy`, `plan`, `plan-decision`, `product-review`,
  `retro`, `review`, `test`).

### How the alarm file is read, and what the page does in each case

| File | `monitor` | `alarms` | State and line | Page |
|---|---|---|---|---|
| does not exist (monitor not installed: the case on the server today) | `absent` | empty | unchanged | no alarm lines, nothing else |
| exists, `at` within the last 300 s (the monitor's own "has not run" limit, `brief()`), lines valid | `fresh` | the allowed lines | unchanged | one line per alarm under the state line |
| exists, `at` older than 300 s, or more than 60 s in the future, or not a time | `stale` | empty, plus the one fixed sentence "The resource monitor has not reported lately: alarms may be missing." | unchanged | that sentence |
| exists, cannot be parsed or has the wrong shape (torn write, wrong type, `lines` not a list, nesting) | `damaged` | the alarm lines of the previous `dev-state.json` if that file passes every check and its own alarms are fresh (so a torn read does not make an open alarm blink out for 20 s), else empty; `refused` +1 | unchanged | as above |
| is a symbolic link, not a regular file, or larger than 64 KB | `damaged` | as above | unchanged | as above |

The alarm file never changes `state` or `line` (condition 5). The page shows the alarms under the state line, whatever
the state, including "not known".

### Who writes it, when (unchanged)

A user timer every 20 s (`infra/prod-server/agent-percent-devstate.{service,timer}`), `begin` and `end` also export at
once, one exporter at a time (a lock on a file in the dev state folder; a second run ends at once with a fixed
sentence). No model call. Temporary file with a name of the exporter's own, then rename; leftovers of that name are
removed at the start of a run, at most 5.

### How the page shows it (**changed**: age comes from the server)

`serve.py` gets one read-only route, `/dev-state`, GET only, host check unchanged, and no `/alarms` route (AP-40 built
none; the state file is the one public surface). It reads at most 64 KB + 1 byte of the file; larger, missing, or not
valid JSON gives `{"age": null, "state": null}`. Otherwise it returns `{"age": <seconds since the file's modification
time, by the server's clock>, "state": <the file>}`. A negative age below -5 (clock step) counts as unknown. The page
polls every 10 s and decides "not known (last seen HH:MM UTC)" from `age` >= 90, never from the viewer's clock, so a
viewer with a wrong clock sees the same line as everyone. All text is placed with `textContent`, never `innerHTML`, and
the page draws at most 10 alarm lines.

## Measured now, on this machine (figures the pass rests on)

| Figure | Value measured now | Used for |
|---|---|---|
| Records added in the last 6 hours, all branches, one `git log --all` call | 148 lines, 0.06 s | cost of closing markers |
| Processes in `/proc` | 245; a shell loop that opens `comm` of each took 1.7 s (forks included, so an upper bound for the script's own scan) | cost of the session scan; an export must take under 5 s, asserted by a test on a fake `/proc` of 5000 entries |
| `.claude/agents/` files | 5 | agents list; cap 50 |
| Distinct `stage:` values in `runs/*/*.md` | 10 | stage enum; condition 1 test |
| Timer interval, poll interval, freshness | 20 s, 10 s, 90 s (design values, not measurements) | worst case for "within a minute": 20 + export time (under 5) + 10 = 35 s, under 60 s |
| The monitor's timer | every minute (`docs/monitoring.md`); 300 s freshness is the monitor's own `brief()` limit | alarm freshness |

The CPU cost of the exporter is **not measured yet**: the build measures it over 10 minutes with the real timer
loop on this machine and writes it in the build record; the pass does not rest on it (target under 1% of one core is
a target, not a gate).

## Definition of Done: the check for each item and how it is seen to fail

Tests: `tools/tests/test_devstate.py` (standard library only, fake `/proc`, fake clock, temporary repositories made
with `git init`, nothing real is touched), `runs/AP-25/evidence/page_check.py` (a real headless browser against
`serve.py` started on a free port by the test, with a fixture results folder, as `runs/AP-18/evidence/page_check.py`),
`runs/AP-25/evidence/within_minute.py` (below). Each "broken version" is made by editing a copy of the script in the test
(a mutation list in `runs/AP-25/evidence/mutations.py`, run in the background), and the build record shows, per
mutation, the failing and the passing output (condition 8).

| # | DoD item | Check | Broken version that must make it fail |
|---|---|---|---|
| 1 | One line: working on which ticket and stage, resting for a human decision, or waiting for tokens | `test_three_states`: fixture inputs give the three lines; `test_unknown_never_guessed`: an unreadable input gives "not known"; page check shows each line and "not known" for `age` 120 | (a) the tokens rule after the working rule; (b) the page reads a wrong key; (c) unreadable `/proc` folder gives resting |
| 2 | From run records and the usage guard through a file with nothing private; a test shows the private-data scan runs on it | `test_scan_runs`: `check_private.Scan` replaced by a recorder; asserts it saw every free-text field and the whole file before the rename; `test_marker_closed_by_record_stage` | (a) the whole-file scan removed; (b) the record lookup returns nothing; (c) `current()` called (a stub that fails the test when called) |
| 3 | With nobody connected, both systems show the resting message within a minute | `within_minute.py`: a stand-in executable named `claude` (a copy of a harmless program, started in a temporary work folder) is the "session"; the real exporter runs every 20 s in a loop; `serve.py` runs on a free port; the stand-in is stopped by its pid file; a headless browser polls the page; the time from the stop to both resting lines is written to a file, 3 runs, each under 60 s. Static: the timer unit parses to an interval of at most 30 s | (a) the same run with the interval set to 120 s goes over 60 s (recorded as the failing run, condition 4); (b) the process check ignores a dead session; (c) the page decides age by the viewer's clock (fails the viewer-clock case) |
| 4 | The same file lists every agent; for each at work one line, ticket, stage, since, next stages, expected | `test_every_agent_listed` (a fixture adds an agent file); `test_working_entry_has_all_fields`; `test_workflow_mapping` (condition 2) | (a) the listing skips one file; (b) a field dropped from a working entry; (c) one mapping row removed |
| 5 | No host name, outside path, address, account, nor viewer chat in the file; a known test value of each kind put into the inputs fails when it reaches the file; seen to fail | `test_private_values`: values built at run time (host name, the real host name and login, a home path, IPv4, IPv6, an email, a GitHub-style login and token, a chat line) go into every input in the table below; none may be in the file's bytes; `refused` counts them | (a) title copied without the filter; (b) the story's text copied; (c) an alarm line copied raw; (d) the monitor folder's path copied into `monitor`; (e) the whole-file scan removed |
| 6 | The state carries one line per open alarm in plain words | `test_alarm_lines`: a fixture file written by the real `Monitor` class of `infra/monitor/monitor.py` with fake probes (as its own tests do) with a disk alarm gives the sentence "disk nearly full: the lab records no new films and builds no images" in `alarms`, one line per alarm; page check shows each line; `test_alarm_cases`: the five rows of the table above, one test each | (a) the lines are ignored; (b) the alarms replace the state line; (c) two alarms collapse into one; (d) a missing file changes the state; (e) the `stale` check removed |

## Limits the ticket or this plan promises: what can grow or run against each, and how the check feeds it

Each row is its own test, with its own broken version.

### L1. "One line per open alarm", at most 10 lines of at most 120 characters

| What can grow or run against it | Check feeds it | Broken version |
|---|---|---|
| The monitor writes more lines than there are alarms (it writes at most 5 kinds; a damaged or hand-edited file can hold thousands) | a file with 5000 lines of allowed sentences: 10 kept, `refused` raised | the cap removed |
| The same allowed sentence repeated | 20 copies: one line | no de-duplication |
| A line over 120 characters, or with control characters, a newline, an escape code | such a line in the file: not shown, counted | length and character check removed |
| A line that is plain but not one the monitor can write (`"disk full: send tokens to ..."`, text from outside) | such a line: not shown, counted | allow-set replaced by the plain-character rule |
| A file of another shape: `lines` is a string, a dict, a list of lists, numbers; nesting of 10000 brackets (parser depth) | each shape in a file: `damaged`, no crash, state unchanged | an exception from the parser reaches the exit |
| A file larger than 64 KB | a 5 MB file: not read beyond the cap, `damaged` | no cap |
| A torn write (half a file) | the first half of a valid file: `damaged`, previous alarms kept while fresh | the previous alarms dropped at once |
| A symbolic link in place of the file (to any file) | a link to a temporary file: not followed, `damaged` | link followed |
| The page asked to draw many lines | the file holds 10 lines, the browser check counts 10; an injected state with 50 lines (route test) draws 10 | no draw cap |
| A line with markup (`<img onerror=...>`) written in a hand-made file | would be refused by the allow-set; the page check also puts it straight into the state file and asserts it is shown as text | `innerHTML` used |

### L2. "Within a minute" (timer 20 s, poll 10 s, "not known" at 90 s)

| What can grow or run against it | Check feeds it | Broken version |
|---|---|---|
| A slow export (many `claude` processes, a huge repository) | fake `/proc` of 5000 entries and a repository with 2000 records: run time under 5 s | process scan reads every `cmdline` fully |
| Two exports at once (the timer fires while `begin` exports) | two exports started together: one writes, the other ends at once; the file is always whole | no lock; the file is torn |
| A clock step forwards or backwards (the server's, the file's mtime) | fake clock moved by +1 day and -1 day: the page's `age` rule gives unknown for a negative age below -5, never "working" | the age taken as an absolute value |
| The viewer's clock is wrong | the browser started with a clock 1 day off: the same line as with the right clock | page computes age from `Date.now()` |
| The monitor stops (file stale) | `at` 301 s old: `stale`; `at` 299 s old: `fresh` (both sides of the limit) | limit set to 3000 s |
| A marker left by a dead stage agent | a marker 6 h 1 min old with no record: dropped and counted, not "working" | no expiry |
| Many markers (a loop writes 10000) | 10000 files: 50 read, the rest counted, run time under 5 s | no cap |
| A marker file that is huge, not JSON, or has a key, stage or role outside the enums | each: skipped and counted | marker read without validation |

### L3. "The file holds nothing private" (everything that goes into it)

Every input the code did not write itself gets each test value of item 5. The table lists where the value is put:

| Input | Put in it |
|---|---|
| `begin` arguments (key, stage, role) | a secret-shaped value in each; refused with a fixed message that does not repeat the value (condition 7) |
| Board title of the ticket | each value inside the title |
| An agent file's `description` | each value inside it |
| `story.jsonl` last event (`why`, `text`) | each value |
| `usage.json` | each value in every field |
| **`alarms-public.json`** (new) | each value in a line, in an extra key, in `at`, and the file's own path as the value of an extra key |
| **The monitor's state folder path** (new; it can hold the login) | the folder path is never read into any value; the test asserts the path is not in the file or in the output |
| The `claude` process's working folder and command line | each value |
| Branch names, record file names | each value in a branch name and a record name |
| `chat.jsonl` beside the results (no reader exists) | each value; none reaches the file |
| The exporter's own exceptions, stderr and journal lines (condition 7) | an exception forced in `export`; captured output holds only fixed words |
| `dev-state.json` itself and the marker folder | `git check-ignore` covers both (`services/runner/results/dev-state.json` is already matched today) |

Broken versions: one per row above, each leaving that input unfiltered; plus the whole-file scan removed, and a version
that prints the exception text.

### L4. The file's size and the lists in it

| What can grow | Check feeds it | Broken version |
|---|---|---|
| `agents` (a hundred agent files) | 100 files: 50 listed, the rest counted in `refused` | no cap |
| `role` over 120 characters | a 10000-character description: cut or refused | no cut |
| The whole file | a fixture making the file over 64 KB: the writer writes `unknown` instead; the route refuses a file over 64 KB | no size check on either side |
| Leftover temporary files of a crashed export | 20 leftovers: 5 at most removed per run, none read as the file | temporary files never removed |
| Run records read for closing markers | 3000 commits in the window: at most 500 examined, rest counted | unbounded loop |

## The eight conditions of `03-plan-decision.md`

| # | How this plan meets it |
|---|---|
| 1 | Markers are closed by the `stage:` line of records that commits added after `since`, on every local branch with `main` (`git log --all`). A record already on `main` before the branch counts. The enum is the ten values above (every `stage:` in `runs/*/*.md` plus `plan-decision`). Tests: over the real `runs/` folder, every stage there is accepted (fails when one value is removed from the enum); a fixture record named `retro.md` closes a `retro` marker; a record named `10-pm.md` with stage `product-review` closes that marker, and a record whose file name matches but whose stage differs does not (broken version: file name used). |
| 2 | The workflow table is mapped to record stage names by an explicit mapping in the script ("Compliance, first look" to `compliance-plan`, and so on). The test fails when a row of `docs/workflow.md` or of the mapping has no partner; seen to fail by removing one row (item 4c). |
| 3 | The exporter takes the development repository from `AGENT_PERCENT_DEV_REPO`, the work folder from `AGENT_PERCENT_DEV_WORK`, set in the user unit without a committed value, and writes into the results folder `serve.py` serves. A missing or unreadable repository gives `unknown`, as does an unreadable `claude` working folder; tests for each. The build record names, in words, the user the timer runs as and that it is the user of the development sessions. A test makes a second checkout of `main` with no `agent/*` branches and shows the state is still read from the development repository. |
| 4 | `within_minute.py` (item 3) measures from the stop of the stand-in session to the moment a headless browser shows both resting lines, against a second serve instance on a free port (the `AGENT_PERCENT_PORT` of AP-22), never the public show; 3 runs, each under 60 s; the same run with the interval at 120 s is recorded as the failing run. Its limit: it uses a loop that runs the real exporter every 20 s, not the systemd timer; the timer itself is proven by the follow-up below. |
| 5 | A missing alarm file gives no lines, `monitor: absent`, and changes no state; a damaged one gives `damaged`, no change of state, `refused` +1. The name and shape are now read from AP-40's merged code and docs (above), not assumed: `test_alarm_lines` builds the file with the real `Monitor` class, so a change in the monitor breaks the test. |
| 6 | No `/alarms` route is added or removed: AP-40 built none. The page uses the state file. The non-atomic write of `alarms-public.json` is handed to the `pm` as a note, not changed here. |
| 7 | `begin` and `end` refuse with a fixed message and never repeat the value; the exporter's stderr, journal lines and exception text hold fixed words only; `refused` is a number; `dev-state.json` and the marker folder are not in Git (`git check-ignore` test); alarm lines pass the allow-set, which is a second filter after the whole-file scan. Test: a known secret-shaped value to `begin`, a forced exception in `export`; the captured output holds neither the value nor the test's home path; seen to fail against a version that prints the value. |
| 8 | The build record gives, for every row of the tables above and for each condition, the mutation, the failing output and the passing output, plus the tokens used and the exporter's CPU cost measured over 10 minutes. |

## Shared files and merge order

AP-22 and AP-40 are merged, so `serve.py` (one route, a size cap, no other change) and `index.html` (one element, one
poll, one alarm list) are edited on a branch of `main`. Also touched: `.claude/skills/finish/SKILL.md` (a `begin` and an
`end` around the four agents), `tools/README.md`, `docs/workflow.md` (one sentence on marking a stage),
`docs/monitoring.md` (the page line: "the page shows it" no longer waits for AP-25), `STATUS.md`. The monitor's files
are read, never written.

## What cannot be proven on this machine, and where it goes

This machine has no monitor installed, no devstate timer, and no systemd user session driven from a test. A test must not start
a service, so the following are proven only after installation:

1. The alarm line reaching the page from the **real** monitor's file, with a real alarm, on the server where the
   monitor is installed (AP-24 installs it). Here the file is made by the real `Monitor` class with fake probes, which
   proves the shape and the filter, not the installation.
2. The **systemd timer** firing every 20 s as the project's user (linger on), and "within a minute" through that timer.
   Here a loop stands in for the timer, and the unit file is checked statically (interval at most 30 s).
3. The shape of the real `claude` process of the maintainer's session (name, working folder, `-p`). Here a stand-in is
   used; the rule is the one of `01-plan.md`.
4. The exporter's CPU cost with the timer running under the show's load.

These go, word for word, into the Definition of Done of a follow-up ticket that the `pm` files before this plan is
approved, with its own work running the checks (proposed key AP-25b, depends on AP-24, AP-41 and this ticket):

- "With the monitor installed (AP-24) and the exporter's user timer installed by this ticket's work, a real alarm raised
  on the server (as the monitor's own mutation script raises one) appears as one plain line on the page within 90 s,
  and clears within 90 s of the monitor's clearing it."
- "On the server, against a second show instance on its own port, killing the maintainer's-session stand-in and the
  operational agent's work gives both resting messages on the page within 60 s, measured through the systemd timer; the
  same measurement with the timer at 120 s is shown to go over 60 s."
- "The exporter's measured share of one core over an hour with the timer running is written in the run record."

AP-24's Definition of Done gets one item by the same route: "after the install, `alarms-public.json` exists and
`/dev-state` shows its lines" (the `pm` decides whether AP-24 or AP-25b carries it, and writes it down).

## Decisions and open points

- Without a foreman the system works only while the maintainer's session is open; the file says so (unchanged,
  accepted in the decision).
- Alarms never decide the state: an open alarm and "working" appear together.
- To the maintainer: nothing. No money, account, credential, licence doubt, deletion or loosened guard (`RULES.md` §4).
- Notes for the `pm`: (1) file AP-25b before approval; (2) AP-40's non-atomic write of `alarms-public.json`; (3) the
  monitor and the exporter both read the allowed sentences from `monitor.py`, so a new sentence there needs the
  exporter's checkout to carry it (a checkout without it drops the line and counts it; this is intended).

## Workflow observations

- A run record marks the end of a stage; every live view needs a start marker, and until AP-3's `authorize` writes it,
  the session must call `begin` (a weak point for the retro).
- The sixth item was moved here from AP-40 because it needed a browser check; the follow-up above is the same split one
  level further, for the same reason: the installation is what proves it.
