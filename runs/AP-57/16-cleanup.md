---
ticket: AP-57
stage: build
role: coordinator
result: done
commit: 209ac0e60c141122641a26bfc57ec74a58323ffd
model: opus
tokens_in:
tokens_out:
started: 2026-12-21
ended: 2026-12-21
---

## Summary

The maintainer approved two deletions on 2026-12-21, and both were done: the project's unused build cache and two old
versions of the agent's command-line tool. Free space went from 3792 MB to **5805 MB**: 1240 MB above what a lab build
needs, 240 MB above need plus margin. `monitor.py room` says "enough room". The live show and the page stayed up.

## Two corrections

1. **The build cache can be told apart.** `04-build.md` and request R2 say it cannot be told apart from the other
   project's. The container daemon runs rootless as this project's own user, with its data in that user's home. Its
   33 cache entries matched this project's own builds (the lab's packages and scripts, and small test builds).
2. **Part of the daily loss is this project's.** `15-measurement-2.md` says its folders do not explain the 182 MB lost
   in a day. It left out the command-line tool's versions: each update leaves a copy of about 320 MB, and updates
   arrived on 2026-12-18 and 2026-12-21. The loss comes in steps, so that record's 5.8 days to the critical level does
   not hold as a forecast.

## What was done, 2026-12-21

| Step | Before | After |
|---|---|---|
| Unused build cache | 33 entries, 1.629 GB | 0 |
| Tool versions kept | 4 | 2 (both in use by running sessions) |
| Free space | 3792 MB | 5805 MB |

The next lab build is a full one, and puts part of the cache back.

## What is left for this ticket

- The approval was for these deletions, once. Whether the monitor may prune the build cache and old tool versions by
  itself is a separate question for the maintainer.
- The margin is thin (240 MB): one more tool update takes it.

## Addendum, 2026-12-21T15:10Z: what the clean-up cost

- **The page was down for 180 seconds.** `show start` runs a build of the lab image each time; with the cache it ends at
  once. The clean-up had removed the whole cache, also the part the current image was made from. So the next restart of
  the show (the deploy of AP-61, 15:00Z) built the image in full while the page answered 503 (`deploys.jsonl`:
  `downtime_seconds` 180). The coordinating session had told the maintainer only that a lab build would be slower.
- **Part of the room is gone again.** That build put 825 MB back into the cache. Free space is 597 MB above what a lab
  build needs and 403 MB below need plus margin, so the margin item of this ticket is not met.
- **What follows for a clean-up without a hand step:** keep the cache of the current image and remove only older entries,
  and build the image before the page is stopped.
