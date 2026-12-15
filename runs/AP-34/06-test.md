---
ticket: AP-34
stage: test
role: tester
result: pass
commit: d9979d02f5033731f8a34bb7009bb5ec8fb352df
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 42863
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The hook and the settings do what the ticket says. About 65 cases were run and none failed on this ticket.
One existing test (the hook's time limit) also fails on the base tree, on this loaded server; AP-34 does not cause it.

## What was done

Tool-call JSON was fed to the hook; the token file was never opened. The new tests were run against the base hook and
settings, and the whole suite against the commit. The shell command that wrote my first test script was denied by the
hook, which is the behaviour under test; the script was then written with the file tool.

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | settings.json is valid JSON and denies Read and Edit of the gh folder | both rules present | ok |
| 2 | New tests on the unchanged hook and settings (base tree) | fail | 2 settings subtests and 8 hook subtests fail |
| 3 | New tests on HEAD | pass | pass |
| 4 | Bash cat, ls, cd, grep naming the gh folder, written with ~, $HOME, ${HOME}, the full home path, `//`, `/./`, `/../`, quotes, backslash, backticks, a tab, and `;` `\|` `)` `>` or a newline after the name (about 25 variants) | exit 2 | all exit 2; most with the GitHub login message, and `g[h]`, `cd ~/.config && cat gh/*`, `.config/ gh` with the older private-list message (still denied) |
| 5 | GH_CONFIG_DIR as assignment, with env, in grep | exit 2, login message | ok |
| 6 | hosts.yml, hosts.yaml, Hosts.YML under any folder, inside python -c | exit 2 | ok |
| 7 | Read, Edit, NotebookEdit, Grep path, Glob pattern naming the folder or hosts.yml | exit 2 | ok |
| 8 | `gh auth status`, ghostty config cat and ls, Read of a ghostty path, folders `gh.`, `gh-foo`, `gh_x` | exit 0 | exit 0 |
| 9 | `gh auth status --show-token` and `-t` | exit 2 | exit 2 ("would print a token") |
| 10 | Write content or Edit new_string that mentions the names, in a repo file | exit 0 | exit 0 |
| 11 | A 2 MB command ending with the gh folder | exit 2 in time | exit 2 |
| 12 | The same command twice | same result | the hook keeps no state; repeats gave the same result |
| 13 | Whole suite on HEAD (31 tests) | all pass | 30 pass, 1 error: `test_the_data_hook_denies_when_it_takes_too_long` (10 s timeout, load average about 10) |
| 14 | That one test on the base tree | passes if load were not the cause | also errors on base, so AP-34 does not cause it |
| 15 | `board.py validate`, `check_private.py --self-test` | pass | pass |
| 16 | The build record shows the new tests failing on the old hook (by reading) | present | `runs/AP-34/02-build.md` claims it; I reproduced it in case 2 |
| 17 | The docstring says what this does not stop and what covers it (by reading) | present | names a whole-home search and `tools/check_private.py` for a printed token |

## Decisions and open points

Notes, not failures. A normal command that only mentions a name is denied too: a commit message about hosts.yml,
`ansible-playbook -i hosts.yml`, or a grep for GH_CONFIG_DIR in docs. The ticket asks for exactly this ("names"), and the
denial points to the file tools. A later ticket may narrow it if a project file called hosts.yml appears.
The time-limit test needs a quiet machine; worth a look in the retro.

## Workflow observations

The hook denies shell commands that merely contain these paths, so test scripts about them are best written with the
file tool.
