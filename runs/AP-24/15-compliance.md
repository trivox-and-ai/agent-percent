---
ticket: AP-24
stage: compliance
role: compliance
result: clear
commit: bdde87c7a49e1adae5b9914195c3759afb6fd171
model: claude-sonnet-5-5
tokens_out: total 26762
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Clear. Second look at the change after the test failure of round 1 (non-UTF-8 bytes in a state list). The fix adds no new
place where data is written, sent or shown, except one fixed-word alarm. The three conditions of `06-compliance-plan.md`
still hold. No licence, platform-terms or money doubt (standard library only).

## What was done

Read the ticket, `06-compliance-plan.md`, my first record `12-compliance.md` (on f811f37) and the diff `f811f37..HEAD`
(deploy, stand-in, tests, build record), on top of the earlier full read. Ran `python3 tools/check_private.py commits
base..HEAD`: exit 0 with a warning that the private list is missing here, so names and streets were not checked by the tool.
A grep of the added lines for home paths, addresses, e-mail shapes and token words found only test values and the words
"token" in record frontmatter.

- State lists and JSON files are now read as bytes and decoded with replacement; anything that is not a 40-hex commit is
  dropped and the list is rewritten clean. The damaged content is never printed or logged.
- New alarm `state-damaged`: fixed words only, no file name, no content. It is kept past a passing deploy (at most one).
- `agent_alive`, `read_marker`, `retire_old_page`, `install` and the stand-in's marker read use bytes and catch
  `ValueError`/`RecursionError`; failure paths still produce only fixed words. The settings file keeps mode 600 and
  `fchmod` before writing (condition 2); the comparison now reads bytes and prints nothing.
- Stand-in: the head cap now also holds in the last piece read; a refusal sends nothing new.

Conditions of the first look: 1 (snapshot in a mode 700 folder, removed on every exit) unchanged and met; 2 met; 3 met (no
host, URL or body in the probe log or stand-in).

## Evidence

- `check_private.py commits base..HEAD`: exit 0 (list missing, warning above).
- `git diff f811f37 HEAD -- infra/prod-server/deploy services/`: read in full.

## Decisions and open points

Notes, not blocks:
- The private list is missing in this clone; the CI `private` job should check names.
- `/deploys` stays public with fixed fields only; a future field must keep that.
- Disk hold may delay the first live deploy (known, AP-46).

## Workflow observations

A damaged-file case was found by the test stage, not planned; the limits table (L6) covered output but not input bytes.
