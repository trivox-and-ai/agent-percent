---
ticket: AP-60
stage: compliance
role: compliance
result: clear
commit: de20963a33c34705730b319e9e665fb995eff42f
model: sonnet
tokens_out: total 28415
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The change redraws public board data as a table and reads AP-25's published state. No new place where data is
written, sent or shown; no licence, terms or cost. The three notes of the first look were followed.

## What was done

Read the ticket, the first look (`05-compliance-plan.md`), the diff `base...HEAD` (page, tests, browser script, records,
pictures) and the three screenshots. Nothing was run beyond the privacy check and reading.

## Evidence

- CI on the commit: success.
- `python3 tools/check_private.py commits base..HEAD`: no finding, but it warned that the maintainer's private list is
  missing or empty, so names and streets were not checked by pattern. I checked by reading instead.
- `lab-1280.png` and `lab-390.png`: page only, invented example tickets (AP-900 range), no desktop, no state file.
- `lab-1280-board.png`: the real board, titles and keys that are already public in `board/`; no person's name, no path.
- Records and scripts: no absolute path, token, address or secret found by search. The two "@" hits are CSS media queries.
- Page code: no new fetch, storage, log or beacon in the diff; strings are set as text (`textContent`); attributes
  set are only `aria-*`, `colspan` and ids built from a checked key pattern. No font, icon set or library added.
- First look's notes: role-shape caveat is in the plan and tests (H(6)); screenshots used fixture data; fixture board
  has only invented text.
- Files touched outside board, runs, services, infra: `STATUS.md` only.

## Decisions and open points

Notes, not blocks:
- Privacy scan cannot check names until the maintainer fills the private list; this was true before and is not made worse.
- `lab-1280-board.png` shows the live board at one moment; harmless as it mirrors the public board.

## Workflow observations

The privacy scan once refused a screenshot by chance (compressed pixels), solved and recorded in the build record.
