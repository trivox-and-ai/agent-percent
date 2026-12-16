---
ticket: AP-22
stage: compliance-plan
role: compliance
result: clear
commit: 18f4180dcae1693c1578ff6c0dbae3d92d93c91b
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 21471
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. The design adds no new outward flow, no money, no new licence. It reduces what runs. One point the build must
close: the page server's default error path writes a viewer's address to stderr.

## What was done

Read the ticket and `01-plan.md`; checked `services/web/live/serve.py` for how logging and errors are handled today.

1. **What it touches.** Viewer presence (a count of open streams, never who), frames of Freedoom gameplay that already
   passed the AP-18 window check, load measurements of the server. No credentials, no model calls.
2. **Where it ends.** `results/watched` (one word) and `results/films/` on disk, both gitignored (`services/runner/results*/`),
   bounded at about 200 MB. The picture on the page is unchanged. Nothing is sent to another company. The run record gets
   measurement numbers only.
3. **Less data.** The design is already minimal: presence is a boolean file, not a log; stored frames are only the
   ones already shown; unfinished recordings are deleted; older films are deleted.
4. **Failure.** A cut recording is deleted and never replayed; a complete mark is written last. Good. Not covered: what
   the page server writes when a handler or the new toucher thread fails (see below).

## Evidence

- `serve.py` line 99 silences `log_message`; line 96 catches broken pipes in the stream loop.
- It uses `ThreadingHTTPServer` with no `handle_error` override. The standard library's `handle_error` prints the client
  address and a traceback to stderr for any other exception in a handler (a timeout, a reset outside the caught block,
  an error in new code). Stderr goes to the service journal. That would keep a viewer's address, which the plan says it
  never does.

## Decisions and open points

Required in the build (the second look will check each):

- Override `handle_error` on the page server so no client address or connection detail is printed (print the exception
  type only, or nothing). Add a unit check that forces a handler exception and fails if stderr holds an address.
- `measure` and `show status` print counts only, never `ss` lines or addresses; the same for any error path in them.
- The before/after measurement evidence in the build record holds numbers and commands only, no process arguments,
  environment, or connection lists.

Notes, not blocks:

- Restarting the service from this branch to measure is the coordinator's window, as the plan says; it spends no money
  and changes no account.
- Presence of viewers at the page is at most a count and a file timestamp; fine for a public project, and stays so as long
  as nothing writes it to the story or the log.
- Many public viewers and what the page says at rest are AP-4 and AP-25.

## Workflow observations

None.
