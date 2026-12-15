---
ticket: AP-34
stage: review
role: reviewer
result: merge
commit: 2bf37a40107a0fd9901fa83475b29928e12e0542
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 39489
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The hook, the settings and the tests do what the six Definition-of-Done items say. I found no way around the hook in 27
probes. One test of the hook's timing still fails at a load of about 15 on 2 processors; that is a note.

## What was done

Read the ticket, the diff `base...HEAD`, `02-build.md`, `07-build.md` and `retro.md`; ran the tests and probed the hook.


## Definition of Done

1. Settings deny `Read(~/.config/gh/**)` and `Edit(~/.config/gh/**)`, and a test fails when either is missing: the
   diff of `.claude/settings.json` adds both; `test_the_settings_deny_the_file_tools_the_github_login` checks both and
   passes (run by me). `02-build.md` shows it failing before the change (25 failures on the unchanged code).
2. The data hook denies the folder, `GH_CONFIG_DIR` and `hosts.yml` with its own message: the `GH_LOGIN` pattern is
   checked before the private-list pattern; `test_the_token_of_the_github_login_cannot_be_read` passes (run by me) and
   asserts "GitHub login" is in and "private list" is not in the denial.
3. `gh auth status` and other folders pass: tested by me (`gh auth status`, `ghostty`, `gh-x`, `gh.` all exit 0) and by
   the same test's allowed list.
4. New tests seen to fail on the unchanged hook and settings, shown in the build record: `02-build.md` lines 41-53
   (`FAILED (failures=25)`, `0 != 2`, rule not in the deny list).
5. The docstring says what is not stopped and what covers it: the diff adds the search through the home directory and
   a token printed anyway, covered by `tools/check_private.py`.
6. What CI runs passes: `board.py validate` gives "board is valid: 21 tickets"; the two test modules passed except the
   timing test below, which passes when run on its own with the other new tests (3 tests OK).
   The `check_private.py files` step ran and only warned that the private list is missing.

## Evidence

Tried (step 3), with a script that feeds the hook Bash calls (`/tmp/.../scratchpad/probe34.py`, outside the clone):

- Denied with the new message: plain path, `g""h`, `g\h`, `$(echo gh)`, `cd ~/.config && cat gh/...`, `cd ~/.config; ...`,
  `cd ~ && cat .config/gh/...`, `gh/../gh/`, upper case `GH`, globs (`~/.c*/gh`, `~/.con*`, `g?`, `[g]h`, `{gh,x}`,
  `h*`, `host?.yml`), `$XDG_CONFIG_HOME/gh/...`, `tar c`, `cd` into the folder, `env GH_CONFIG_DIR=a gh x`.
- Passed as intended: `gh auth status`, `~/.config/ghostty/c`, `~/.config/gh-x/a`, `~/.config/gh./x`.
- File tools (Read, Edit, Write, Grep, Glob) are covered by the test, which I ran.
- Full run of `test_check_private` and `test_board`: 57 tests in 316 s at a load of 12 to 15; one failure,
  `test_the_data_hook_denies_when_it_takes_too_long` (the subprocess ran past 1 + 30 s). Run alone with the two new
  tests the same load gave OK in 28 s.
- Pages outside the repository: none were needed.

## Findings

- note, `tools/tests/test_check_private.py` line 453: the timing test still fails once at a load of about 15 on 2
  processors in a full run; it passes alone. The retro's fix widened the margin but a heavily shared server can still
  exceed it. CI machines are not loaded this way. No change needed for this ticket.
- note, `.claude/skills/finish/SKILL.md`, `tools/board.py`, `board/README.md`, `board/backlog/003-AP-16.md`,
  `STATUS.md`, `tools/tests/test_board.py`: no Definition-of-Done item of AP-34 needs them. They carry the five
  proposals of the retro (`retro.md`), settled in `07-build.md`, and each is small and tested; I do not hold the ticket
  for them.
- note, `.claude/hooks/private_data.py`: `printenv GH_TOKEN`, `echo $GH_TOKEN` still pass; the hook's docstring and
  AP-16 (new item) name this. It is not a loosening.

No blocking findings. No secrets or private paths in the diff (the tests build the home path from pieces).

## Decisions and open points

The deny rule is the maintainer's decision of the admin dialogue of 2026-12-15, named in the ticket. Nothing is loosened.

## Workflow observations

The server's load makes a full test run take five minutes; the timing test is the one that notices.
