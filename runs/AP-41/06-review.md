---
ticket: AP-41
stage: review
role: reviewer
result: change
commit: 0941e623fc5c6996fba344e90ba624e03ea5db9d
model: claude-sonnet-5-5
tokens_out: total 37619
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Change. The guard can be walked around from a development checkout by writing the port as `08018`; DoD items 1, 3 and 5
rest on a cutover that has not run. Tests, board validation and the repository build are otherwise sound.

## What was done

Read the ticket, the diff against `base` (31feace), the build record and the plan decision. Ran every new suite and read
`services/runner/guard`, `show`, the hook and the settings entry. Did not start the show, a container or a browser.

## Evidence

Definition of Done:

1. Own checkout at `main`, `show think` included: unproven on the server (unit not installed, `~/show` absent, per the
   build record). The repository part (unit file, guard, hook) is present and its tests pass. Needs the cutover run.
2. Three refusals, each seen to fail: the 12 `Guard` tests pass (`test_show.py`: 65 OK). The seen-to-fail runs are the
   builder's own claims; not repeated. The refusals can be bypassed, see finding 1.
3. After AP-18 merged, page answers, tests pass in the show's clone: unproven; needs the cutover (a run on the
   server, after merge).
4. One written step in `infra/`: `infra/prod-server/show-checkout` and its README; `test_show_checkout.py` 10 OK.
   Proven in the repository.
5. Results, films and state kept: unproven; needs the cutover.

Runs: `test_show.py` 65 OK; `test_show_checkout_hook.py` 7 OK; `test_show_checkout.py` 10 OK; `board.py validate`: valid, 41
tickets. `check_private.py files` printed only a warning that the private list is empty on this machine (so names were not
checked there).

Attacks (step 3):

- `AGENT_PERCENT_PORT=08018 LAB_NAME=x services/runner/guard start` from this unmarked clone: exit 0, "allowed: a test
  show". Same for ` 8018`, `+8018`, `8_018`. `python3 -c "int('08018')"` is 8018, and `serve.py` reads the port with
  `int(...)`, so the page would bind the public port. Plain `8018` with `LAB_NAME=x` is refused. The guard compares the
  port as a string; the server parses it as a number.
- Case-changed lab name: allowed, but Docker names are case-sensitive, so no collision. No finding.
- `show think`/`start` in this clone without variables: refused (exit 2), as claimed.
- Hook: shell writes, the mark set by hand and a moved `origin/main` are named limits in the guard and hook headers.

## Decisions and open points

Findings:

1. BLOCKING, `services/runner/guard` (the `public()` and `start)` branch, lines ~62 and ~70): the port is compared as
   text with `8018`. `08018`, ` 8018`, `+8018` and `8_018` pass as a "test show" in a development checkout and
   `serve.py` then binds 8018. The guard's header names other limits, not this one, and it is the very case the guard
   exists for (the public page from a development checkout). Seen working above. Fix: accept only `^[0-9]+$` and compare
   numerically (and refuse anything else); add a test; the same for `serve.py` so the two parse alike.
2. BLOCKING, DoD items 1, 3 and 5 are unproven: they need the cutover on the server after the merge (build record says
   so itself). Needs a run of the cutover and its proofs, recorded by the test or deploy stage, on the merged commit.
3. Note, 28 changed files no DoD item needs: the branch carries the merge of `agent/board-lab-screens` (board tickets
   AP-24/25/27/28/29-33/35-40 and renumbered backlog files, `board/epics/*`, `board/README.md`, `admin/requests/*`,
   `admin/sessions/2026-12-15-lab-screens.md`, `docs/decisions/2026-12-15-{alarms-through-ntfy,cv-*,
   the-readme-links-the-live-page}.md`, `README.md`, `CLAUDE.md`, `docs/workflow.md`, `.claude/rules/RULES.md`,
   `services/web/README.md`, partly `STATUS.md`). That makes the pull request far wider than the ticket; it is
   docs and board only, and no secret was seen in them.
4. Note, the hook only covers tool edits, and the guard's mark can be set by hand; both are named limits, and
   AP-23 (a separate user) is the real wall.

## Workflow observations

The build record's table of subcommands and its exact cutover commands were clear and easy to check. A merge of another
branch into a ticket branch makes review scope unclear; keep it out of the pull request.
