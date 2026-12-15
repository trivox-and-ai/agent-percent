---
ticket: AP-34
stage: build
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The file tools are denied the gh configuration folder in `.claude/settings.json`, and the data hook denies any tool
call that names that folder, `GH_CONFIG_DIR` or the file name `hosts.yml`, with a message of its own. The 25 new checks
were seen to fail on the unchanged code and pass now. One older test, a timing test, fails on this server with or
without the change.

## What was done

- `.claude/settings.json`: `Read(~/.config/gh/**)` and `Edit(~/.config/gh/**)` added to `permissions.deny`.
- `.claude/hooks/private_data.py`: a pattern `GH_LOGIN` for the folder `.config/gh` (any number of slashes, followed
  by the end of the word or a `/`, so `.config/ghostty` passes), `GH_CONFIG_DIR`, and `hosts.yml` or `hosts.yaml` as a
  word of its own. It is checked before the private-list pattern, on the same text: the paths of the file tools, the
  Glob pattern and the Grep glob, and the shell text with its quotes and backslashes taken out. The denial says "the
  GitHub login's token is not read by an agent; gh auth status shows the login without it". The docstring names the
  new denial, and its list of what is not seen now names a search for a token's content and what finds a token that
  was printed anyway.
- `tools/tests/test_check_private.py`: `data_hook` keeps the denial text; two new tests,
  `test_the_token_of_the_github_login_cannot_be_read` (15 shell commands and 8 file-tool calls denied with the new
  message and without the private-list message; `gh auth status`, `gh pr view 5`, a folder `ghostty`, another folder
  under `.config`, `gh_config` in a search and `myhosts.yml.txt` allowed; a Write into the repository whose content
  names the folder allowed) and `test_the_settings_deny_the_file_tools_the_github_login`.
- `STATUS.md`: an open item for AP-34.

No test or command opened the token file: the hook reads only the text of a call, and the tests give it text.

## Evidence

**Seen to fail first.** The tests were added before the hook and the settings changed, then run:

```
python3 -m unittest tools.tests.test_check_private.PrivateTest.test_the_token_of_the_github_login_cannot_be_read \
    tools.tests.test_check_private.PrivateTest.test_the_settings_deny_the_file_tools_the_github_login
Ran 2 tests in 7.558s
FAILED (failures=25)
```

The 25 failures: `AssertionError: 0 != 2` for each of the 23 denied calls (the unchanged hook let every one through,
among them `cat ~/.config/gh/hosts.yml`, `GH_CONFIG_DIR=/tmp/x gh pr view 5`, `find ~ -name hosts.yml`, Read of
`~/.config/gh/hosts.yml`, Glob `**/hosts.yml`), and `'Read(~/.config/gh/**)' not found` and `'Edit(~/.config/gh/**)'
not found` in the deny list. The allowed cases passed on the unchanged hook too.

**After the change**, the same command: `Ran 2 tests in 9.017s`, `OK`.

**What CI runs**, in this worktree:

| Step | Result |
|---|---|
| `python3 tools/board.py --self-test` | 25 tests, OK |
| `python3 -m unittest discover -s tools/tests -p test_usage_guard.py` | 16 tests, OK |
| `python3 tools/board.py validate` | board is valid: 21 tickets |
| `python3 tools/board.py export` | 21 tickets and 6 epics exported |
| `python3 tools/check_private.py --self-test` | 31 tests, 30 pass; `test_the_data_hook_denies_when_it_takes_too_long` errors (see below) |
| `python3 tools/check_private.py files` | exit 0, with the warning that the private list is empty |
| `python3 tools/check_private.py commits origin/main..HEAD` | exit 0 on `9cbee56` and `ccb4a8c`, with the same warning |

**The timing test.** `test_the_data_hook_denies_when_it_takes_too_long` gives the hook one second and the test ten;
here the subprocess runs past ten seconds (`subprocess.TimeoutExpired`). It fails the same way on an untouched copy
of `origin/main` (`git archive origin/main`, the single test run there: `FAILED (errors=1)`), so it is not caused by
this change. The server had a load average of 12 on 2 processors at the time.

## Decisions and open points

- `hosts.yml` is denied as a name of its own, beyond the folder, because it is what a search for the token file by
  name would use (`find ~ -name hosts.yml`, a Glob for it). Nothing in this repository has a file of that name.
- `cd ~/.config && cat gh/hosts.yml` is denied twice over (`.config` alone is already the private-list folder's parent,
  and `hosts.yml` is now a name of its own); the message is the gh one because that check runs first.
- The run records of this ticket are numbered `01-plan`, `02-build` as asked; the plan's compliance record has no
  number free before the build.
- The board tool gave the key AP-21, which other branches already use; the ticket was renamed to AP-34 by hand and
  the next free key set to AP-35, then `validate` passed.

## Workflow observations

- The timing test of the data hook depends on the speed of the machine; on a loaded server it fails without a code
  change. Input for the retro: either a longer limit in the test or a separate measurement of the hook's own time.
- The commit hook warns that the private list is empty in this worktree.

## Addendum: the plan was built before compliance cleared it

The coordinator started the build without the first look of `compliance`, by mistake; the finish skill requires that
look before a build. It was done afterwards on the plan's own commit and judged the plan as if nothing were built:
`03-compliance-plan.md`, result `clear`. Recorded here as a skipped step, for the retro.

A second fault of the same session: the branch was made from `main`, whose board lacks tickets of unmerged branches,
so the board tool handed out a key already in use (AP-21); it was renamed to AP-34 by hand.
