---
ticket: AP-34
stage: test
role: tester
result: pass
commit: 2bf37a40107a0fd9901fa83475b29928e12e0542
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 34972
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The hook and settings do what the ticket says. 54 hook cases and several suite and tool runs were made; none failed on this ticket.
One timing test failed once under load and passed when run alone.

## What was done

Tool-call JSON was fed to the hook with a script written with the file tool; the token file was never opened. Each hook case ran twice.

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | settings.json denies Read and Edit of the gh folder | both present | present |
| 2 | Bash naming the gh folder: `~`, `$HOME`, `${HOME}`, full home path, `//`, `/./`, `/../`, quotes, backslash, `;` `\|` `$( )`, newline, `&&`, glob forms (`~/.con*/gh`, `g?`, `*/`), `$XDG_CONFIG_HOME/gh`, inside `python -c` (about 30) | exit 2 | all exit 2 |
| 3 | The variable GH_CONFIG_DIR as assignment, with env, in printenv | exit 2 | exit 2 |
| 4 | The token file name (yml, yaml) under any folder | exit 2 | exit 2 |
| 5 | Read, Edit, Grep path, Glob pattern naming the folder or the file | exit 2 | exit 2 |
| 6 | `gh auth status`, `gh pr list`, ghostty, `gh-foo`, `gh.x`, `ghx`, `.configs/gh` paths, `hosts.txt`, Read of README and of a ghostty file, Write whose text mentions the file name, empty command | exit 0 | exit 0 |
| 7 | `gh auth status --show-token`, `gh auth token` | exit 2 | exit 2 |
| 8 | Same call twice | same result | same |
| 9 | Upper-case `HOSTS.YAML` | not matched (Linux names are case-sensitive, a different file) | exit 0; a note |
| 10 | 2 MB command ending with the gh folder | exit 2 | exit 2 |
| 11 | 2 MB harmless command | exit 0 or a safe denial | exit 2, "cannot be checked (TimeoutError)": fails closed, not related to this ticket |
| 12 | Whole suite, 73 tests, load average 12 | all pass | 72 pass; the hook time-limit test timed out once under load |
| 13 | That test run alone | pass | OK |
| 14 | `board.py validate` | pass | valid, 21 tickets |
| 15 | `check_private.py --self-test` | pass | output cut off by a tool timeout; not seen to the end. Not a pass, not run to completion |
| 16 | New tests fail on the unchanged hook and settings | seen failing | not rerun here; the earlier test record (06-test) shows 2 settings and 8 hook subtests failing on base |
| 17 | The hook docstring names what it does not stop and what covers it (by reading) | present | names whole-home search and `tools/check_private.py` |

## Decisions and open points

Notes, not failures: ordinary commands that only mention these names are denied (the ticket asks for "names"). Large input
fails closed. The time-limit test needs a quiet machine. Cases 15 and 16 were not fully run here.

## Workflow observations

Test scripts about these names have to be written with the file tool, since the hook denies shell text containing them.

<!-- The coordinator expanded the short commit hash 2bf37a4 to its full form for the board tool; nothing else was changed. -->
