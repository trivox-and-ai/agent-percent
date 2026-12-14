---
ticket: AP-14
stage: review
role: reviewer
result: merge
commit: 0256fe22f72396de8191f6d6480a3ec52767c4b6
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 35127
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Verdict: `merge`. Every Definition-of-Done item has proof I ran or read; the new alias guard held against 27 command
shapes I tried. No blocking finding. Three notes.

## What was done

Read the ticket, the diff `base...HEAD` outside `runs/`, the hook, the board gate and the AP-14 records. Ran the whole
test suite and the file scan. Fed commands to the hook as JSON on standard input; never ran `gh`, never ran `install`,
never opened the real private list.

## Definition of Done

- compliance agent takes over safety, looks twice: `.claude/agents/compliance.md`, `finish` skill and `docs/workflow.md` in the diff; records `02`/`04` (plan) and `06`/`10`/`14` (change) exist.
- answers at the plan: personal data, credentials, outside data, where they end up, can design do without: in `compliance.md`.
- `block` stops the merge; `tools/board.py` refuses close without `clear` on the present code: `Board.latest`, `check_plan`, `check_records` read; tests in `tools/tests/test_board.py`; `evidence/gate-tests-before.txt` shows them failing first. All 70 tests pass for me.
- never repeats a private value: the hook and scan print only place and kind (seen below: stderr showed "a value from the private list" and no value).
- one command scans files, commit messages, author and committer addresses, taking in AP-15: `tools/check_private.py` (`files`, `commits`, `staged`, `push`); `tools/check_emails.py` removed; CI job `private` in `.github/workflows/ci.yml`; `python3 tools/check_private.py files` exits clean here. A hook before commit and push is `install`, which I did not run (the unit tests cover it).
- private values kept outside the repository, a match is reported without printing it: list lives in the home config directory; seen in the hook cases below.
- PR and comment text scanned before sending, unreadable or unknowable text denied: see Evidence.
- each kind of finding has a test seen to fail first: `evidence/*-tests-before.txt` (for example `retro-tests-before.txt` ends in FAILED, failures=10), `each-check-off.txt`.

## Evidence

- `python3 -m unittest discover -s tools/tests`: 70 tests, OK.
- Hook with a temporary extra list (a made-up value, a file outside the repo): denied (exit 2, value not printed) for `--body`, `--title`, `-t`, `--body-file`, `--body-file=`, `-F<file>`, `gh api -f`, `merge`, `review`, `release --notes`, `gist create <file>`, `pr edit`, `issue comment`, a case change, a backslash in the value, a value split by adjacent quotes, a trailing `--repo`. Allowed: clean body, clean file.
- Not safe for sending: `&& echo` after the command, `$(cat x)`, a missing body file: all denied.
- Alias and hook skipping: denied `git -c alias.p=push p`, `-c Alias.…`, `-c alias.ci="commit -n"`, `--config-env=alias.…`, `git config [--global|--file|--local|--add|set] alias.…`, `include.path`, `includeIf`, `core.hooksPath` by `-c` and `config`, `--unset core.hooksPath`, `--no-verify` in either place, `commit -nm`, `GIT_CONFIG_COUNT=… git push`, `-C . -c alias…`. Allowed as it should be: `git status`, `git commit -m "fix alias"`, `git push -n` (a dry run).
- `git -calias.p=push p` is allowed by the hook; git itself does not read `-c` joined to its value, so this is not a way round.
- Mention of the list's folder or its variable in a Bash command, even in a heredoc, is denied; I had to write my test script with the file tool. As the hook's header says.
- No private data in the added lines: only no-reply addresses, `example.com` and generic runner paths.

## Findings

- note, `runs/AP-14/14-compliance.md`, `15-review.md`, `16-test.md`: they name commit `8f20820`; the code has changed since. `tools/board.py` will refuse to close the ticket until a new compliance look, review and test exist. That is the intended gate, and this record is the review part.
- note, `.claude/hooks/private_data.py` header and the empty private list: names are not checked until the maintainer fills the list (`admin/requests/2026-12-14-private-list.md` asks for it). The scan warns of it. Also named in the header: a pre-existing alias, and text sent by other tools, are not seen.
- note, files that no Definition-of-Done item needs: `board/backlog/002-AP-18.md`, `007-AP-19.md`, the renumbering of the other backlog tickets, edits to `008-AP-6.md`, `004-AP-4.md`, `012-AP-8.md`, `docs/decisions/2026-12-14-half-product-half-support.md`, `admin/sessions/2026-12-14-bootstrap.md`. They are ticket and decision housekeeping from the same session, not code; none is wrong. Better in a separate pull request, but not blocking.

No blocking finding.

## Decisions and open points

The maintainer must fill the private list, or the name checks stay empty.

## Workflow observations

The guard that forbids even mentioning the list variable cost a rewrite of my test script; the header names it.
