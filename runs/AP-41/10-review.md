---
ticket: AP-41
stage: review
role: reviewer
result: merge
commit: 0f0a84bc2572235cbd098fd1ebfd989832fb4186
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 32873
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Merge. The round-1 bypass (port written as 08018 and similar) is closed in the guard and in serve.py; all three DoD items
are proven in the repository. The show was not started, no container or browser was used.

## Evidence

Definition of Done:

1. Three refusals (not on main, local changes, development checkout): `test_show.py` 69 OK, including the Guard tests.
   Seen-to-fail runs are the builder's (round 1 and 2 records); not repeated. From this unmarked clone the guard refuses
   `show start` with no variables.
2. One written step in `infra/`: `infra/prod-server/show-checkout` and its README section; `test_show_checkout.py` 10 OK.
3. The repository holds the cutover: `agent-percent-show.service` names `%h/show/agent-percent`; the README has a
   cutover section with commands, proofs and rollback. Present; running it is AP-42's.

Other runs: hook tests 8 OK; `board.py validate`: valid, 42 tickets.

Attacks tried (step 3):

- Port as `08018`, ` 8018`, `+8018`, `8_018`, empty, `0`, `65536`, `99999999999`, a full-width digit string, `8018` plus a
  newline, against the lab names `x`, `agent-percent-lab`, `agent-percent-lab-`, `agent-percent-lab--a`, `-A`,
  `/agent-percent-lab`: every combination refused, except `18018` with `agent-percent-lab-t`, a real test show.
- `guard lab` with port 8028 and a test name: exit 0 (may remove its own lab); with the public name from this clone:
  refused, exit 2.
- `serve.py` `page_port` reads the port as strictly as the guard (read; its test is in `test_show.py`).
- Hook `show_checkout.py` resolves `..` and links, and the default place or a marked clone. Shell writes, a hand-set mark
  and a moved origin/main are named limits in the guard and hook headers, with AP-23 as the wall.
- No private paths or personal data found in the new infra, guard or hook files (home shown as `~`/`%h`).

## Findings

Note 1: the branch still carries about 28 files that no AP-41 item needs, from the merged board-lab-screens work (board
tickets, `admin/requests/*`, `admin/sessions/2026-12-15-lab-screens.md`, `docs/decisions/2026-12-15-*`, `README.md`,
`CLAUDE.md`, `docs/workflow.md`, `.claude/rules/RULES.md`, `services/web/README.md`, epics). Docs and board only; the
RULES.md change adds a CV-contact exception that is backed by `docs/decisions/2026-12-15-cv-contact-details.md`.

Note 2: `serve.py` and AP-22 will conflict on the port line (named in the build record).

Note 3: the cutover itself is unproven until AP-42 runs it on the merged commit; the ticket was split for that reason by
the pm, and AP-42 carries the three items word for word.

Blocking findings: 0.
