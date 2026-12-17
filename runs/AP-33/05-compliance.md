---
ticket: AP-33
stage: compliance
role: compliance
result: clear
commit: 676e4701f416086db3220f626566f066179413ff
model: sonnet
tokens_out: total 32823
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The built change matches the plan: the CV folder is named only by a setting with no default, the email is a bare
PNG, there is no phone field, and fault lines carry places, never values. The four notes of the first look were checked.

## What was done

Read the ticket, `02-compliance-plan.md` and `git diff base...HEAD` (code, tests, README lines, build record,
`seen_to_fail.py`). Ran `python3 tools/check_private.py commits base..HEAD`: nothing found, with the known warning that
the private list is missing, so names and streets are not checked. The private folder, credentials and settings file
were not opened.

## Evidence

- `cv.py`: reads `cv.json` and `email.txt` from the folder in `AGENT_PERCENT_CV` only (absolute, no default, no home-path
  call; the test bans such calls). Links refused, pipes non-blocking, size capped. Every fault is a fixed phrase plus a
  place; no exception text or path is printed. The check command prints counts and kinds only.
- Allow-list of keys, every string refused on email form, phone form, control or invisible characters; no phone field.
- Email: PNG with IHDR, IDAT and IEND only; the address is not in the markup, data, alt text or logs. Served with
  `no-store`, `nosniff` and a `default-src 'self'` policy. The page sets all text with `textContent`, no markup.
- No new dependency, font, outside fetch, cookie or cost. Glyph table written fresh (build record says so).
- Made-up contact values in tests and `seen_to_fail.py` are joined at run time and use a reserved-looking `.zz` domain.
  No images in the diff. The two public links already on the page are unchanged.
- `STATUS.md` still names the empty private list as open (line 46).
- The first look's note 4 (exception text, joined values, screenshots, STATUS) is done.

## Decisions and open points

Notes, not blocks:
1. The private list is still missing, so the scan cannot find the maintainer's real name or address. Already open in
   `admin/requests/2026-12-14-private-list.md`.
2. Other personal facts in `cv.json` (home address, birth date) are not caught by the form rules; a hint for the maintainer
   when the file is written.
3. The follow-up that converts the specification into `cv.json` must keep content out of the tree, terminal and records.

## Workflow observations

None.
