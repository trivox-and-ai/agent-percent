---
ticket: AP-57
stage: build
role: coordinator
result: done
commit: bfa048ed8885172b2039644f2a46c7afb2358a0f
model: opus
tokens_out:
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Measurement 2 (plan §6, condition 11), 24 hours and 1 minute after measurement 1. Read only, as the project's user,
with the same commands as `04-build.md`. No lab build ran between the two: the lab image was built on 2026-12-16 at
08:50 UTC and is unchanged (912279084 bytes), and the deploy's journal holds no build since measurement 1.

The disk lost **182 MB in a day** with no build. Free space is **320 MB below the need** for a lab build (4565 MB) and
1320 MB below the need plus the margin. At this rate the free space reaches the critical level (3197 MB) in about
**6 days**, around 2026-12-24, with no build at all.

## Measurement 2, 2026-12-18T14:19Z

| What | Measurement 1 (2026-12-17T14:18Z) | Measurement 2 (2026-12-18T14:19Z) |
|---|---|---|
| Free space (`os.statvfs`, decimal MB) | 4427 MB of 39956 MB | 4245 MB of 39957 MB |
| Critical level (`monitor.py room`) | 3196 MB | 3197 MB |
| Need for a lab build (`monitor.py room`, `deploy room`) | 4565 MB: 138 MB short | 4565 MB: **320 MB short** |
| Need plus margin | 5565 MB: 1138 MB short | 5565 MB: **1320 MB short** |
| `deploy room` | held | held: "the disk has too little room for a build of the lab beside the image it has" |
| Images (`docker system df`) | 2, 1.984 MB reclaimable | 2, 914.3 MB, 1.984 MB reclaimable |
| Build cache | 37 entries, 1629 MB, 1599 MB reclaimable | 33 entries, 1.629 GB, 1.599 GB reclaimable |
| Dangling images with the project's label | 0 | 0 |

## Growth and how long the margin lasts

- Use per day = (4427 - 4245) / 1.0007 days = **181.9 MB a day**, with no lab build in the day.
- Days the margin lasts: none. Free space is already below the need, so no lab build fits now.
- Days until the critical level: (4245 - 3197) / 181.9 = **5.8 days**.
- This project's own folders on the server are small: the show's checkout about 130 MB, its state folders about 2 MB,
  the work checkouts about 132 MB and the session scratch about 332 MB. They do not explain 182 MB a day. Where the rest
  goes is outside this project's files, and this project looks only at its own,
  so it is a question for the maintainer.

## What follows

- This record answers DoD measurement 2 and condition 11 of `03-plan-decision.md`. AP-57 still waits for the
  maintainer's answer to R2 (`admin/requests/2026-12-17-disk-room-for-lab-builds.md`).
- The 6-day figure is added to R2, because it makes the question more urgent: without an answer, the monitor's
  critical alarm is due in about a week even with no build.
