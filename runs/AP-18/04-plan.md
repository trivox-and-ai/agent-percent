---
ticket: AP-18
stage: plan
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Replaces `01-plan.md` after the maintainer's feedback. A web page on this computer shows live how an agent searches for
a way through Freedoom E1M2: its question, what it looked up, the attempt in the game, the map, and what it learned.

## What will be built

**The lab**, `services/runner/lab/`, in the container of AP-1's proof, without network: plays attempts, steers by a route
file, runs a search over small changes, and films attempts. Films an attempt by playing its input file at real speed on
a virtual screen inside the container, and writes the picture as JPEG files. Debian's packages at fixed versions.

**The operational agent**, `services/runner/agent/`, a process on the host, separate from the development sessions. In a
loop: it gets the state as text (route, where and how the last attempt ended, objects and lines near that place, the
ideas so far) and answers in a fixed form: question, what to look up, idea, reason, change of the route or search to
run, and after the result one sentence on what was learned. It follows `reference-episode.md`.

- It is called as a headless session with **no tools**, in an empty folder, so it can read and do nothing but answer. Its
  answer is data: a script checks it against the fixed form, and only numbers and known orders reach the lab.
- It runs on the maintainer's subscription, under the maintainer's eye, as decided for this phase. Before each call the
  guard of AP-17 is asked; at the limit the agent stops and the page says so. A limit on ideas per run is set at the start.
- The tokens of each idea are written down.

**The story**, one file of events, one line each: question, look-up, idea, attempt, end, lesson, record. The page shows
only what is in it, so a run can also be replayed for the page later.

**The page**, `services/web/live/`: plain HTML, CSS and JavaScript without outside parts, served by a small Python
program that listens on 127.0.0.1 only. The game picture; the present question, idea and reason in large type; the map
with the ways tried, the place of the last end and the player's place; running time, best so far, time to reach; the
last ideas with their results; Freedoom's notice and "played by a script, thought up by an AI agent". While the agent
thinks, the page says so and shows the last attempt again.

**One command each:** start, stop, status. The address is printed at the start.

## Order

1. Page with the real events and picture of the search that exists already, so that the maintainer can look at it
early. 2. The operational agent. 3. Checks of the picture and of the agent's text, the measurement, the remaining items.

## Licences

As in `01-plan.md`. The map is drawn from the level data of Freedoom (BSD-3-Clause). No font, script or picture from
outside; the page uses the fonts of the browser.

## Data this touches

- **Sent to another company:** only the text described above, to the company of the model, as every session here does.
  It holds game data and the agent's own ideas. No file, path, name or host is in it; a test checks the text.
- **Credentials:** the agent uses the login of the command line tool as it is. No script reads or copies it.
- **Shown:** the page shows the picture of the virtual screen and the events. The agent's text goes through
  `tools/check_private.py` before it is written to the story; a finding is replaced by "text withheld".
- **Reachable:** from this computer only. The server serves the page, the story and the picture, and no other file.
- **Written:** results in a folder that Git ignores. Only a short evidence file and one still picture are committed.
- **On failure:** the page says that the search stands still; messages of the engine go to the local log only.

## Decisions and open points

- The stack of the public website is decided in AP-4. This page is a prototype to learn from and binds nothing.
