---
ticket: AP-25
stage: build
role: developer
result: done
commit:
model: opus
tokens_out: total 357518
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Built under the thirteen conditions of `06-plan-decision.md` (and the eight of `03`), which win over the plans.
`tools/devstate.py` writes `services/runner/results/dev-state.json` of its own checkout; the page server answers it at
`/dev-state` with its age by the server's clock; the Agentic Lab shows it in a "Development now" block: one line for
development (working on which ticket and stage, resting for a human decision, waiting for tokens, or not known), one
line for the speedrun agent, and one line per open alarm. The file lists every agent with, for each at work, its line,
ticket, title, stage, since, next steps and the expected one, for AP-32. No model call. 76 broken versions of the code
and the documents and 9 of the page were each seen to fail, and the unchanged copy passed after them. Nothing was run
against the live show, its checkout, port 8018, its services or its container; nothing was installed.

## What was built

- `tools/devstate.py` (`begin KEY STAGE ROLE`, `end KEY STAGE`, `export`). Inputs and how each is read are in its
  docstring. The file's keys, for AP-32 and AP-60:
  - `version` (1), `written` (ISO UTC), `state` (`working | resting | tokens | unknown`), `line` (fixed sentence);
  - `operational`: `state` (`thinking | resting | tokens | fault | unknown`) and `line`, from the kind and `why` of the
    story's last event only;
  - `agents`: one entry per agent file (at most 50), plus `developer`, `decider`, any other role at work, and
    `speedrun-agent`; each `name`, `role` (one sentence, at most 120 characters, checked), `has_file`, `at_work`, and
    `work`, a list of `ticket`, `title`, `stage`, `action`, `since`, `next` (`[{"step", "if"}]`) and `expected`;
  - `foreman` (`false`), `alarms` (at most 10, each one of the monitor's own sentences), `monitor`
    (`absent | fresh | stale | damaged`), `refused` (a number).
- For AP-60 and AP-32, the ticket in work and its agent are read as: for each entry of `agents` with `at_work` true,
  `name` is the agent and each item of its `work` gives `ticket`, `stage` and `since`; with the file missing, stale
  (`/dev-state` age of 90 s or more) or `state` not `working`, no agent is named.
- Stage enum: the 11 `stage:` values in `runs/*/*.md` today (`decision` is new since the plan) plus `architecture`,
  `design` and `test-intent`; an explicit mapping of the workflow table's rows (condition 2 of 03).
- `services/web/live/serve.py`: `dev_state()` and the GET route `/dev-state` (no link followed, at most 64 KB, never
  touches presence). No `/alarms` route.
- `services/web/live/index.html`: the block `#dev` inside the Lab screen, a script block of its own with one entry,
  `startDev()`, called from `show()` for the Lab; polls every 10 s; "not known (last seen HH:MM UTC)" from the server's
  age (>= 90 s, or below -5 s); text only; at most 10 alarm lines. One more property outside the block:
  `min-width: 0` on the Lab and CV sections, because at 390 px the board list's one-line titles widened the whole Lab
  screen by 19 px (seen in the screenshot check, below). `services/runner/test_show.py` counts four script blocks now.
- `infra/prod-server/agent-percent-devstate.{service,timer}`: every 20 s, `AccuracySec=1s`; the two settings come from a
  drop-in written at install, never committed. Not in the deploy's unit list: AP-47 installs them.
- Documents: `tools/README.md`, `docs/workflow.md` and `.claude/skills/finish/SKILL.md` (marking a stage; a refused or
  failing mark is noted and the stage goes on, condition 11), `docs/monitoring.md`, `services/web/README.md`,
  `STATUS.md` (condition 13).

The start-of-build check of the plan's claims against `main`: `serve.py` takes `AGENT_PERCENT_PORT` when no socket is
handed over and its results folder is its own checkout's; `index.html` has one Lab section; the monitor writes
`alarms-public.json` whole (AP-48) with `public_line` unchanged. All claims hold. The two tickets of condition 1 are on
`main`: AP-47 (the follow-up) and AP-48 (the Bug, done).

Which user: the timer is meant to run as the project's user, which is the user the development sessions run as
(condition 3 of 03); the session check counts only processes of the exporter's own user.

## Tests and checks

| Check | Result |
|---|---|
| `python3 -m unittest tools/tests/test_devstate.py` (new) | 67 tests, OK |
| `python3 -m unittest discover -s tools/tests` | 163 tests, OK (133 s) |
| `python3 services/runner/test_show.py` | 199 tests, OK |
| `python3 tools/board.py validate` | board is valid |
| `python3 tools/check_private.py files` | clean |
| `runs/AP-25/evidence/mutations.py` | 76 broken versions, 0 not caught; unchanged copy: 65 named tests pass |
| `runs/AP-25/evidence/page_check.py` (headless Chrome, own port) | 13 cases pass; 9 broken versions fail; screenshots |
| `runs/AP-25/evidence/within_minute.py` (headless Chrome, own port) | 21.0, 20.7, 21.0 s at 20 s; 121.3 s at 120 s |
| `runs/AP-25/evidence/cpu.py` | 30 exports in 600 s, 0.183 s CPU each, 0.92 % of one core; slowest 0.62 s |

The full outputs are committed beside the scripts (`*-output.txt`); they passed `check_private.py` (condition 8).

### Seen to fail: the code and the documents (`mutations.py`)

Each broken version is an exact-text replacement in a copy of the checkout, asserted to occur once; the tests named
with it must fail, then the unchanged copy must pass. The tests run with no bytecode cache: in an earlier run one
version (L1a) passed because two versions of the same size, written within one second, shared a stale `.pyc`.

| Broken version | Row | Failing output (first assertion line) |
|---|---|---|
| 1a the tokens rule after the working rule | DoD 1 (a) | `AssertionError: 'working' != 'tokens'` |
| 1c an unreadable /proc gives resting | DoD 1 (c) | `AssertionError: Tuples differ: ('resting', "Development rests, waiting for[105 chars]et.") != ('unknown', 'The` |
| 1d the process check counts a session that ended | DoD 3 (b) | `AssertionError: 'working' != 'resting'` |
| 1e a -p or --print process counts as a session | plan, sources: session alive | `AssertionError: 'working' != 'resting'` |
| 1f an unreadable working folder of a session gives resting | condition 3 of 03 | `AssertionError: 'resting' != 'unknown'` |
| 1g a missing development repository is not unknown | condition 3 of 03 | `AssertionError: 'resting' != 'unknown'` |
| 1h a damaged usage memory counts as fine | plan, the fourth state | `AssertionError: 'resting' != 'unknown'` |
| 2a the whole-file scan removed | DoD 2 (a), DoD 5 (e) | `AssertionError: the whole file did not pass the scan` |
| 2b the record lookup returns nothing | DoD 2 (b) | `AssertionError: 'working' != 'resting'` |
| 2c current() of the guard is called | DoD 2 (c) | `AssertionError: current() was called` |
| 2d the stage taken from the file name | condition 1 of 03 | `AssertionError: 'resting' != 'working'` |
| 2e one stage of the run records left out of the enum | condition 1 of 03 | `AssertionError: Lists differ: ['decision'] != []` |
| 2f a record older than the marker ends it | condition 1 of 03 | `AssertionError: 'resting' != 'working'` |
| 2g only the current branch is read | condition 1 of 03 | `AssertionError: 'working' != 'resting'` |
| 2h the records read from the show's own checkout | condition 3 of 03 | `AssertionError: 'working' != 'resting'` |
| 4a the listing skips one agent file | DoD 4 (a) | `AssertionError: 'designer' not found in ['reviewer', 'tester', 'developer', 'decider', 'speedrun-agent']` |
| 4b a field dropped from a working entry | DoD 4 (b) | `AssertionError: Lists differ: [{'ti[241 chars]change'}, {'step': 'park', 'if': 'park'}]}] != [{'ti[241 chars]c` |
| 4c one row of the mapping removed | DoD 4 (c), condition 2 of 03 | `AssertionError: Lists differ: ['Int[117 chars]ce, second look', 'Review', 'Test', 'Deploy', 'Close', 'Retro'] ` |
| 4d no cap on the agent files | L4 agents | `AssertionError: 102 != 50` |
| 4e no cut of a long role | L4 role | `AssertionError: 9999 not less than or equal to 120` |
| 5a the board title copied without the filter | DoD 5 (a), L3 board title | `AssertionError: a made-up host name` |
| 5b an agent's description copied without the filter | L3 agent description | `AssertionError: a made-up host name` |
| 5c the story's text copied | DoD 5 (b), L3 story | `AssertionError: a made-up host name` |
| 5d the usage memory copied into the line | L3 usage.json | `AssertionError: a made-up host name` |
| 5e an alarm line copied raw | DoD 5 (c), L3 alarms-public.json | `AssertionError: a made-up host name` |
| 5f an extra key of the alarm file copied | L3 alarms-public.json | `AssertionError: a made-up host name` |
| 5g the monitor folder's path copied into monitor | DoD 5 (d), L3 monitor folder | `AssertionError: an IPv4 address in the monitor folder reached the file` |
| 5h the session's working folder copied | L3 claude process | `AssertionError: a made-up host name` |
| 5i branch names copied | L3 branch and record names | `AssertionError: a made-up host name` |
| 5j viewer chat read and copied | L3 chat.jsonl | `AssertionError: a chat line in the chat file reached the file` |
| 5k begin repeats the refused value | condition 7 of 03 | `AssertionError: a token in the output of begin reached the file` |
| 5l the exception's text printed | condition 7 of 03, L3 exceptions | `AssertionError: a token in the output of a failing export reached the file` |
| 5m the failing message holds the value | condition 8 of 06 | `AssertionError: 'devhostqzx' unexpectedly found in 'a made-up host name in the board title reached the file: d` |
| 5n the published file not ignored by Git | condition 7 of 03 | `AssertionError: 1 != 0` |
| 5o the markers' folder inside the checkout | condition 7 of 03 | `AssertionError: True is not false` |
| 6a the alarm lines ignored | DoD 6 (a) | `AssertionError: Lists differ: [] != ['disk nearly full: the lab records no new[74 chars]low']` |
| 6b the alarms replace the state line | DoD 6 (b), condition 5 of 03 | `AssertionError: False is not true` |
| 6c two alarms collapse into one | DoD 6 (c) | `AssertionError: Lists differ: ['memory low on the server: the show may be slow'] != ['disk nearly full: the la` |
| 6d a missing file says the monitor sentence | DoD 6 (d), condition 5 of 03 | `AssertionError: Tuples differ: ('damaged', ['The resource monitor has not [48 chars]ing') != ('absent', [], 'w` |
| 6e the freshness limit set to 3000 s | DoD 6 (e), L2 monitor stops | `AssertionError: 'fresh' != 'stale'` |
| 6f a time in the future believed | plan, alarm table row 3 | `AssertionError: 'fresh' != 'stale'` |
| L1a no cap of 10 lines | L1 more lines than alarms | `AssertionError: Lists differ: ['dis[724 chars]look', 'the page stopped answering: a person i[185 chars]ook'] !` |
| L1b no removal of repeats | L1 the same sentence repeated | `AssertionError: Lists differ: ['mem[39 chars]slow', 'memory low on the server: the show may[405 chars]low'] !=` |
| L1c the allow-set replaced by the plain-character rule | L1 long, control, unknown lines | `AssertionError: Lists differ: ['disk full: send tokens to the address below', [65 chars]ges'] != ['disk nearly` |
| L1d an error of the parser reaches the caller | L1 another shape, nesting, torn | `json.decoder.JSONDecodeError: Unterminated string starting at: line 1 column 42 (char 41)` |
| L1e no size cap on the alarm file | L1 larger than 64 KB | `AssertionError: Tuples differ: ('fresh', ['memory low on the server: the s[13 chars]ow']) != ('damaged', ['The` |
| L1f a damaged file gives an empty list | condition 3 of 06 (a) | `AssertionError: Tuples differ: ('damaged', []) != ('damaged', ['The resource monitor has not reported la[26 ch` |
| L1g the previous file's lines copied | condition 3 of 06 (b) | `AssertionError: Lists differ: ['memory low on the server: the show may be slow'] != ['The resource monitor has` |
| L1h a link followed | L1 a symbolic link | `AssertionError: 'fresh' != 'damaged'` |
| C4 the monitor imported from the development repository | condition 4 of 06 | `AssertionError: True is not false : the development repository's monitor code was run` |
| C5a a top-level print in the monitor | condition 5 of 06 | `AssertionError: Tuples differ: (0, 0, 'imported\n', '') != (0, 0, '', '')` |
| C5b a top-level open in the monitor | condition 5 of 06 | `AssertionError: Tuples differ: (1, 0, '', '') != (0, 0, '', '')` |
| C5c a monitor that cannot be imported is not counted | plan, alarms: import fails | `AssertionError: 0 != 1` |
| L2a a slow process scan | L2 a slow export | `AssertionError: 12.319844682700932 not less than 5` |
| L2b no lock | L2 two exports at once | `AssertionError: b'{\n "version": 1,\n "written": "2026-12-17T16:10:45Z",\n "state": "resting",\n "line": "Deve` |
| L2c a lock by a file's existence | condition 7 of 06 | `AssertionError: unexpectedly None` |
| L2d no expiry of markers | L2 a marker left by a dead stage agent | `AssertionError: 'working' != 'resting'` |
| L2e no cap on markers | L2 many markers | `AssertionError: 10000 != 50` |
| L2f a marker read without validation | L2 a bad marker | `KeyError: 'deploy-all'` |
| L2g no size cap on a marker | L2 a huge marker | `AssertionError: 'working' != 'resting'` |
| C6a AccuracySec removed from the timer | condition 6 of 06 | `KeyError: 'AccuracySec'` |
| C6b the timer at 120 s | DoD 3 (a), static part | `AssertionError: 120 not less than or equal to 30` |
| L4a no size check before the write | L4 the whole file | `AssertionError: 71147 not less than or equal to 65536` |
| L4b temporary files never removed | L4 leftovers | `AssertionError: 20 != 15` |
| L4c no cap on commits | L4 run records read | `AssertionError: 0 not greater than or equal to 1` |
| R1 the route reads a file of any size | L4 the whole file (route) | `AssertionError: {'age': 0.0, 'state': {'pad': 'xxxxxxxxxxxxxxxxxx[69980 chars]xx'}} != {'age': None, 'state': ` |
| R2 the route follows a link | L1 a symbolic link (route) | `AssertionError: {'age': 0.0, 'state': {'state': 'working'}} != {'age': None, 'state': None}` |
| R3 the route wakes the lab | plan, how the page shows it | `AssertionError: True is not false` |
| R4 the age taken as an absolute value | L2 a clock step (route) | `AssertionError: 86400.0 not less than -5` |
| P1 the page polls every 60 s | L2 within a minute (page) | `AssertionError: 60000 != 10000` |
| P2 the Lab never starts the block | DoD 1 (page) | `AssertionError: 'if (name ` |
| P3 an alarm line set as markup | L1 a line with markup | `AssertionError: Regex matched: 'innerHTML' matches 'innerHTML/outerHTML/insertAdjacentHTML/document\\.write' i` |
| P4 no draw cap | L1 the page asked to draw many lines | `AssertionError: '.slice(0, DEV_ALARMS)' not found in '\n"use strict";\n// The development system\'s state (AP-` |
| P5 the block asks for the story | plan, never wakes the lab | `AssertionError: Regex matched: '/story' matches '/story//picture//level' in '\n"use strict";\n// The developme` |
| C11a the workflow lets a failing mark stop the stage | condition 11 of 06 | `AssertionError: False is not true : the sentence is missing` |
| C11b the skill lets a failing mark stop the stage | condition 11 of 06 | `AssertionError: False is not true : the sentence is missing` |

Then: `=== unchanged copy, the 65 tests named above: pass` / `Ran 65 tests` / `OK` / `76 broken versions, 0 not caught`.

Privacy tests set `longMessage = False`, so a failure prints only the kind and the input (for example
`AssertionError: a made-up host name`), never the value or the file (condition 8; broken version 5m).

### Seen to fail: the page in a browser (`page_check.py`)

| Broken version of `index.html` | Case that failed | What the page showed |
|---|---|---|
| reads a wrong key | working: ticket and stage | "The state of development is not known (last seen ...)." |
| decides the age by the viewer's clock | the viewer's clock a day ahead / behind | "not known" both ways |
| believes a negative age (clock step) | the file a day in the future | "Development works: AP-900, ..." |
| stale limit at 900 s | a file 120 s old | "Development works: AP-900, ..." |
| alarm lines set as markup | a line with markup shown as text | an element made from the line |
| no draw cap | 50 lines in the file | 50 drawn |
| two alarms collapse into one | one line per alarm | 1 line |
| the alarms replace the state line | one line per alarm | the disk sentence in place of the state line |
| the Lab section may not shrink | screenshot at 390 px | 19 px horizontal overflow |

After them, all 13 cases pass again, and both screenshots have no horizontal overflow.

### Within a minute (DoD 3, conditions 4, 9 and 12)

A copy of the checkout and its page server on a free port of their own, a headless Chrome watching `/lab`; the stand-in
session is a shell script named `claude` in a made-up work folder (stopped by its pid file); the speedrun agent is the
copy's own `agent.py --ideas 0`, which waits for a lab answer (a stand-in beat keeps it waiting; no game, no model) and,
on SIGHUP, writes its own rest event (4 events, all `away`); the exporter runs in a loop. Each stop is made right after
an export, the worst phase. Results: 21.0 s, 20.7 s and 21.0 s with the loop at 20 s; 121.3 s with the loop at 120 s
(the failing run). The browser watched only `/lab`, which never asks for the story or the picture, and no `watched`
file appeared, so the measurement never counted as a viewer. Worst case by design values: 20 + 1 (accuracy) + 5
(export) + 10 (poll) = 36 s; the plan's 40 s with `AccuracySec=5s`.

### Screenshots (made-up state and a made-up board)

`runs/AP-25/lab-dev-1440.png` and `runs/AP-25/lab-dev-390.png`: the Lab with "Development works: AP-900, build
(developer)", the speedrun agent's line and one disk alarm.

## Deviations and limits

- The plan's 5000-line alarm file is not used: 5000 allowed sentences are larger than the 64 KB cap and so are
  `damaged` (tested in the shapes test); the cap and repeat tests use 500 lines.
- A JSON nesting of 10000 or 30000 brackets parses without a depth error in this Python, so no file under 64 KB can
  raise one; the broken version L1d lets any parser error reach the caller instead, and the torn file then fails.
- The dev block sits in the Lab screen only; the live screen keeps the speedrun agent's own panel.
- Not claimed (condition 10, AP-47's): the installed timer, the installed monitor's real alarm, a real session's
  process shape, and the CPU share over an hour. The 10-minute CPU figure above is a figure, not a gate.
- The private list of `check_private.py` is missing on this machine (its warning), so the values only that list holds
  were not checked here; the test's GitHub login reaches the scan through the test list instead.

## Workflow observations

- A stale `.pyc` can hide a broken version applied in place; a mutation script should run its tests with `-B`.
- The heavy runs took about 30 minutes of wall time in all; most of it is the 120 s failing run, which is the price of
  showing the limit on the page.
