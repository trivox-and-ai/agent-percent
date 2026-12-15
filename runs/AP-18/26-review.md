---
ticket: AP-18
stage: review
role: reviewer
result: change
commit: f8a78ee4480383ce9a9669091578f0282cd47475
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 30654
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Change. The new `show open` is correct and its check passes, but the item that asks for a real browser at the printed
address has not been run. The ADR-003 timing item is proven by earlier evidence and still unticked.

## What was done

Read the ticket, the diff since `base` (outside `runs/`), `24-build.md`, `23-pm.md`, `19-test.md`. Ran
`python3 -m unittest services.runner.test_show.Address` (2 tests, OK). Did not start the show, a lab container or a browser.

Definition-of-Done items (the first 12 are ticked in the ticket; their proof is the round-3 test `18-test.md` at `555090c`,
and since then only `services/runner/show`, `test_show.py` and agent or skill files changed, no lab, page or agent code):

- Agent invents (5 items), viewer follows (3 items), VPN-only page with a failing check, picture-only check, load measured:
  ticked, proven at `555090c` by `18-test.md`; the diff since does not touch the code those runs exercised.
- **Start / print address / real browser / stop: UNPROVEN.** `show open` changed in `6544efe`. The unit check
  passes here and the builder showed it failing against `023dba4`. But no run since shows a real (headless) browser
  rendering the page at the printed address; `24-build.md` says so itself ("Still to prove"). `19-test.md` ran on
  `555090c`, before the change to `show`, and its row 10 used a stand-in.
- **ADR-003 timing, versions, pins: proven, not ticked.** `19-test.md` rows 19 to 25 (18.89 s twice, equal to a second read;
  route, engine and data versions; pins equal) ran on code the diff has not touched since. The box is still `[ ]`.

## Evidence

Things I tried against `show open` in the clone (via the unit class, which strips `AGENT_PERCENT_HOST`, `DISPLAY`,
`WAYLAND_DISPLAY`): unset and empty give `http://127.0.0.1:8018`; one, two and a leading-comma list give the first name
over https; all exit 0. Read the shell: `,,` falls to the local address, no injection, the value is only echoed. With a
`DISPLAY` set and `xdg-open` present a failure is ignored; fine. The printed public name goes to the terminal (the
builder notes this for AP-5/AP-21); not a finding now since the page is not on air.

## Findings

1. **Blocking.** `board/in-review/001-AP-18.md` first item of "It runs safely" is unticked, and the code it covers
   (`services/runner/show`) changed after the last test. Needs a tester run on `f8a78ee` or later: `show start`, `show open`,
   the headless Chrome on the server opening the printed address, a screenshot in `runs/AP-18/evidence/`, `show stop`.
2. **Blocking (bookkeeping).** The ADR-003 timing item is `[ ]` though `19-test.md` rows 19 to 25 prove it. The next test record
   should tick it with that pointer, as `23-pm.md` line 75 says.
3. **Note.** `board/backlog/006-AP-4.md:27` and `docs/adr/ADR-002...:33` still say "real desktop" for the former personal
   computer (listed in `24-build.md`); for the pm or architect, not this ticket.
4. **Note.** The ticket comment at line 85 ("README still says from this computer only") is history now.

<!-- The session expanded the short hash f8a78ee in the commit line to the full hash, which the board tool requires; nothing else was changed. -->
