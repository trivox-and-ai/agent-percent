---
ticket: AP-28
stage: compliance
role: compliance
result: clear
commit: b24965fd5f45961ca13248ad97fb535ce1b12a3b
model: sonnet
tokens_out: total 33728
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The change shows the board's own export fields on the Lab screen. Nothing private, no new licence, no spending, no
outside service. The four notes of the first look were done. One note: the maintainer's private list is missing on this
machine, so names are not checked by any scan.

## What was done

Read the ticket, `05-compliance-plan.md`, `07-build.md` and `git diff base...HEAD` (board tool, `board.py`, `serve.py`,
`check.py`, `index.html`, tests, records). Ran `python3 tools/check_private.py commits base..HEAD` and `files`.

## Evidence

- `check_private.py commits base..HEAD`: no finding (only the warning that the private list is missing).
  `check_private.py files`: no finding.
- The real board's export (`export --out -`, about 185 KB) was searched for address, home-path and email shapes: none.
- Note 1 (subprocess output): `board.py` `_run` drops stdout and stderr on failure and logs only "board export failed
  (exit N / timeout / unreadable)". `serve.py` `log_message` prints nothing. Answers on failure are 400, 404 or 503 with
  no echo of the request.
- Note 2 (key check): `KEY.fullmatch(r"AP-[0-9]{1,6}")`; the ticket is looked up in the export's own dictionary, so the
  query never builds a path. Links on the page are checked again with full-match patterns on the server and in the page.
- Note 3 (scan on the real board): `BoardPath.test_the_servers_answers_over_the_real_board_hold_nothing_private` runs the
  scan on the answers over the real board; a case beside it was seen to find a planted leak. No screenshot was taken, so
  the look of the page is not covered (see notes).
- Where data goes: `/board` answer and the Lab screen only. Fields are chosen by name: request names in `blocked_by`
  become one flag, `blocked_by_request`, and do not leave. Export to stdout writes no file. `/board` reads and never
  writes; the shell is not used (`shell=False`, fixed argument list, `stdin` closed). Page text is set with
  `textContent`, never as markup. Links go to the project's own GitHub only. Polling only while the Lab is shown, with a
  20 s server cache and one run at a time.
- Failure: a failed or stale refresh keeps the last good answer with `stale: true`, or 503 without text.
- `check.py` lists `/board` as the sixth known path and tries four more paths that must answer 404.
- Licences, platform terms, money: nothing added.

## Decisions and open points

Notes, none a block:

1. The private list (`~/.config/agent-percent-private/values.txt`) is missing on this machine, so no scan here checks
   names or streets. Board texts are public on GitHub already, so this change adds no new exposure; the maintainer
   should still fill the list (`check_private.py install`).
2. `/board?key=` serves all comments of a ticket to anyone who can reach the page. Same text as GitHub; already accepted
   in the first look.
3. No screenshot of the Lab screen was taken; if the tester takes one, check that the browser window shows no address.

## Workflow observations

The scan helper takes no file arguments, so a single served answer cannot be scanned from the command line; the build
solved it with a test. A small option on `check_private.py` would help (input for the retro).
