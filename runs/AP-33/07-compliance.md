---
ticket: AP-33
stage: compliance
role: compliance
result: clear
commit: 05302c7e7bce66dc7f775913fe539719b5498143
model: sonnet
tokens_out: total 31069
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. Round 1's cause (a record quoting a made-up contact value) is fixed: the test that reads every file of
runs/AP-33/ passes. The code still reads the CV from a folder named only by a setting, draws the email as a bare PNG,
has no phone field, and prints places, never values.

## What was done

Read the ticket, `02-compliance-plan.md`, `05-compliance.md`, `git diff base...HEAD` (cv.py, serve.py, index.html,
check.py, READMEs, records). Ran `python3 tools/check_private.py commits base..HEAD`: nothing found, with the known
warning that the private list is missing. Ran the runner's test module: 199 tests, all ok. The private folder,
credentials and settings file were not opened.

## Evidence

- Grepped runs/AP-33/ for address forms and long digit runs: none in the records. `seen_to_fail.py` holds only
  phone-shaped test strings of the format kind (reserved or fictional shapes, no real contact value); not repeated here.
- `cv.py`: no default folder, absolute path required, links refused, non-blocking read, size cap, fixed-phrase faults
  with a place only; the `check` command prints counts and kinds.
- `serve.py`: `/cv/text` and `/cv/email.png` only; answers carry `no-store`, `nosniff`, `default-src 'self'`.
- `index.html`: the new lines add no `innerHTML`, no outside fetch (only `/cv/text`), no `mailto:`; the image alt text
  does not hold the address. The two public profile links were already there.
- Infra README adds the setting by name only, no value. No new dependency, font, cost or account.

## Decisions and open points

Notes, not blocks:
1. The private list is still missing, so real names and streets are not scanned (open request
   `admin/requests/2026-12-14-private-list.md`).
2. A home address or birth date typed into `cv.json` is not caught by the form rules; a hint for the maintainer.
3. The follow-up that turns the specification into `cv.json` must keep content out of the tree, terminal and records.

## Workflow observations

None.
