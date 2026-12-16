---
ticket: AP-22
stage: plan-decision
role: decider
result: sent-back
model: claude-opus-5-5
tokens_in:
tokens_out: total 71108
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Sent back, on one point only. The second plan cannot meet DoD item 2 as the pm now words it. By the plan's own figures,
a viewer who arrives right after `show start` with no film stored sees motion after 2.11 to 3.62 s, and the limit is
2 s. The plan proposed only reporting that case. The pm refused that and asked the plan for a way to meet it
(`06-pm.md`). The plan was written before that wording, so it gives no way. Everything else is settled and carries
forward unchanged into a third plan: rendering off-line, keeping films across restarts, replaying only while someone
watches, the bounds on renders, and the measurements. **Replacing the window check with the input guard is not a
loosening under RULES §4.** The reasons are below. It does not go to the maintainer.

## Proposal

`runs/AP-22/05-plan.md` (developer). The first build (`04-build.md`) cut the load from 83.0 % to 5.1 % of one core.
It missed two figures: the picture moved at 3.7 distinct frames a second, against 20, and the cold start took 2.39 to
3.80 s, against 2. The second plan:

1. The engine renders each film off-line from the attempt's demo (`-viddump`, SDL `dummy` driver, JPEG at 24 frames a
   second through a pinned `capture.cfg`). There is no screen, so the film is complete whatever the load.
2. Each new best is rendered once: one render at a time, the newest best wins, at most one start in five minutes,
   `nice 10`. Films are named by the hash of their inputs and kept across restarts, at most two folders (about 230 MB).
3. Replay from stored frames only while `watched` is fresh, as built.
4. The window check, Xvfb, `xwininfo` and the grabber are removed. A guard replaces them: the command line is fixed,
   the hashes of the IWAD, `dsda-doom.wad` and the capture config are pinned, there is no `DISPLAY` and no X server,
   the log must show exactly two ` adding` lines, the exit code must be 0, and the frame count and size must be right.
   It fails closed and is seen to fail on the server with `freedoom2.wad` added.
5. DoD item 2 is reworded by the pm. The plan's own wording would have only reported the case where no film was ever
   made.

## What I checked

- The present `film.py` sets `DISPLAY=:9`, starts `Xvfb` and lists windows with `xwininfo`. The Dockerfile installs
  `xvfb`, `x11-utils` and `ffmpeg`. The plan describes accurately what it would remove.
- `services/runner/measure` reads the CPU counter of the lab container's cgroup. The page server
  (`services/web/live/serve.py`, which looks at `live.jpg` every 20 ms) runs outside that cgroup, so DoD item 1 as
  measured does not include it.
- `06-pm.md` keeps the two-second start for every arrival. It says that exempting the no-film case would be a loosening
  for the admin dialogue. It names one way the plan could meet the case: `show start` returns, and the page is served,
  only once the first film is stored.

## Options considered

| Option | Meets the DoD as now worded? | Cost on the shared, loaded server | Verdict |
|---|---|---|---|
| A. Approve the plan as written: report the no-film case separately | No. Item 2 fails by the plan's own figures (2.11 to 3.62 s) | Lowest | Rejected. Approving it would build towards a known failure, and reporting the case separately is the reading-down the pm refused |
| B. Approve with a condition that `show start` waits until a film is stored (the pm's example) | Probably. The page is not reachable until a film exists, so every arrival finds one | The first-ever start takes one render's wall time, about 30 to 60 s at load 12 to 14. Restarts with films kept are instant | Promising, but the decider would be designing it. It changes what `show start` means for the operator and for the page's availability, and compliance has not seen it. It belongs in the plan |
| C. Approve with a condition: a seed film rendered at image build time through the same guarded path, played until the first best is ready | Unclear. Whether a film inside the image counts as "no film stored" is the pm's call, not mine | About 100 MB in the image; nothing at run time | Not mine to choose: it turns on how the DoD is read |
| D. Replay the render as it is written (progressive) | No. The first frame still comes after the engine starts (2.11 to 3.62 s), and a render at about real time on one loaded core stalls a 24-a-second replay | As the plan | Rejected on the figures |
| E. Go back to a warm game on a screen | No. The first build measured 3.7 frames a second | High | Rejected |
| F. Send back for a narrow third plan that answers only the cold start, carrying the rest forward | Unknown until the plan measures | One more plan round, small | **Chosen** |

## Choice and reason

Option F. The pm's DoD now says, in plain words, that the two-second start holds right after `show start` with no film
stored. The plan's only measured figure for that case is above two seconds, and the plan has no mechanism to change
that. Under the earlier decision's condition 1, a cold case that cannot meet the limit goes back to the plan stage. It
is not built and then reported. The rest of the plan is sound, and I do not ask for it to be redone:

- **Load (item 1).** A 48 s render costs about 27 s of one core. Inside the ten-minute window that is about 4.5 %.
  Replay was 5.1 % in the first build. Together that is about 10 % against 25 %, a wide margin. On a loaded server the
  render takes longer in wall time but not in processor time, and processor time is what is measured. `nice 10` keeps
  the search first.
- **Moving picture.** The film holds 24 distinct frames a second by construction (239 of 240 measured). The weak point
  is the page server: 22.0 to 22.7 frames a second received on the loopback is a thin margin above 20.
- **At rest.** No new best means no render, and nobody watching means no replay. Item 2's resting half can be met and
  checked with the process count and the `live.jpg` change count already in `measure`.
- **Disk.** Two folders, about 230 MB, against 6.2 GB free, and bounded. The bound matters on a server where free
  space is a known worry.

The third plan only has to add the cold-start mechanism with a measured figure on the server. Compliance takes a new
look if the mechanism touches anything new.

## The guard question

**Ruling: not a loosening.** The replacement may be built without an admin request, under the conditions below.

The window check guarded one channel: something other than the game drawn on the virtual screen the grabber recorded.
It inspected the list of windows, never the pixels, and it never checked what the game itself loaded. Under the second
plan that channel no longer exists. There is no X server, no `DISPLAY` and no grabber, and the frames are the engine's
own buffer piped to a pinned encoder. A check of a screen that is gone would guard nothing. Keeping it would be a
false guard, not a stricter one.

What a stranger's picture could still pass through is the engine's inputs: a foreign WAD, a patch, a dehacked file,
a changed config whose commands run in a shell, a demo footer naming files, or a screen coming back. The new guard
pins each of these and checks the engine's log after the fact. It fails closed with the same outcome as the old one: no
film, `live.jpg` unchanged, and a `stopped` event. It also covers a case the old check let through, a foreign WAD
loaded into the game window. What neither guard covers is unchanged: what the pinned engine draws by itself, and the
engine binary, which is pinned by the Debian package version. On every channel that exists after the change, the new
guard is at least as strict. A guard is loosened when a channel that still exists is checked less. That is not what
happens here.

The ruling holds only if the removal of the screen and the new guard arrive together, and if the guard cannot be turned
off. Conditions 2 to 4 below make that checkable. If the build keeps any screen, or any path where frames reach
`films/` or `live.jpg` without the guard, the ruling falls and the question goes to the admin dialogue.

## Conditions

These are for the third plan and the build that follows it.

1. **The cold start is met, not reported.** The third plan names a mechanism under which a viewer arriving right after
   `show start`, with `results/films/` empty, sees motion within 2 s. It gives a figure measured on the server for
   that case before the build. Waiting in `show start` (option B) and a seed film (option C) are both open to it. If
   it picks C, the pm rules first whether a film in the image counts as "no film stored". If no mechanism meets the
   case, the developer files a request in `admin/requests/` and sets `blocked_by`, as `06-pm.md` says. No build starts
   in that case.
2. **The screen goes in the same change as the guard arrives.** `xvfb` and `x11-utils` leave the Dockerfile.
   `start_screen`, `windows`, `Gate`, the grabber and every `DISPLAY` in `film.py` go in the same commit that adds the
   guard. The reviewer checks that no code path writes to `films/` or `live.jpg` except after the guard passed.
3. **The guard's test hook cannot disable it.** The hook that adds `freedoom2.wad` for the failure test may only add
   inputs, never skip a check. It is reachable only from the test and the one-off server check, not through an
   environment variable or option that `show` or `lab.py` passes. A unit check proves that the hook's render is refused.
4. **A demo footer that names files is among the refused cases.** If the engine version cannot write one, the build
   record says so. The log check is the guard for it either way.
5. **The page server's cost is counted where it lands.** The ten-minute run for item 1 also records the page server's
   processor time. If the 20 ms look is shortened to keep 20 frames a second, the before and after cost of the page
   server is in the record. Item 1 is not claimed if the lab and the page server together exceed 25 % of one core.
   The point is a light server, not a light container.
6. **Carried forward from the first decision.** Conditions 2 and 3 of `02-plan-decision.md` still apply: frames counted
   at the viewer through `/picture`, and the viewer coming and going during the ten-minute run with the process count
   recorded.

## What would make me revisit this

- The pm reads "no film stored" so that a seed film in the image counts, or so that it does not. That settles option C
  for the third plan.
- A measured render on the server is much slower than 0.57 s of processor time per second of film, or a cut render
  leaves files behind. Then the bounds of five minutes and two folders are looked at again.
- Anything in the engine's output that is not the game shows up in a stored frame, for example a dsda-doom overlay or
  a message the pinned config was meant to turn off. Then the guard question is reopened, and a check of the frames'
  content is considered.
- AP-4 moves replay out of the lab to a public front. Then who owns the picture and the `watched` signal is decided
  again there.
- Free disk on the server falls below about 1 GB.
