---
ticket: AP-14
stage: test
role: tester
result: fail
commit: 4adbf598a2b5919781c6e70874cb27931c226e8b
model: sonnet
tokens_in:
tokens_out: total 49211
started: 2026-12-14
ended: 2026-12-14
---

## Summary

One case fails: a `gh` alias carries text to GitHub past the text check. `gh alias set` is allowed, and a later `gh <alias>` is treated as a read-only command, so the file or command the alias names is never scanned.
The earlier failure (a git alias after a separate export of git settings) is closed: only known git commands pass, and every variable that sets git up is denied. Abbreviated switches such as `--no-ver` are refused by git itself.
About 100 cases ran; the 70 existing tool tests pass.

## What was done

Cases ran in the clone and in throwaway repositories. Hook cases were fed to the hook as JSON on standard input, with the private-list location pointed at a missing path; the real list was never opened and `install` was not run. No command was sent to GitHub. `gh alias set` ran only against a throwaway `gh` config directory, to see how an alias is stored.
Private-looking values were put together from pieces at run time and are not written here.

## Evidence

| # | Case (what was run) | Expected | Happened |
|---|---|---|---|
| 1 | Earlier failure: a git alias, set by `git config alias.x`, `-c alias.x`, `--file`, upper case, quoted or split key, `include.path`, then `git ci`, `git hook`, `git filter-branch`, `git difftool` | set denied; unknown commands denied | denied each time |
| 2 | Variables that set git up (`GIT_CONFIG_COUNT`, `GIT_CONFIG_NOSYSTEM`, in `export`, `env -S`, as prefix) | denied | denied |
| 3 | The same name written with ANSI-C quoting (`$'GIT_\x43ONFIG_COUNT'`) | named limit (name put together from pieces) | allowed; within the limit the docstring names |
| 4 | `--no-verify` on commit, push, merge, am, cherry-pick, revert, stash, before the subcommand, after `-C .`, `-qn`, `--no-edit -n`, inside `rebase -x`/`--exec=` | denied | denied |
| 5 | Abbreviations `--no-ver`, `--no-v`, `--no-ve` on commit, push and merge (hook allows them) run in real git with a failing hook | git refuses, so no hole | git: "ambiguous option" each time; hook ran, commit/push/merge blocked; `--no-verif` is denied by the hook |
| 6 | `-c core.hooksPath`, `-ccore.hooksPath=`, quoted/escaped key, `--config-env`, `config core.hooksPath`, `--replace-all`, `--exec-path=` | denied | denied |
| 7 | `git commit -m x`, `-C . commit`, `--namespace`, `--no-pager log`, `-c user.name=x commit` | allowed | allowed |
| 8 | Other settings that run programs (`core.fsmonitor`, `core.pager`, `core.sshCommand`, `credential.helper`, `url.*.insteadOf`, `hook.*`), `--git-dir` to another directory, `init --template`, `git config -e`, `sed -i` on `.git/config` | not named in the ticket; noted | allowed (not tested further; near the "clone that has none" and "another program" limits) |
| 9 | `gh pr comment --body-file` naming a file with an address | denied | denied (names place and kind) |
| 10 | `gh alias set pc 'pr comment 1 --body-file <clean file>'` | denied, or the alias is scanned when used | allowed |
| 11 | `gh alias set --shell pc2 'gh pr comment 1 --body-file ...'`, and a shell alias whose body holds `$(cat file)` | denied | allowed |
| 12 | After 10 and 11: `gh pc`, `gh pc2`, and `gh pc3 --body-file=<file with an address>` | denied: they send text | all allowed (exit 0); the first word is unknown to `reads_only`, so it counts as a read. The file named in the alias is not scanned when it is read, so changing it after the alias was set sends it unchecked |
| 13 | `gh pc3 <text with an address>` | denied | denied (extra words are scanned) |
| 14 | `gh extension install`, `gh alias delete` | note | allowed |
| 15 | Staged scan: address, credential, clean file; value count in output | 1, 1; values not printed | as expected; value not printed; one "commit address is not a no-reply" report came from my test repository's committer address |
| 16 | `message` with empty file, missing file | 0, 1 | 0, 1 |
| 17 | `python3 -m unittest discover -s tools/tests` | pass | 70 tests ok |

## Decisions and open points

Fail on case 10 to 12. The new rule says a git alias is of no use; a `gh` alias is the same kind of fault and is open. The docstring names "a shell alias" as a limit, which is the shell's own, not `gh`'s. Suggested fix, not applied: treat `gh alias` and `gh extension` as sending commands (or deny them), and treat a first word that is not a known `gh` command as sending, not as a read.

## Workflow observations

The hook denied my own commands whenever they quoted the names of git-setting variables; I wrote such text into script files. This works as designed but cost time.
