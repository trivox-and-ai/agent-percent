---
ticket: AP-24
stage: compliance
role: compliance
result: clear
commit: b7942b856aef031a1ca5295bc23f45cf8e015e08
model: claude-sonnet-5-5
tokens_out: total 31130
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. Third look, on the round 3 change (files of another shape are read as missing and set aside). It adds no new
place where data is written, sent or shown. The conditions of `06-compliance-plan.md` and my records 12 and 15 still hold.
No licence, platform-terms or money doubt (standard library only).

## What was done

Read the ticket, my records 12 and 15, and the diff `bdde87c..HEAD` (deploy, stand-in `updating.py`, tests, build record,
the AP-49 board addition). Ran `python3 tools/check_private.py commits base..HEAD`: exit 0, with a warning that the private
list is missing here, so names and streets were not checked by the tool. A grep of the added lines for home paths,
addresses, e-mail shapes and secret words found only the word "token" in record frontmatter.

- Every file the deploy reads or writes in its state, results and settings is opened without following links and without
  blocking; a folder, pipe, device or link in its place is moved to `<name>.damaged` (never written through), with the
  existing fixed-word alarm `state-damaged`, whose text now also covers this case. No file name or content is printed.
- The settings file is still written mode 600 with `O_NOFOLLOW`; a link in its place is set aside, not followed.
- The page stand-in reads the marker only if it is a regular file; otherwise it shows "being updated". Nothing new is sent.
- The AP-49 addition is a Definition-of-Done line and a note naming records; nothing private.

## Evidence

- `check_private.py commits base..HEAD`: exit 0 (list missing, warning above).
- `git diff bdde87c HEAD -- infra/prod-server/deploy services/ board/`: read in full.

## Decisions and open points

Notes, not blocks:
- The private list is missing in this clone; the CI `private` job should check names.
- `.damaged` files stay in the deploy's state folder until a person looks; they are not published, and the alarm says so.
- `/deploys` stays public with fixed fields only; a future field must keep that.

## Workflow observations

Three rounds each found one more shape of damaged input; the first look's limits table covered output, not input.
