---
ticket: AP-21
stage: review
role: reviewer
result: merge
commit: b0636939d6fead4481c2a1809afcac6bdc1c889b
model: sonnet
tokens_out: total 28037
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The change rewrites the ticket AP-21 with the maintainer's notes, records the admin session, files a request to let
read-only checks through the usage guard during a pause, and fixes one stale line. All items proven; no blocking finding.

## What was done

Reviewed `git diff base...HEAD` (STATUS.md, board/backlog/003-AP-21.md, admin/requests x2, admin/sessions x1, runs/AP-21/01-pm.md).

## Definition of Done (for this change)

- AP-21 has a checkable Definition of Done: yes, six items, each with a measurable condition (widths 1440 and 390, screenshots, stranger test, no phone). Proof: read the ticket; `python3 tools/board.py validate` prints "board is valid: 49 tickets".
- The problem statement matches the code: `services/web/live/index.html` lines 50-69 show `nav` as a flex row of small outlined links in the header and the one-line text "An AI agent invents a speedrun ...". True.
- The maintainer's notes are quoted in the ticket, the pm record and the session record (typos kept; verbatim).
- Request for the guard: a loosening is filed as a request, not applied; `usage_guard.py` was not touched. Its docstring confirms that over the limit every tool call is denied, as the request says. The STATUS.md open item links it.
- STATUS.md edits are consistent with the ticket; `last_updated` is 2026-12-16 (already current).
- Stale text: the answered heavy-build request no longer says "starts no third build"; consistent with the decision file.
- Nothing private: `check_private.py commits base..HEAD` clean (the private list is empty, so names are not checked; known open item in STATUS.md). No phone, no email.

## Evidence

- board validate: valid.
- No code changed, so no tests apply; no run needed.
- Tried: grep of the changed text for emails, phone numbers, local paths: none. Checked that ticket frontmatter is unchanged and valid.

## Findings

None blocking.
- Note: ticket DoD wording "the repository's personal-data scan passes" is satisfiable only partly while the private list is empty; the plan should say so.
- Note: `runs/AP-21/01-pm.md` is the only stage record; the ticket stays in backlog, as the pm decided.

## Decisions and open points

The request on the read-only checks waits for the maintainer.

## Workflow observations

None.
