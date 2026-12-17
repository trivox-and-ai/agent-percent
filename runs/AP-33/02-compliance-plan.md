---
ticket: AP-33
stage: compliance-plan
role: compliance
result: clear
commit: e101d9d5714313f35edaf452a840e39f6adbcf38
model: sonnet
tokens_out: total 36281
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The design keeps the CV in a folder outside the repository, named only by a server setting that has no default.
The email is drawn as a bare PNG, the phone has no place in the format, and every fault line names a place, never a
value. Four notes for the build, none a block.

## What was done

Read the ticket, `runs/AP-33/01-plan.md`, the three CV decisions of 2026-12-15 and the run-record template. Ran
`python3 tools/check_private.py commits base..HEAD`: nothing found (it warns that the private list does not exist yet,
so names and streets are not checked; that is the open item the ticket already names). The private folder, the
credentials and the settings file were not opened.

## Evidence

The four questions, for personal data and data from outside:

1. **What it touches.** The CV text (the maintainer's chosen facts), the email address, and the file contents of a
   private folder. No viewer data, no web content, no new credential. No new dependency: the PNG is written with
   `zlib` and `struct`.
2. **Where each ends up.**
   - CV text: read per request, sent as `/cv/text` on the public page. This is what the maintainer decided; the format
     refuses email forms, phone forms and 7 or more digits in any string.
   - Email: only in the PNG (chunks `IHDR`, `IDAT`, `IEND`, so no text chunk), with `no-store`, `nosniff` and
     `default-src 'self'`. Never in the markup, the data, the alt text or a log. Test row 6 scans every answer.
   - Folder path and values: not in the repository (no default path, the test row 2 greps for home-path calls), not in
     fault lines (row 9 captures stdout and stderr). Fault lines name the file and the field place only.
   - Nothing goes to another company: no external fetch, no cookie (rows 4a, 4b).
3. **Less.** There is no phone field, no pictures, no cache, no polling, no copy of the content and no `mailto:`. The
   allow-list refuses unknown keys, so a field nobody reviewed cannot be shown. Fine as designed.
4. **On failure.** Each bad shape of the setting, `cv.json` and `email.txt` gives the same neutral placeholder and
   `email: false`. Nothing raises out of the reader, and the FIFO case is bounded by `O_NONBLOCK`. Symlinks are refused.
   Crash or half state shows no content.

Licences and terms: no new dependency, no font, no outside asset, no money. The text-recognition limit is stated in
the plan and the page makes no claim of protection (row 11), as the decision requires.

## Decisions and open points

Notes, not blocks:

1. **Glyph table.** The 5x7 bitmap table must be written fresh or taken from a source whose licence allows it; do not
   copy a font file's table. The build record states which.
2. **Other personal facts in `cv.json`.** The form rules catch email and phone only. A home address or birth date typed
   into the file would be published on the page. The checker or the format note could warn about this. The decision
   covers the maintainer's own specification, so this is a hint to the maintainer, not a gate.
3. **Follow-up ticket.** The route that has a session convert the specification into `cv.json` must keep content out of
   the tree, the terminal and the run records (decision condition 2). The follow-up record gives counts only, as planned.
4. **Second look.** Check the fault lines in the real code for exception text that could carry a path (`OSError`
   strings), the made-up values joined at run time rather than written whole, the screenshots and `seen_to_fail.py`
   for contact values, and that `STATUS.md` still names the private list as open.

## Workflow observations

The plan is long but each row has a check and a broken version, which made this look quick.
