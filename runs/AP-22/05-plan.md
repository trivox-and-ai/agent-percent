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

Second plan, after the first build met the load target (83 % to 5.1 % of one core) but not the moving picture (3.7
distinct frames a second at the viewer, against 20) or the cold start (2.39 to 3.80 s, against 2 s); decider's
condition 1 sends it back here. The plan: **the engine renders each film off-line from the attempt's demo**, with
`-viddump` and no screen, so every frame of the attempt is in the film whatever the load; **a film is rendered once,
when an attempt becomes the best, and kept across restarts**, so a viewer who arrives finds a film ready and the picture
moves within the warm time (1.1 to 1.6 s in the first build); replay from the stored frames, only while someone
watches, stays as built. The window check goes, because there is no screen; it is replaced by a **guard on what the
engine is given** (below). The threshold of 20 frames a second stays. **DoD item 2 needs new wording**, because a
render of a new best happens whether anyone watches or not; that is the pm's change, then a new look at this plan.

## Facts checked for this plan (2026-12-15, 14:52 to 14:58 UTC)

All runs in the lab image `agent-percent-lab` (dsda-doom 0.29.0), in a throwaway container with `--network none`,
`--cap-drop ALL`, one core and 512 MiB, nothing left running afterwards. The server's load average was 12 to 14 on two
cores, mostly from work outside this project. The probe script and config are in the session's scratch folder, not in
the repository; the build turns them into code and tests.

| Question | Method | Result |
|---|---|---|
| Can the engine write a film without a screen? | `dsda-doom -help`; the program's built-in strings | Yes: `-viddump <file>`. The engine pipes raw RGB frames to a shell command taken from its config, `cap_videocommand`; the default is `ffmpeg ... -c:v libx264`, at `cap_fps` 60. Sound and the final mux are two more commands, `cap_soundcommand` and `cap_muxcommand`. |
| The default, as shipped | 10 s demo, `SDL_VIDEODRIVER=dummy`, no X server | libx264 at 60 frames a second ran at **2.1 frames a second** (0.03x real time); stopped after 2 minutes. Unusable here. |
| Our own command: JPEG at 24 a second | config: `cap_videocommand` = `ffmpeg -f rawvideo -pix_fmt rgb24 -r %r -s %wx%h -i - -c:v mjpeg -q:v 5 -f mjpeg film.mjpeg`, `cap_fps 24`, sound to `cat > /dev/null`, mux `true` | 10 s demo: **239 frames, 239 distinct**, about 96 KB each; 9.3 and 10.3 s of wall time; **5.7 s of processor time** for engine and encoder together. A frame looked at by eye shows the game and its status bar only. |
| Time to the first frame | the same, polling the output for a whole JPEG | **2.11 and 3.62 s** after the engine was started; a 1 s demo takes 2.6 s in all. Starting the engine is the cost, not drawing. |
| Starting later in the attempt | `-skiptic 175` on the 10 s demo | 118 frames: the skipped part is not filmed, as the projector needs. |
| What the engine loaded | ` adding ...` lines in the engine's log, with `-noautoload` | Exactly `freedoom1.wad` and the engine's own `dsda-doom.wad`; with `-file freedoom2.wad` added, a third line names it. The log tells what went into the picture. |
| Can the page carry 24 a second from stored frames? | the page server of this branch on the loopback address, 240 distinct pictures of 96 KB renamed into `live.jpg` at 24 a second, one client on `/picture` counting distinct pictures | **22.0 and 22.7** distinct a second received. Outside the lab's container, so the build measures it again on the server. |

## The options

### 1. The moving picture

| Option | Facts | Verdict |
|---|---|---|
| **A. Off-line rendering by the engine** (`-viddump`, JPEG at 24 a second, no screen) | 24 distinct frames a second of film by construction (239 of 240); 0.57 s of processor time per second of film; a 48 s film is about 27 s of one core, about 110 MB | **Chosen.** The film is complete whatever else the server does, because the engine advances by its own 35 steps a second and writes each 24th of a second, not by the wall clock. |
| B. Keep grabbing the screen and tune it (faster listing, lower resolution, nice levels) | The first build measured the game drawing about 8 distinct pictures a second on the shared core; tuning the grabber does not give the game more processor | Rejected: it fights the load instead of leaving it. |
| C. Lower the threshold | See below | Not needed once A holds. |

**What is "a moving picture" to a viewer, honestly.** Cinema is 24 frames a second and television 25 to 30. Drawn
animation is often 12 ("on twos") and still reads as smooth motion. Below about 10 it reads as a row of stills, and at
4 (the first build's 3.7) it is a slide show; a speedrun, where the point is speed, loses most of its effect. The
present show gave 11.7, which is "moving, but choppy". A threshold of 12 would be the honest lowest bar for this
project; 20 is what makes a fast run look fast. With option A the frames cost nothing extra to show (a replay copies
files), so lowering the bar saves nothing, and the plan keeps **20**. The one risk is the page server's own loop:
22.0 to 22.7 received a second on the loopback, a thin margin. If the server measurement falls below 20, the first knob
is the page server's 20 ms look at `live.jpg` (10 ms, measured), not the threshold.

### 2. The cold start

The first build's cold start was the game starting, its window, the check and the grabber, all as processes on a
loaded server: 2.39 to 3.80 s. Off-line rendering does not remove the engine's start (2.11 to 3.62 s to the first
frame, above), so A alone does not meet two seconds. The question is what the viewer sees while no film is ready.

| Option | Facts | Verdict |
|---|---|---|
| **D. Warm films: render each new best at once, keep it across restarts** | Replay of a stored film reached the viewer in 1.07 to 1.64 s (first build, warm case). A render costs about 27 s of one core per new best. While the agent rests there is no new best, so no render. | **Chosen**, with the bounds below. |
| E. A still picture and "loading" for the first seconds | `live.jpg` already keeps the latest picture, so a page shows a still at once; the film then starts after 2.1 to 3.6 s of engine start, and more on a busier server | Kept as the fallback for the one case D cannot cover (no film has ever been made for this results folder), not as the answer: the viewer would wait past two seconds for motion on every arrival. What the page *says* while it waits is AP-25. |
| F. Lower the cold-start threshold (to 5 s, say) | Would pass on today's numbers | Rejected: the decider's condition 1 forbids reading the item down after the fact, and a stranger who sees a still page for four seconds leaves. |
| G. Keep the game warm while a page is open | Needs a screen and a running game; the screen goes with option A | Rejected. |

**Does an off-line render while nobody watches count as "recording"?** The ticket's problem is load: a picture
rendered again and again for nobody, at 72 to 84 % of a core. Its DoD says "no film is recorded at all" while nobody
watches; when it was written, recording meant the game running in real time with the grabber, for as long as the
show ran. A render under D happens once per new best, takes about half a minute of one core, and is never repeated for
the same attempt; nothing runs for nobody after it. That meets the intent of the ticket. It does not meet the letter of
DoD item 2, so the plan does not reinterpret it: it proposes new wording to the pm (below) and waits for it.

The bounds that keep D cheap, each a constant in `film.py` with a unit check:

- **One render at a time, the newest best wins.** A new best during a render stops it; the cut output is deleted.
- **At most one render start per five minutes.** Until the newest best is rendered, a viewer sees the film of the
  previous best, which is complete and was the best a moment ago. Worst case while the search finds bests without
  pause: 27 s of a core per 300 s, about 9 % of one core.
- **Kept across restarts, by content.** A film's folder is named by a hash of what makes the picture: the attempt's
  steps and level, the skip, the engine version, the config's hash. `show start` reuses a stored film with the same
  name and renders nothing. `show stop` no longer deletes `films/`; it deletes only unfinished folders. At most two
  folders are kept (the film shown and the one being rendered): about 230 MB, against 6.2 GB free.
- **Behind the search.** The render runs with `nice 10`, so the lab's own search keeps the core first.

## The guard that replaces the window check

**What the window check stopped.** AP-18 put the game on a virtual screen and grabbed the whole screen. Anything else
drawn on that screen (a dialog, a terminal, another program's window) would have been in the picture, so every frame
was held back until a listing of the windows found only the game's.

**Why it goes.** Under option A there is no screen: the engine runs with SDL's `dummy` video driver, and the frames are
the engine's own drawing buffer, written into the encoder's pipe. No other program can draw into that buffer. Xvfb,
`xwininfo` and the grabber are removed from the lab, and so is the `Gate`. The way a stranger's picture could reach
the film moves from "another window on the screen" to "something other than the game given to the engine". The new
guard checks exactly that, and refuses to render, store or replay otherwise.

**The new form: the engine gets only what we pin, and the picture says it got only that.**

1. **Before the render.** The projector builds the engine's command line in code from a fixed list: the Freedoom IWAD
   by path, `-noautoload`, `-nosound`, the project's capture config, the demo it wrote, `-skiptic`, `-viddump`. There
   is no `-file`, `-deh`, `-merge` or other loading option, and the check fails if one appears. The SHA-256 of
   `freedoom1.wad`, of the engine's `dsda-doom.wad` and of the capture config must equal values pinned in `film.py`.
   No `DISPLAY` is set and no X server runs in the container; if either is found, nothing is rendered. The capture
   config is the project's own file in the image, copied read-only into the render's folder, because its commands
   are run by a shell: it is code, and it is pinned like code.
2. **After the render, before anything is stored or shown.** The engine's log must list exactly the two pinned files
   (` adding ...` lines), the exit code must be 0, and the output must hold the expected number of frames (the
   attempt's steps after the skip, times 24/35, plus the three seconds after the end; within one frame), each a JPEG
   of 960x720. Only then is the film split into `films/<name>/`, marked `complete` last, and allowed to replay. Any
   failure deletes the output and writes a `stopped` event with the reason, as the window check did.

**What it stops.** A WAD, patch or dehacked file other than Freedoom's reaching the engine, by a command-line option,
by an autoload folder, by a demo footer naming files, or by a changed file in the image; a changed capture config,
which could run another command or draw something else; a screen appearing in the lab again (a display variable or an
X server); a film cut short or padded (wrong number of frames or size); a crash of the engine or the encoder
mid-film.

**What it does not stop.** What the engine itself draws from the pinned files: the level, the status bar, its pick-up
messages ("HEALTH BOOSTED!"), and any message or menu that dsda-doom draws on its own. Those are the game, published
under the licence of ADR-003, and the pinned config keeps the engine's extra displays (frame counter, analysis
overlays) at their defaults. It does not look at the pictures' content, so a bug inside the engine that drew something
foreign would pass; that risk is the engine's, as it was under the window check. It also does not cover a changed
engine binary; the binary comes from Debian's package at the version pinned in the Dockerfile, as before.

**Is this a loosening?** It is meant as a replacement that covers the channel that remains, not a loosening: the old
check guarded a screen that no longer exists, and the new one guards the engine's inputs, which the old one did not
check at all (a foreign WAD loaded by the game would have passed the window check). Rule 4 sends any loosening of a
guard to a human. The plan asks compliance and the decider to judge this point explicitly; if either reads it as a
loosening, the build waits for an admin request and does not start.

**How it is seen to fail**, before it is trusted:

- Unit checks without the engine, written first and run on the present code (where the functions do not exist, so
  they error): a command line with `-file` is refused; a wrong hash of any of the three files is refused; `DISPLAY`
  set is refused; a log with a third ` adding` line is refused; output one frame short, or a frame of another size, is
  refused; in every refused case no folder is left under `films/` and `live.jpg` is untouched.
- Once on the server, in the lab image, with the real engine: a render with `freedoom2.wad` added to the command line
  through the check's own test hook must end in a `stopped` event, no film and no change of `live.jpg`. The same
  render without the extra file must produce a complete film. Both outcomes go in the build record.

## What will be built

1. `services/runner/lab/capture.cfg` (new, in the image): the capture commands of the table above, `cap_fps 24`,
   nothing else.
2. `services/runner/lab/film.py`: `render(film)` runs the engine off-line as above, behind the guard, and splits the
   output into `films/<name>/<ms>.jpg` (the time of frame *n* is *n*/24 s); `Projector` asks for a render when the
   best attempt changes (bounds above) and replays the newest complete film while `watched` is fresh, as built.
   Removed: `start_screen`, `windows`, `foreign`, `Gate`, `list_windows`, the grabber and the real-time `play`.
3. `services/runner/lab/lab.py`: no virtual screen at start.
4. `services/runner/lab/Dockerfile`: `capture.cfg` copied in; `xvfb` and `x11-utils` removed (ffmpeg stays, the engine
   pipes into it).
5. `services/runner/show`: `stop` keeps complete films; `measure` gains the count of renders in a window.
6. `services/runner/test_show.py`: the checks above replace the `Gate` checks; the presence and replay checks stay.
7. `services/runner/README.md`: the two lines on filming.

## How each Definition-of-Done item is measured

The before-runs of the first build stand as the failing runs (83.0 %, 11.7 frames a second; game and grabber running
with no page open). The decider's conditions 2 and 3 are kept as they were met in the first build.

| DoD item | Measurement after the change |
|---|---|
| 1. At rest at most 25 % of one core over ten minutes, the page moving | `measure load 600 --watch`, started as soon as `show start` returns, with the stored films removed first so that one render falls inside the window; passes at 25 % or less and at least 20 distinct frames a second received through `/picture` |
| 2. (as reworded by the pm) | With no page open for 60 s and no new best: no engine process, no change of `live.jpg`. A new best with nobody watching: exactly one render, then nothing. `measure arrive --tries 5`, of which at least one right after `show start` and one right after a new best (while its render runs, the previous film plays); passes at 2 s or less to the first new frame each time. The first-ever case (empty `films/`, no previous film) is measured and reported separately, with its time to motion |
| 3. Measured on the server, in the record, with the method | as in the first build, plus the guard's server check above |

## Definition of Done: what changes

DoD item 1 and item 3 stay as written. **DoD item 2 changes**, and this plan does not change it; the pm decides the
wording, then the plan gets a new look by compliance and the decider. The developer's proposal:

> While nobody has the page open, nothing is replayed and no picture is written; a new best attempt is rendered once,
> off-line, at most once in five minutes, and nothing else runs. When a viewer arrives, the picture moves within two
> seconds whenever a film of the present or an earlier best attempt is stored; when none has ever been made, the page
> shows the latest picture until the first one is ready, and that time is measured and reported.

The threshold of 20 frames a second in DoD item 1 came from the first plan, not from the ticket, and stays.

## Data this touches

- **Viewers.** Unchanged from the first build: `watched` holds one word, the page server prints no address, `measure`
  prints counts only.
- **Written.** Films under `results/films/` (Git-ignored), now kept across restarts; bounded at two folders, about
  230 MB. The engine's log stays in the render's temporary folder and is deleted with it, after the guard has read it.
- **Shown.** Frames that the engine drew from the pinned Freedoom files, as before; no screen any more.
- **Sent elsewhere.** Nothing; no model call; the container stays without network.
- **Licences.** Unchanged (ADR-003): Freedoom and the engine from Debian. No sound is rendered: the sound command
  discards its input.

## Open points

- **Rule 4 judgement on the guard**, above: compliance and the decider say whether replacing the window check is a
  loosening.
- **The pm's wording of DoD item 2**, before the build.
- The page server's margin at 24 a second (22.0 to 22.7 on the loopback); the build measures it on the server and
  moves the page server's 20 ms look only if needed.
- The rebase onto the reviewed AP-18 branch is done (this record's parent commit); merging still follows AP-18.
- A future studio (AP-5 and the videos of record runs) can use the same off-line render at a higher frame rate; not
  in this ticket.
