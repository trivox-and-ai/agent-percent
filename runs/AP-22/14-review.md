---
ticket: AP-22
stage: review
role: reviewer
result: merge
commit: 2aa27c50d0fddf8ff1759b44162995ad56efe25c
model: claude-sonnet-5-5
tokens_out: total 38761
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Merge. The change does what the ticket's three items ask, as far as I could check without starting the show. All 83
checks pass here. No finding is blocking. Two limits of the builder's measurement are notes.

## What was done

Read the ticket, `git diff base...HEAD -- . ':!runs'`, and `runs/AP-22/12-build.md`. Ran `python3 services/runner/test_show.py`
and `python3 tools/board.py validate`. Read the guard in `lab/film.py`, the presence logic in `web/live/serve.py`
and the diff since the measured commit (7a8ae69).

## Definition of Done

1. **At most 25 % of one core over ten minutes from `show start` with no film stored; picture still moves.** Proof in
   `12-build.md`: 20.5 % (lab 19.4 %, page server 1.1 %), split by phase, 23.6 distinct pictures a second received. I did
   not re-measure: I was told not to start the show or a lab container. The run was on this server. The code it
   exercised (`film.py`, `lab.py`, `measure`, `serve.py`) is unchanged since. The only runtime change since is
   `show`'s `address`/`open` and the last line of `start` (the printed address). Accepted on that basis.
2. **At rest nothing rendered, replayed or written; film off-line, once per best, at most one start in five minutes,
   kept across restarts; picture moves within two seconds on every arrival.** Proof: record shows engine 0, encoder 0,
   `live.jpg` unchanged at rest; three renders for three new films, none at the restart; tries of 0.10 to 0.22 s for
   cold start, restart and new best. The five-minute bound is shown by unit checks and a mutation only. Unit checks
   (`RENDER_EVERY`, `render_turn`, `tidy`, the replay only while watched) pass here.
3. **Measured on the server, in the record with the method; seen to fail first.** The method and figures are in
   `12-build.md`. The failing run is the 83.0 % before-figure of the first build and 32 of 81 new checks failing on
   the old tree; 20 of 21 mutations were caught, and the survivor is argued equivalent. I re-ran none of these.

## Evidence

- `python3 services/runner/test_show.py` at 2aa27c5: `Ran 83 tests ... OK`.
- `python3 tools/board.py validate`: board is valid, 27 tickets.
- `git diff 7a8ae69 HEAD -- services` touches only `show` (address, open) and `test_show.py` (Address checks).
- Guard read (`film.py`): fixed command line, pinned hashes of the WAD, engine WAD and capture config, refusal of
  DISPLAY, X socket or X process, environment built from nothing, checks on exit, log, frame count and size. The
  guard trusts no variable an agent sets; the hook arguments are not reachable from the lab (a check covers it).
- Searched changed files for `/home/`, addresses and tokens: none. `AGENT_PERCENT_PORT` is a plain port number.
- `serve.py` now writes a `watched` file with the word "watched" only; no viewer data is kept.
- Not tried: a live run, a real browser, the public funnel.

## Findings

- note, `runs/AP-22/12-build.md`: the five-minute render bound and a real browser through the public funnel were
  not measured live. Unit checks cover the bound; the funnel adds some latency to the two-second item that the
  loopback tries cannot show.
- note, `services/runner/show` (merged AP-18 head, after the measured run): `show start` now prints the public
  address and `show open` is changed; a small change after the measurement that was not re-run. The unit checks pass.
- note, `services/runner/show`, comment about unit `agent-percent-show` and its 900 s timeout: the unit lives outside
  the repository and the check reads only the comment.
- note, `board/in-review/001-AP-22.md`: the Definition-of-Done boxes are unticked; the build record says this is
  deliberate.

## Decisions and open points

None blocking. After merge, the maintainer or the next ticket may re-measure through the public address.

## Workflow observations

The build record is long but its summary is enough to read first. The measured and merged heads differ by the AP-18
merge; the record says so.
