---
ticket: AP-22
stage: plan
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Third plan. Only the cold start changes; everything else in `05-plan.md` carries forward. **`show start` does not serve
the page until a complete film is stored** (the decider's option B). No viewer can arrive before a film exists, so
every arrival is a replay of a stored film. Measured on the server: a first-ever start takes 155 s to a complete
film. A viewer's first new picture arrives 0.03 to 0.13 s after the request. Nothing goes to the maintainer.

## The choice

| Option | For | Against | Verdict |
|---|---|---|---|
| **B. `show start` waits for the first film** | Every arrival finds a film: a stranger cannot reach a page that has no film behind it. No new files in the image. It also covers `show forget` and a change of the pinned inputs, the two other ways to arrive at an empty `films/` | The first-ever start takes one render longer (measured below). While it waits, the page does not exist | **Chosen** |
| C. A seed film built into the image | Instant | Needs a pm ruling on "no film stored" first, which may go against it. It adds about 94 MB to the image on a disk that is 84 % full. It shows an attempt that is not the show's best. An image rebuilt with other pins needs a new seed | Not taken |

**What `show start` does now** (in `services/runner/show`, with the projector of `05-plan.md`):

1. `stop` as in v2: it keeps complete films and deletes unfinished render folders and engine logs (compliance
   condition 3).
2. Build the image and start the lab as today. The page server is **not** started yet. Today it starts before the lab.
3. Wait for `level.json`, as today.
4. If a complete film is stored whose recorded pins (the three SHA-256 values, the engine version) equal the present
   ones, start the page at once. Then run `agent.py --ideas 0`, as today. **This is the restart case with films kept:**
   the page is back about 1 s after the lab, and the wait for the fly does not apply. Films with other pins are
   deleted at this step.
5. Otherwise run `agent.py --ideas 0`. The lab flies the best and the projector renders it behind the guard. `show`
   waits until `films/*/complete` appears, then starts the page. **This is the first-ever case**, and also the case
   after `show forget`.
6. Print "The show is on" only after the page is up.

**Bounds of the wait.** One deadline, `FIRST_FILM = 840` s from the start of `show start`, is a constant with a check.
It is under the user service's `TimeoutStartSec=900`, so systemd never kills a start half-way. If the deadline passes,
or the lab writes a `stopped` event, `show start` runs `stop`, prints "the first film is not made" with the short
code, and exits 1. The unit is then marked failed, there is no page, and nothing is left behind. The bound of one
render start in five minutes holds across restarts: the time of the last start is kept in `films/started`. A start
that follows a cut render within five minutes waits out the rest of those five minutes inside the same deadline.

**What a visitor sees meanwhile.** Nothing listens on the page's loopback port, so the VPN's funnel answers with its
own error, just as it does during today's restarts. The page is not announced before AP-21, and what the page says
while it rests is AP-25. A visitor in this window has not arrived at the page, because there is no page.

**What the wait costs**, by the measurements below: 155 s on one core at load 5 to 8. About 117 s of that is the fly
of the best, which `show start` already waits for today, and 37 s is the render. At load 14, allow twice that, about
310 s. Add the worst five-minute wait and it comes to about 610 s, inside the 840 s deadline.

## Measured on the server (2026-12-15, 15:07 to 15:11 UTC)

Throwaway container from `agent-percent-lab`: `--network none --cap-drop ALL --read-only`, one core (`--cpus 1`),
1 GiB, `--rm`, removed afterwards. Nothing else was left running and no image was created. The running show was not
touched. The server's load average was 4.6 to 8.5 on two cores. Probe scripts are in the session's scratch folder, not
in the repository. The best attempt is this branch's `best.json`, 61.0 s long, so the film is the last 45 s plus
3 s: 48.0 s.

| Step | Measured |
|---|---|
| `docker run` to Python running in the lab | 0.86 s |
| to the level read (`level.json` in the lab) | 0.96 s |
| to the best flown (`fly` and the whole replay, as `agent.py --ideas 0` asks) | 116.7 s |
| render: engine start to first complete JPEG | 2.26 s |
| render: wall time, `nice 10`, `-viddump`, JPEG at 24 a second | 37.0 s, exit 0 |
| film | 1150 frames (1135 distinct), 94 MB, for 48.0 s (1152 expected) |
| `docker run` to film complete and split (when the page would start) | **154.9 s** |
| processor time, fly and render together (children of the probe) | 90.3 s |
| Arrival with a film stored: the branch's page server on the loopback, replay as in v2 (`watched` looked at every 0.2 s), five arrivals each after 6.5 s with nobody watching, from the request for `/picture` to the first new picture | **0.03, 0.13, 0.05, 0.13, 0.11 s**; 89 to 95 distinct pictures in the first 4 s (about 23 a second) |

The arrival times are well under the first build's 1.07 to 1.64 s. The probe left out the browser and the funnel, so
the build measures again with `measure arrive`, and that figure is the one that counts. The frame count was 1150
against 1152 expected, so the guard's frame-count check gets a tolerance of a few frames. The build calibrates it from
the engine's rule and records it, and the check is still seen to fail on a film cut short.

**Item 1 with option B.** The render now happens inside `show start`. If the ten minutes began when `show start`
returns, the render would fall outside them, against the pm's wording. So the window begins at the `show start` call:
`measure load 600` reads the lab's cgroup counter from the container's creation, so the fly and the render are both
inside. Projection: 90.3 s of 600 is 15.1 %. Add the replay while the viewer comes and goes (5.1 % watched throughout,
in the first build) and the page server's cost (decider condition 5). That is about 20 % against 25 %. The margin is
thin. If the total is over, item 1 is not claimed, and the ticket goes back to the pm with the split figures.

## The conditions, one line each

Decider (`08-plan-decision.md`):

1. Cold start met, not reported: option B. The figure measured before the build is 0.03 to 0.13 s from request to
   motion with a film stored, and a film is always stored before the page exists. The build shows it with
   `measure arrive`, its first try right after a `show start` that began with `results/films/` empty.
2. Screen and guard in one commit: the same commit removes `xvfb`, `x11-utils`, `start_screen`, `windows`, `Gate`, the
   grabber and every `DISPLAY`, and adds the guard. The record lists the commit, and a grep shows no remainder.
3. The test hook cannot disable the guard: it can only add an input. It is a function argument reached from
   `test_show.py` and the one-off check, with no environment variable and no option in `show` or `lab.py`. A unit
   check shows the hook's render is refused.
4. A demo footer that names files: the build tries to write one with dsda-doom 0.29.0. If it can, it is among the
   refused cases. If it cannot, the record says so, and the log check guards it either way.
5. The page server's cost: `measure load` also records the page server's processor time. Any change to its 20 ms look
   is recorded before and after. Item 1 is claimed only for lab and page together at 25 % or less.
6. Carried forward: frames are counted at the viewer through `/picture`. The viewer comes and goes during the ten
   minutes, and the process count is recorded.

Compliance (`07-compliance-plan.md`):

1. The test hook: as decider condition 3, with a unit check that the production entry point ignores it.
2. Pinned values: the three SHA-256 values are set from the built image. The config is read-only in the render folder.
   A check refuses a changed byte. Each film also records its pins, and step 4 above uses them.
3. No leftovers: unfinished render folders and logs are deleted in `stop`, at `show start` and on failure, and also
   when `show start` gives up. `stopped` and the start's failure message carry a short code only.
4. Evidence stays numbers and commands: `show` prints the state and a short code, never an argument, environment or
   address. The `handle_error` condition is kept.
5. Constants with failing checks: `nice 10`, one render at a time, one start in five minutes (now kept in
   `films/started`), at most two film folders (enforced), and the new `FIRST_FILM = 840`.

**New for compliance's look:** `show start` holds the page back, and two small files are added under the Git-ignored
`results/films/`. `started` holds one time. `film.json` holds the facts the page already gets in the story, so a
replay after a restart does not need the fly. Nothing leaves the machine.

## What changes in "What will be built" (05-plan.md)

- `services/runner/show`: steps 1 to 6 above, `FIRST_FILM`, and the page started last.
- `services/runner/lab/film.py`: at start, the newest complete film whose pins match is replayed without waiting for
  the fly. Each film gets `film.json` with its pins, and the time of the last start goes in `films/started`.
- `services/runner/measure`: `load` can begin before the container exists and counts from its creation.
- `services/runner/test_show.py`: checks for the page starting last, the deadline, and pins that do not match.
- `services/runner/README.md`: one line saying that a first start waits for the first film.

## Decisions and open points

- Nothing for `admin/requests/`: a way meets two seconds.
- Compliance takes a short new look at `show start` holding the page back. The decider then rules on this plan.
- The thin margin of item 1 is a risk, not a block. It is not read down.
