---
ticket: AP-22
stage: plan-decision
role: decider
result: approved-with-conditions
model: claude-opus-5-5
tokens_in:
tokens_out: total 57946
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Approved with four conditions. The plan removes both kinds of waste the ticket describes: work done for nobody, and
the same work redone for every replay. Each Definition-of-Done item has a measurement with a recorded failing run on
the present code. The conditions close gaps in how two of the measurements are taken, so that a pass cannot come
from the easy case alone.

## Proposal

`runs/AP-22/01-plan.md` (developer, commit 18f4180):

1. Film each attempt once: frames that passed the window check are stored under `results/films/<n>/` with their times;
   a replay copies them to `live.jpg` at those times, with no game, no grabber and no window listing. Unfinished
   recordings are deleted. At most two films are kept (about 200 MB).
2. Film or replay only while someone watches: the page server touches `results/watched` every half second while a
   picture stream is open or `/story` was asked for in the last three seconds; the projector pauses and stops its
   processes when the file is more than five seconds old, and resumes at once when it is fresh.
3. Cheaper window listing while recording, only if the after-measurement needs it.
4. A read-only `services/runner/measure` script reading the lab container's cgroup counter, process counts and how
   often `live.jpg` changes.

## What I checked in the code

- `film.Projector.run` loops over the present film with no pause and `play` starts `dsda-doom`, `ffmpeg` (x11grab,
  24 frames a second, JPEG) and an `xwininfo` call per published frame: the cause the plan names is the one in the code.
- The lab container runs with `--network none` and shares only the results folder with the host, where the page
  server runs (`services/runner/show`). A file in the results folder is the only channel available between them
  without widening the container, so the `watched` file is the right shape, not a shortcut.
- The page asks for `/story` every 400 ms (`services/web/live/index.html`), well inside the plan's three-second window,
  and a background tab keeps its `/picture` stream open, so a viewer is not lost to timer throttling.
- `log_message` in `serve.py` is already silent; the plan keeps it so.

## Options considered

| Option | Meets the DoD? | Fixes the kind of fault? | Cost |
|---|---|---|---|
| A. Cap the container at a quarter of a core (`LAB_CPUS=0.25`) | Number only: the game and grabber would be starved, the picture would stutter or stall, and work for nobody still runs | No: hides the cost, does not remove it | One line |
| B. Lower frame rate or smaller picture | No: the game still runs and the encoder still encodes; the plan's own estimate stays above 25 % | No | Small; worse picture |
| C. Pause only when nobody watches, still re-render every replay | Fails DoD 1: with one page open it stays at about 72 % | Half: removes waste for nobody, keeps the redone work | Small |
| D. Record once as a video file, decode it for each replay | Probably meets 25 %, but a decoder runs all the time someone watches | Mostly | A new format and a decoder in the loop |
| E. The page server streams the stored frames itself, the lab only records | Meets it; the lab idles completely | Yes | Moves showing logic out of the lab into the web service, which AP-4 will rework for public viewers; two places then own "what is on the picture" |
| F. The plan: record once as frames, replay by copying, and only while watched | Meets both items with margin: replay is file copies; recording is about 50 s of the ten-minute window | Yes: no work for nobody, no work twice | Moderate: about 200 MB of disk, one shared file, one measuring script |

## Choice and reason

Option F. It is the only one that removes both wastes while keeping one owner of the picture (the projector) and the
window rule of AP-18 untouched: only frames that already passed the check are stored and replayed. Options A and B
make the number smaller without making the system do less. C fails the first item. D keeps a decoder running for every
replay to save disk that is not scarce. E is attractive for many viewers, but that is AP-4's question, and deciding it
here would pre-empt that ticket. The disk cost is bounded and stays in a Git-ignored folder; the privacy surface is a
file holding one word, with a check that fails on any address in it.

## Conditions

1. **The cold start counts.** The "within two seconds when a viewer arrives" measurement must include at least one
   try where no complete film is stored (right after `show start` with nobody watching, and after a stored film was
   discarded), not only replays. If the cold case cannot meet two seconds, the build record says so with its figure
   and the build does not claim the item; it goes back to the plan stage instead of being reinterpreted.
2. **"Still shows a moving picture" is counted where the viewer sees it.** Count distinct frames received through
   `/picture` over the window (or count every rename of `live.jpg` exactly, not by sampling once a second). The
   threshold of 20 changes a second stands, and the same count is taken in the before-run.
3. **The ten-minute run includes the viewer coming and going.** Within or next to the 600-second run, close the page for
   longer than the grace and reopen it, and record that the game and grabber stopped (process count zero) and that the
   unfinished recording was deleted, so that the pause path is exercised on the server, not only in unit checks.
4. **Item 3 of the plan stays out unless measured.** If the after-measurement passes without it, it is not built. If
   it is built, the window check must still run before any frame is first stored, and the reviewer checks that no
   frame reaches `films/` or `live.jpg` without passing it.

## What would make me revisit this

- The after-measurement at rest is above 25 %, or the replay is choppy at 24 frames a second from disk: then option E
  or a lower replay rate is reconsidered.
- AP-4 decides that public viewers are served by a separate front (a relay or a cache); then the `watched` signal and
  who replays the frames should be decided again there.
- Disk on the server falls below about 1 GB free, or films grow past the 48-second bound.
- Anything writes an address, a count per address or a time per viewer to disk or to the story.
- Crawlers or monitors polling `/story` keep the lab recording most of the day; then the presence signal should count
  only open picture streams.
