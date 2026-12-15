---
ticket: AP-25
stage: plan
role: developer
result: done
commit:
model: claude-opus-5-5
tokens_out: not available to this agent
started: 2026-12-15
ended: 2026-12-15
---

## Summary

A script, `tools/devstate.py`, reads the stage markers, the run records in Git, the usage guard's memory, the
operational agent's story and the alarm file of AP-40, and writes one public file, `dev-state.json`, every 20 seconds,
with no model call. Every field is built from fixed words, enums and checked keys; no free text from any input is copied.
The page fetches it and shows one line. There is no foreman: the file says so, and says "resting" whenever the
maintainer's session is gone.

## What will be built

### Where the state comes from today, and the gap

Development runs only inside the maintainer's admin session, which starts one background agent per stage. A run record
is written when a stage **ends**, so the records alone cannot say what runs **now**. Three sources, all read by script:

| Source | Says | Read how |
|---|---|---|
| **Stage markers** (new): `tools/devstate.py begin <KEY> <stage> <role>` and `end <KEY> <stage>`, one small JSON file each in a private state folder (`$XDG_STATE_HOME/agent-percent-dev/`, never in the repository). The session that starts a stage agent runs `begin`; the `finish` skill gets a `begin` and an `end` around its four agents. When AP-3 exists, `runlog.py authorize` calls `begin`; the foreman of AP-8 does the same. | which ticket and stage run, and since when | file read |
| **Run records in Git**: a marker is closed by itself once a commit after its `since` adds `runs/<KEY>/NN-<stage>.md` on any `agent/<KEY>-*` branch (the worktrees share one object store, so no worktree path is needed). A marker older than 6 hours with no record is dropped and counted. | the stage ended | `git log --since --diff-filter=A --name-only` |
| **Session alive**: a process of this user named `claude`, not started with `-p`/`--print` (the guard's probe and the operational agent's thinking are excluded), whose working folder is inside the project's work folder. Only a yes or no leaves the scan; no path, PID or command line is kept. | someone is connected | `/proc`, with a root that tests can replace |
| **Usage guard's memory**: `usage.json` in the guard's cache folder, judged with the guard's own `checked()` and `over()`. `current()` is never called, so the exporter never asks a model. | over 80% of a window, and the reset time | file read |
| **Operational agent**: the last event of `story.jsonl` (`rest` and its `why`, or anything else = thinking) | the speedrun agent works or rests | last line, kind and `why` only |
| **AP-40 alarms**: `alarms-public.json` in the monitor's state folder (same rule as `monitor.py`'s folder function; imported once AP-40 is merged) | open alarms | file read |

### Telling the three states apart (in this order)

1. **waiting for tokens**: `over()` names a window not yet reset. Line: "Development waits for some tokens until 18:00
   UTC." (Every session is denied anyway at that point, so this wins over a stale marker.)
2. **working**: a session is alive **and** at least one marker is open. Line: "Development works: AP-25, plan
   (developer), since 14:02 UTC." With several open markers, the oldest is the line; all are in the list.
3. **resting, waiting for a human decision**: no session alive, or a session alive with no open marker. Lines:
   "Development rests, waiting for a human decision. It works only while the maintainer's session is open; there is no
   autonomous foreman yet." and "The maintainer's session is open; no stage is running."
4. **unknown**: an input cannot be read, or the writer refused a value. Line: "The state of development is not known
   right now." Never "working" by guess.

### The file: `services/runner/results/dev-state.json` (allow-list)

Written atomically (temporary file, rename) into the results folder `serve.py` already serves from, in whichever
checkout the show runs from (AP-41 moves it; the timer is installed with the show). Exactly these keys; the writer
refuses any other and validates each value:

- `version` 1; `written` (ISO UTC); `state` one of `working | resting | tokens | unknown`; `line` (from a fixed template)
- `operational`: `state` `thinking | resting | tokens | fault | unknown`, `line` from the same fixed sentences the page
  uses today; the story's own text is never copied
- `agents`: one entry per file in `.claude/agents/`, plus the operational agent, plus any role at work without a file
  (`developer`, `decider` today), each `name`, `role` (first sentence of the agent file's `description`, at most 120
  characters), `has_file`, `at_work`; for one at work also `ticket` (`AP-\d+`), `title` (from the board file),
  `stage` (enum from `docs/workflow.md`), `action` (a fixed line per stage, such as "writes the implementation plan"),
  `since`, `next` (list) and `expected`
- `alarms`: at most 10 plain lines from AP-40's public file
- `foreman`: `false` and the fixed sentence "Stages are started by the maintainer's session; the foreman (AP-8) does
  not exist yet."

`next` and `expected` come from a table in the script copied from `docs/workflow.md` (for example review: `merge` to
test, `change` to build, `park`; expected `merge`; plan: compliance-plan, expected `clear`). A test parses the stage
column of `docs/workflow.md` and fails when the table names a stage the document does not, or the other way round. AP-3's
`runlog.py next` replaces the table when it exists.

Text that is not an enum or a key (`title`, `role`, `alarms`) must match the plain-character set of `agent.py` (`PLAIN`),
must not hold this computer's host name or login (`agent.py`'s `own_names` rule), and must pass `check_private.Scan`. A
value that fails is replaced by a fixed word ("(hidden)") and counted in `refused`; the file is then scanned whole once
more before the rename, and on any finding the whole file is written as `unknown`.

### Who writes it, when

A user timer every 20 seconds (`infra/prod-server/agent-percent-devstate.{service,timer}`, beside AP-41's show unit and
AP-40's monitor timer, no administrator rights) runs `tools/devstate.py export`. `begin` and `end` also export at once.
No model is called; cost measured over 10 minutes on the server and written in the build record (target under 1% of
one core).

### How the page shows it

`serve.py` gets one read-only route, `/dev-state`, that returns the file or `null`; the method stays GET only, the
host check stays. `index.html` gets one line under the agent's panel, polled every 10 seconds: the `line`, plus one
line per alarm. When `written` is older than 90 seconds the page says "The state of development is not known (last seen
14:02 UTC)." AP-32 draws the `agents` list; this ticket draws nothing more.

### Shared files (merge order)

- `services/web/live/serve.py`: AP-22 adds `Presence` and `AGENT_PERCENT_PORT` (AP-41 relies on it); AP-40 plans an
  `/alarms` route. Proposal: the alarms reach the page through `dev-state.json`, so AP-40 needs no route of its own; if
  `/alarms` lands first, the page uses `/dev-state` and the route is removed here with a note. This ticket builds after
  AP-22 is merged and rebases on it.
- `services/web/live/index.html`: AP-22 changes two lines; AP-25 adds one element and one poll.
- `alarms-public.json` of AP-40 is read, never written; its form (list of lines) is the interface.
- `.claude/skills/finish/SKILL.md` (begin and end), `tools/README.md`, `docs/workflow.md` (one sentence on marking a
  stage), `STATUS.md`.

## Definition of Done: the check for each item, and how it is seen to fail

| DoD item | Check | Seen to fail by |
|---|---|---|
| One line on the page: working (ticket, stage), resting for a human decision, waiting for tokens | `tools/tests/test_devstate.py`: three fixture inputs give the three lines; a page check in a real headless browser (as `runs/AP-18/evidence/page_check.py`) against a test server shows each line and the "not known" line for an old file | mutations: the page reads a wrong key; the tokens rule placed after the working rule |
| From the run records and the usage guard, through a file with nothing private; the scan runs on it | a test stubs `check_private.Scan` with a recorder and asserts it saw every text field and the whole file; a marker is closed by a fixture commit adding the record | mutations: the final whole-file scan removed; the record lookup returns nothing |
| With nobody connected, both systems show the resting message within a minute | test with a fake `/proc` and a fake clock: the session process disappears, the next export (at most 20 s later) says resting; the timer unit's interval is asserted at most 30 s. On the server, against a test show (AP-36's port, never the public show): a stand-in `claude` process is killed and `show think` gets SIGHUP; timestamps of the kill and of both `resting` states in the file are recorded, each under 60 s | mutations: the process check ignores a dead session; a timer of 120 s |
| Every agent listed; for each at work: one-line action, ticket, stage, since, next stages and the expected one | test: every `.claude/agents/*.md` is in `agents` (a fixture adds one); a working entry has all fields; the workflow-table check above | mutations: the listing skips one file; a stage removed from the table |
| No host name, path outside the repository, address, account or viewer chat; a known test value of each kind into the inputs fails when it reaches the file | test assembles at run time (so the test file itself passes the commit hook) a host name, the real host name and login, a home path, an IPv4 and IPv6 address, an email, a GitHub-style login and token, and a chat line; puts them into the marker arguments, the board title, an agent file's description, the story's last event, `usage.json`, the alarm lines, the process's working folder and command line, a branch name, and a `chat.jsonl` beside the results; asserts none is in the file's bytes and that `refused` counts them | mutations: the title copied without the filter; the story's text copied; the alarm line copied raw |

The `begin` command refuses a key, stage or role that is not in its enum or form, so nothing reaches a marker file but
those words and a time.

## Decisions and open points

- **What is honest without a foreman:** the system works only while the maintainer's session is open, and a stage is
  "running" only if the session marked it. The file carries `foreman: false` and the page says so in the resting line.
  A stage nobody marked shows as "session open, no stage running", which is true of what is known.
- **Presence of the maintainer:** the page will show when the maintainer's session is open. That is what the maintainer
  asked for, it is only the present state (no history in the public file), and the operational agent already shows "the
  maintainer left". Named for compliance; not a request.
- **Stand-in for chat:** there is no viewer chat yet; the exporter has no reader for it. The test proves a chat file
  beside the results does not reach the state file.
- **To the maintainer:** nothing. No money, account, credential, licence doubt, deletion or loosened guard (`RULES.md`
  §4). The user timer runs as the project's user, like AP-40's.
- Possible sub-task for the architecture stage (ticket comment): when AP-8 exists, the foreman writes the markers and the
  session-alive rule changes to "foreman alive".

## Workflow observations

- A run record marks the end of a stage, never its start; every live view (this, AP-32) needs a start marker. AP-3's
  `authorize` is the natural owner; until then the session must remember `begin`, which is a weak point the retro should
  watch.
- Three open tickets (AP-22, AP-40, AP-41) touch `serve.py` or the results folder at once; merge order matters more
  than the code.
