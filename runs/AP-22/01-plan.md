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

The lab films the best attempt again and again, whether anyone watches or not, by running the game, a screen grabber
and a window check for every replay. The plan: film each attempt once, keep its frames, and replay them from disk; and
film or replay only while the page server reports a viewer. The game and the grabber then run only for a new attempt
that someone is watching.

## Present load (measured 2026-12-15, 13:29 to 13:31 UTC, on the server)

- **Method.** The lab container's cgroup counter `cpu.stat` `usage_usec`, read before and after a window of 120.3 s;
  the same for the page server's service cgroup. Per process: `top -b -n 2 -d 5`, second sample. Open connections to
  the page counted with `ss` (count only, no addresses). Read-only; the show was neither restarted nor given orders.
- **State.** The agent resting (`show start` only), the best attempt replayed; one connection open to the page.
  The container runs with a limit of one core (`cpu.max` 100000/100000).
- **Result.** The lab: **72.0 % of one core** on average, held back by its limit in 237 of about 1200 periods
  (throttled 4.1 s), so it would take more without the limit. The page server: 0.9 %. Per process in the container:
  the grabber `ffmpeg` 31 %, the game `dsda-doom` 30 %, `Xvfb` 5 %, the lab's Python 3 % (it starts `xwininfo` for
  every frame). The ticket's earlier figure was 84 %. The server's load average was 8 to 9 on two cores at the time,
  most of it from work outside this project; the lab's part is its share of one core.

## The cause

`film.Projector.run` loops forever over the present film. Each round starts the game on the virtual screen, starts
`ffmpeg` to grab the screen 24 times a second and encode each frame as JPEG at 960x720, and lists the windows for every
frame before publishing it. Nothing asks whether a viewer is there, and nothing keeps the frames of the previous round,
so the same 45 seconds are rendered, grabbed and encoded from scratch every 50 seconds.

## What will be built

**1. A film is recorded once and replayed from its frames** (`services/runner/lab/film.py`).
While the projector records an attempt, every frame that passed the window check is also written to
`results/films/<n>/<frame>.jpg` with its time. When the recording ends whole, the folder is marked complete. Showing
the same film again copies the stored frames to `live.jpg` at their recorded times: no game, no grabber, no window
check, because only frames that passed the check were stored. A recording cut short (a new attempt, or the viewer left)
is deleted, never replayed. The `film` event in the story is written as now, with `again: true`, so the page and its map
do not change.

- Disk: a frame is about 87 KB; a film of at most 48 s at 24 frames a second is up to about 100 MB. Only the film being
  shown and at most one being recorded are kept; older folders are deleted when a new film is complete. The server has
  6.2 GB free; the bound is about 200 MB.
- Frame rate stays at 24 at rest. Once nothing is rendered or encoded, copying a stored frame costs little; a lower
  rate would make the picture worse for no measurable saving. (Rejected as the main fix: a lower rate or smaller picture
  while recording. The game still runs at full speed and the encoder still runs, so it would not reach 25 %.)

**2. Recording and replaying only while someone watches** (`services/web/live/serve.py`, `film.py`).
The page server counts the picture streams it has open and the pages that asked for `/story` in the last three
seconds. While either is above zero, a thread touches `results/watched` every half second; the file holds only the
word `watched`, nothing about who. The projector checks the file's age before and during each film:

- older than five seconds (the grace covers a reload of the page): it stops the game and grabber, discards an
  unfinished recording, pauses a replay, and waits without spending anything but a check every 0.2 s;
- fresh again: it replays the stored film at once, or starts recording the present one. The game's window is up in
  under a second today; the target is a new frame on the page within two seconds of the page opening.

The latest picture stays in `live.jpg`, so a page that opens sees it at once while the film begins.

**3. Cheaper checks while recording** (optional, only if the measurement after 1 and 2 needs it): list the windows a
few times a second instead of for every frame, with frames held back until the next listing as now. Not planned unless
needed; the window rule of AP-18 is not loosened either way.

**4. A measuring script** `services/runner/measure` (shell, read-only): reads the lab container's cgroup counter over
a window given in seconds and prints the average share of one core, the count of `dsda-doom` and `ffmpeg` processes in
the container sampled every second, and how often `live.jpg` changed. `show status` reports the same in one line.

## How each Definition-of-Done item is measured, and seen to fail first

| DoD item | Measurement | Seen to fail first |
|---|---|---|
| At rest, at most 25 % of one core over ten minutes, the page still moving | `measure 600` with one page open (the costliest resting case), starting as soon as `show start` returns, so that the first recording falls inside the window; passes at an average of 25 % or less, and with `live.jpg` changing at least 20 times a second on average | The cgroup reading above gave 72 % on the present service; `measure`, run on the present code before the change, is recorded as the failing run |
| Nobody watching: no film recorded; starts within two seconds when a viewer arrives | With no page open for 60 s: `measure` shows no `dsda-doom` or `ffmpeg` process and no change of `live.jpg`. Then a small client opens `/picture` and notes the time until the second distinct frame arrives; passes at two seconds or less, over five tries | On the present code the game and grabber run with no page open; recorded before the change |
| Both measured on the server, in the run record, with the method | The build record holds both runs, before and after, with the commands and the window | the before-runs above |

Unit checks without the game, written before the code and seen to fail: the projector neither records nor replays
while `watched` is stale; it replays a complete film without starting a process; it deletes an unfinished one; the page
server touches `watched` while a stream is open and stops within the grace after it closes; `watched` holds no
address.

## Data this touches

- **Viewers.** The page server learns a viewer's address from the connection, as any server does. It does not keep,
  write, log or show it: `log_message` stays silent, `watched` holds one word, nothing about viewers goes into the
  story, and the measuring script counts connections, never prints them. A unit check reads `watched` after a request
  and fails on any digit or colon in it.
- **Written.** Frames under `results/films/`, which Git ignores (`services/runner/results*/`); the same pictures the
  page shows already. Bounded as above.
- **Shown.** Unchanged: the picture holds only frames that passed the window check of AP-18.
- **Sent elsewhere.** Nothing new; no model call is added.
- **Licences.** Unchanged: Freedoom frames, as today.

## Open points

- **Measuring on the server needs the show restarted from this branch.** The service runs from the other checkout; the
  build will ask the coordinator for a window to restart it with the new code (and back), or the after-measurement runs
  once the change is merged and deployed. Either way no game run is started by hand.
- **The page server's own picture loop** checks `live.jpg` every 20 ms per viewer; at 0.9 % it is outside this ticket.
  Sending pictures to many public viewers belongs to AP-4.
- **What the page says while resting** is AP-25; this ticket does not change the page's text.
- A viewer whose picture stream is refused (too many viewers) still counts through `/story`, so the film runs for them.
