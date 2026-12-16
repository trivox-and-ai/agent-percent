---
ticket: AP-22
stage: plan-decision
role: decider
result: approved-with-conditions
model: claude-opus-5-5
tokens_in:
tokens_out: total 65153
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Approved with conditions. The third plan (`09-plan.md`) meets the cold start as DoD item 2 now words it.
`show start` does not serve the page until a complete film is stored, so a viewer cannot arrive at a page with no
film behind it. With a film stored, the first new picture came 0.03 to 0.13 s after the request. Holding the page
back costs about 155 s on a first-ever start, bounded by an 840 s deadline. It is acceptable: the page is not yet
announced (AP-21), a restart already shows the same funnel error today, and on a restart with films kept the page is
back about 1 s after the lab. DoD item 1 is realistic but thin, at a projected ~20 % against 25 %. It is not read down:
if the measured figure is over, the item is not claimed. Every condition of `08-plan-decision.md` is answered. Two
claims need checking in the build: the 900 s systemd timeout, and where the ten-minute window starts and ends. Nothing
goes to the maintainer.

## Proposal

`runs/AP-22/09-plan.md` (developer), the third plan. It changes only the cold start of `05-plan.md`:

- `show start` stops as before. It builds the image, starts the lab and waits for `level.json`. If a complete film
  with matching pins is stored, it starts the page at once and then flies the best. If not, it flies the best, waits
  for the projector's first complete film, and only then starts the page. "The show is on" is printed only after the
  page is up.
- One deadline, `FIRST_FILM = 840` s from the call, below a claimed `TimeoutStartSec=900`. On a timeout or a
  `stopped` event, `show start` runs `stop`, prints a short code and exits 1.
- Measured on the server at load 4.6 to 8.5: 154.9 s from `docker run` to a complete film (116.7 s fly, 37.0 s
  render). 90.3 s of processor time for the fly and the render. Arrival with a film stored: 0.03 to 0.13 s.
- Item 1's window begins at the `show start` call, and `measure load` counts the lab's cgroup from the container's
  creation. Projection: 15.1 % (fly and render) + about 5.1 % (replay, watched) + the page server ≈ 20 %.

## What I checked

- `services/runner/show` today starts `live/serve.py` (line 53) before waiting for `level.json` (line 56) and runs
  `agent.py --ideas 0` (line 61). The plan describes the present order correctly.
- `services/runner/measure` reads `usage_usec` from the lab container's cgroup and takes the difference over a
  window that starts when `measure` is called (`load`, line 140). It cannot yet count from the container's creation,
  and the plan lists that as a change. `usage_usec` does count from the cgroup's creation, so the change is feasible.
- No `TimeoutStartSec` and no systemd unit appear anywhere in the repository outside `09-plan.md`. The 900 s figure,
  which the 840 s deadline is set against, cannot be checked from the code. See condition 2.
- `measure arrive` labels a try "cold" or "warm" by whether a complete film exists. Under option B every reachable
  try is "warm". The plan's claim stands only if the first try is taken right after a `show start` that began with an
  empty `results/films/`. See condition 1.

## Options considered

| Option | Cold start (item 2) | Visitor during the wait | Item 1 | Verdict |
|---|---|---|---|---|
| A. Approve option B as planned, unconditionally | Met by construction | Funnel error, about 155 s on a first-ever start, up to 840 s | ~20 %, thin | Close, but two claims are unverified (the systemd timeout, the window's ends), and the restart case's arrival during the fly is not measured |
| B. **Approve option B with conditions that make those claims checkable** | Met | As A, bounded and failing closed | As A, and claimed only if measured at or under 25 % | **Chosen** |
| C. Send back for a seed film in the image | Depends on a pm ruling on "no film stored" | Instant page | Lower (no render at start) | Rejected: 94 MB more on a disk that is 84 % full, it shows an attempt that is not the show's best, and the plan gives sound reasons against it |
| D. Send back to widen item 1's margin first, for example by not flying the best when only a render is needed | Met | As A | Possibly ~10 % lower | Rejected as a precondition: a 20 % projection is a pass on paper, and the DoD already says what happens if it fails. Kept as the first lever (see "revisit") |
| E. Escalate: is holding the page back "unpublishing public content" (RULES §4)? | Not applicable | Not applicable | Not applicable | Rejected: nothing published is removed. The page is down for a bounded time during a start, as during any restart today. No channel or account setting changes |

## Choice and reason

Option B.

**The cold start meets the DoD as written.** Item 2 asks that the picture moves within two seconds on every arrival,
"counting a try right after `show start` with no film stored". Under this plan, `show start` is the command that ends
when the page is up. A try right after it is a try at a page that already has a film. It is not a reading down. The
pm named this way in `06-pm.md`, and the earlier decision listed it as open to the plan. The case still has to be
shown as the DoD says: the try starts from an empty `results/films/`, not from a stored film. The measured 0.03 to
0.13 s leaves wide room under 2 s, even with the browser and the funnel added.

**Holding the page back is acceptable.** While `show start` runs, nothing listens on the page's port, and the visitor
gets the funnel's error, which is what a restart shows today. It lasts about 155 s at the measured load, and about
310 s at load 14. It happens only on a first-ever start, after `show forget`, or after a change of the pinned inputs.
On a restart with films kept, the page is back about 1 s after the lab, and it has a film to show from its first
request. The deadline fails closed: no page, no leftovers, a short code, exit 1.
The page is not announced before AP-21, and what it says while resting is AP-25. A visitor who meets an error page
during a deliberate start has not "arrived" at a page that fails the two seconds. They found no page. That is an
availability matter, and the ticket makes no availability claim for the start itself.

**Item 1 is realistic, not safe.** Processor time, not wall time, is what is counted. The load on the server
stretches the fly and the render in time but not much in processor seconds. 90.3 s was measured under load and
limited to one core, so it is a fair figure. The replay's 5.1 % was measured in the first build. The page server's
share is unknown, and the margin of about 5 points (30 s of one core over ten minutes) is the size of what a Python
loop looking every 20 ms could cost. So the outcome may go either way. That is acceptable, because the plan and the
DoD agree on what happens if it is over: item 1 is not claimed and the ticket goes back to the pm with the split
figures. What I will not accept is a window that quietly shrinks. Condition 3 fixes its ends.

**The earlier conditions** (`08-plan-decision.md`) are all answered:

1. Cold start met, not reported: option B, with a measured arrival figure. Accepted, made exact by condition 1 below.
2. The screen goes with the guard in one commit, with a grep showing no remainder: accepted as written.
3. The test hook is a function argument only, with no environment variable or option, and a unit check shows its
   render is refused: accepted.
4. A demo footer naming files is tried with dsda-doom 0.29.0 and refused, or its impossibility is recorded: accepted.
5. The page server's processor time is in `measure load`, and item 1 is claimed only for the lab and the page server
   together: accepted.
6. Frames are counted at the viewer through `/picture`, and the viewer comes and goes with the process count
   recorded: carried forward, accepted.

The ruling in `08-plan-decision.md` that the input guard is not a loosening still holds. Nothing in the third plan
brings a screen back.

## Conditions

1. **The cold try is the DoD's try.** `measure arrive` (or its record) shows, for the first try, that
   `results/films/` was empty when `show start` was called and that the try began within a few seconds of
   `show start` returning. It also shows a try right after a restart with films kept, **taken while the fly of step 4
   is still running**, and a try right after a new best. Each is under 2 s through the browser path the page uses.
2. **The deadline is set against a timeout that exists.** The build names the unit that runs `show start` and records
   its `TimeoutStartSec`, or, if no unit runs it, drops the claim from the plan's reasoning. In either case,
   `FIRST_FILM` stays below whatever kills the start, and `test_show.py` checks that a missed deadline leaves no
   page, no lab and no unfinished render folder.
3. **The ten-minute window has fixed ends.** Item 1's figure is the lab's and the page server's processor seconds from
   the `show start` call to 600 s after it, divided by 600 s. The window does not start at the container's creation
   or at `show start` returning. The record gives the fly, the render, the replay and the page server separately.
4. **No build before compliance clears this plan.** The plan asks compliance for a short new look at the held-back
   page and the two new files under `results/films/`. Its record (`10-compliance-plan.md` or the next free number)
   comes before the build, as stage 7 requires.
5. **The frame-count tolerance is narrow and seen to fail.** The tolerance calibrated from the engine's rule (1150
   against 1152) is a constant with a check, at most a few frames, and a film cut short by more than it is refused in
   a test.

## What would make me revisit this

- Item 1 is measured over 25 %. The first lever is then to skip the fly when a render needs only the stored demo, or on
  a restart where `film.json` already holds the story. That is for the pm and the next plan, not a reading down.
- A first-ever start at real load takes more than about 600 s, or misses the deadline more than once. Then the seed
  film (option C) is looked at again, with the pm's ruling on "no film stored".
- The pm or the maintainer finds that the page being down during a start matters to visitors, for example once AP-21
  announces it. Then a holding page belongs to AP-25, not here.
- Free disk on the server falls below about 1 GB, or a film folder exceeds the two-folder bound.
- Any frame of a stored film shows something that is not the game. The guard question in `08-plan-decision.md` is
  reopened.
