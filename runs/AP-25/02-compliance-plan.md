---
ticket: AP-25
stage: compliance-plan
role: compliance
result: clear
commit: 543bb07884ab3928e00f8b073c46a86ec751e4e6
model: claude-sonnet-5-5
tokens_out: total 22659
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. The design publishes one present-state file built from enums, checked keys and filtered text, with a
whole-file scan before the rename and a fallback to `unknown`. Nothing private, no licence, no money. Three
conditions are carried into the build as notes, none blocks.

## What was done

Read the ticket and `01-plan.md` and answered the four questions.

1. **What it touches.** Run records and branch names in Git (public already), the usage guard's memory, the
   operational agent's story (last event only), AP-40's public alarm lines, board titles, agent file descriptions, and a
   yes/no "a maintainer session is alive" from the process table. Marker files hold a key, a stage, a role and a time.
2. **Where it ends.** Markers: a private state folder outside the repository. The result: `dev-state.json` in the results
   folder, served read-only at `/dev-state` and drawn on the page, so it is published. Not sent to any other company.
   No model call.
3. **Less data.** The plan already copies no free text: enums, `AP-\d+`, fixed sentences per stage. Process scan keeps no
   path, PID or command line. Only the present state is exported, no history. Old markers are dropped after 6 hours.
   Nothing more can be cut.
4. **Failure.** A value that fails the filter becomes "(hidden)"; a failed whole-file scan or unreadable input gives
   `unknown`, never "working" by guess. The write is atomic.

Presence of the maintainer's session is shown on the public page. The maintainer asked for it, it is present state
only, and the plan names it. Accepted as a decision, not a leak.

## Evidence

Plan sections "The file", "Telling the three states apart", the DoD check table (a known value of each kind is put into
every input, with mutations that show the check fails) and the "Decisions" note on presence.

## Decisions and open points

Notes for the build (the second look will check them):

- `begin` and `end` refuse bad values: the error message must not echo the refused value (a secret passed by mistake as
  an argument would reach the terminal, which is on the stream). Use a fixed message, and test it.
- The exporter's stderr, journal lines and any exception text must not carry input values, paths or the host name; the
  fixed-words rule covers the file but the plan does not say it covers logs. Test that a failing run prints only fixed
  words.
- `dev-state.json` and the marker folder must stay out of Git (`.gitignore` or a path outside the tree), and the
  `refused` counter holds a number, never the refused text.
- Joining AP-40's alarm lines: they are read from AP-40's public file, which must come from AP-40's own scan. Here they
  are filtered a second time, as planned. Keep that.
- Licences and terms: nothing is added (standard library, no new dependency, no third-party service). Money: none; a user
  timer on the project's computer.

## Workflow observations

Start markers depend on the session remembering `begin`; the plan names this as a weak point. Compliance has no
objection, but a missed `begin` makes the page say "no stage running", which is true to what is known.
