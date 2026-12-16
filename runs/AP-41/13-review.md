---
ticket: AP-41
stage: review
role: reviewer
result: merge
commit: 990539c3a3d475fc33b35030e149607f13a4f3b5
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 48601
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Merge. The round-2 test failures (cutover step 3 leaving the old lab up, rollback through the old unit) are fixed: the cutover and rollback now run through the show's own checkout. The three Definition-of-Done items are proven in the repository. The show, a lab container and a browser were not started.

## What was done

Read the ticket, the diff against `base`, records 04 to 11, `services/runner/guard`, `show`, `serve.py`, the hook, `show-checkout`, the unit file and `infra/prod-server/README.md`.

## Evidence

Definition of Done:

1. Three refusals (not on main, local changes, development checkout), seen to fail: `python3 services/runner/test_show.py` 70 OK (Guard tests); the seen-to-fail runs are in `04-build.md`. From this unmarked clone `guard start` refuses in words with no settings.
2. Bringing the checkout to a newer main is one written step in `infra/`: `infra/prod-server/show-checkout`; `python3 infra/prod-server/test_show_checkout.py` 19 OK.
3. The repository holds the cutover: the unit names `%h/show/agent-percent/services/runner/show`; the README has the cutover commands in order (step 0 to 3), the proof of each AP-42 item, and the rollback through the show's own checkout. Running it is AP-42's. Not re-run by me: it needs the server.

Other runs: hook tests 10 OK; `board.py validate` valid (42 tickets); `check_private.py files` no refusal (its private list is absent on this clone, so names are not checked).

## Attacks tried

- Port against lab name in a grid (empty, 8018, 08018, 18018 with empty, public and test names): only `18018` with `agent-percent-lab-t` is allowed; everything else refused, from this development clone.
- Variables the guard trusts: the guard and `show-checkout` unset every `GIT_*` variable and read no global configuration. I did not try to set them in a command, because the repository's own hook denies commands that name them. The tester's round-2 note says they were bypassed then; this commit adds the unsetting.
- A hand-set mark in a development clone, shell writes into the show's clone and moving origin/main by hand are named in `guard` as not stopped; the real wall is AP-23. That is a note, not a finding.
- `serve.py` reads the port as strictly as the guard (read; test in `test_show.py`).

## Findings

- note: `.claude/rules/RULES.md` line 12 says the CV screen shows email, phone and LinkedIn, but `docs/decisions/2026-12-15-cv-no-phone-no-images.md` supersedes that in part (no phone). The text comes in with the merged branch `agent/board-lab-screens`, not with AP-41's own work; a later wording fix should drop "phone".
- note: about 50 files in the diff (board tickets, `admin/`, CV and alarm decisions, `board/epics/`, `STATUS.md` entries for other tickets) come from the merged board branch and are no Definition-of-Done item of AP-41. They are not blocking: all validate, and the maintainer's decisions back them.
- note: `show-checkout` first runs in parallel can both fail loudly (tester's round-2 note); nothing wrong is installed.

Blocking findings: none.
