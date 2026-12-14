---
ticket: AP-14
stage: review
role: reviewer
result: change
commit: 4adbf598a2b5919781c6e70874cb27931c226e8b
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 38377
started: 2026-12-14
ended: 2026-12-14
---

## Summary

One blocking finding: the hook for `git` is gone around with an ANSI-C quoted option, `git commit -m x $'-n'`, which skips the git hooks and which the hook allows. I ran it for real in a throwaway repository. Everything else in the Definition of Done is proven.

## What was done

Read the ticket, the diff (`git diff base...HEAD -- . ':!runs'`) and `21-build.md`. Ran the 70 tests of `tools/tests`, the file scan on the clone, and about 120 commands through `.claude/hooks/private_data.py` as JSON on standard input. The real private list was not opened and `install` was not run. Scripts and the throwaway repository are in the scratchpad, outside the clone.

## Evidence

Definition of Done:

| Item | Proof |
|---|---|
| compliance agent, two looks, takes over `safety` | `.claude/agents/`, `docs/workflow.md`, `finish` skill diff; plan and change records exist as `02`, `04`, `06`... in `runs/AP-14` |
| plan question (data, destination, can it be avoided) | agent text in the diff; not run |
| `block` stops merge; `board.py` refuses without `clear` on present code | `Board.check_records` and `check_plan` in `tools/board.py`; tests in `test_board.py`; `evidence/gate-tests-before.txt` shows failing first; the 70 tests pass here |
| never repeats a private value | hook stderr names place and kind only (seen in every denial I triggered) |
| one scan command, hooks, CI | `tools/check_private.py files`, `commits`; `ci.yml` job `private`; `check_private.py files` on the clone is clean (only the warning that the private list is empty) |
| private list outside the repository, match not printed | list path outside the clone; the warning above shows it is read from there; not opened by me |
| PR or comment text scanned; unreadable or unknown text denied | hook `gh_problem`; `gh pr create --body hello` allowed, variable or pipe bodies denied (see my run and `20-test.md` table) |
| each finding kind has a test seen to fail first | `evidence/*-before.txt` files; not rerun in full by me |

Tried (step 3):

- `git commit --no-verify`, `-n`, `-nm`, `-an`, `-c core.hooksPath`, `config core.hookspath`, `--exec-path=`, `GIT_CONFIG_COUNT` prefix, `git ci` alias, `difftool`, `send-email`, `hook`, `filter-branch`, `rebase -x`, `submodule foreach`, `--no-verif`: all denied.
- `--no-ve`, `--no-v`, `--n`: allowed by the hook, but git itself refuses them as ambiguous (checked in a repository with a failing pre-commit hook). Not a hole.
- `git commit -m b $'-n'` in a repository whose pre-commit hook fails: the hook allowed the command (exit 0) and the commit was made without the git hook running. Same for `git push $'--no-verify'`, `$'--no-verify'`, `-$'n'`, `--no-$'verify'` (all exit 0 from the hook).
- An option taken from a variable (`N=-n; git commit -m a $N`, `${N:--n}`): allowed by the hook. The hook's own limits name "a command, a variable or a path whose name is put together from pieces", which does not name an option; this is the same kind of fault as `$'-n'`.
- `git -c core.sshCommand=...`, `-c credential.helper=...`, `-c url.x.insteadOf=...`, `push --receive-pack=`, `push -o`, `log --output=`, `grep -O`: allowed. They do not skip the hooks; a note only.

## Findings

1. **Blocking.** `.claude/hooks/private_data.py`, `git_problem` (about lines 100-125) and `command_problem`. The check for `-n` and `--no-verify` reads the words as written and does not see that the shell turns `$'-n'`, `$'--no-verify'`, `-$'n'`, `--no-$'verify'` or an option held in a variable into the real option. Seen: `git commit -m b $'-n'` committed in a repository with a failing pre-commit hook, and the hook returned exit 0. This is a way around the guard that works and is not named in its limits. It is the same kind as the one the build record `21-build.md` says it closed (a list of bad forms of an open-ended input). A fix of the kind: deny any `git commit` or `git push` word that contains `$` in an option position (or any shell expansion not in a plain message), the same way `expands` is used for `gh`.
2. Note. `.claude/hooks/private_data.py`: `git -c` with `core.sshCommand`, `credential.helper`, `url.*.insteadOf`, `core.fsmonitor` and `core.editor` is allowed. They can run a program or change where a push goes, though not skip the git hooks. Name them in the limits or deny them.
3. Note. Changed files that no Definition-of-Done item needs: the backlog reordering renames (`board/backlog/0NN-AP-*.md`), new tickets `board/backlog/002-AP-18.md`, `007-AP-20.md`, `009-AP-19.md`, `docs/decisions/2026-12-14-half-product-half-support.md`, `docs/decisions/2026-12-14-when-a-video-is-published.md`, `board/README.md`, `docs/token-budget.md`, and `admin/sessions/2026-12-14-bootstrap.md` edits. They are product-planning items from the maintainer's session and carry no private data, but they belong to other tickets.
4. Note. The file scan found nothing private in the clone; the private list is empty on this machine, so names and streets were not checked here.

## Decisions and open points

Verdict `change` for finding 1 only. When the hook handles words that contain `$` in git option positions and a test is seen to fail first, this is ready.

## Workflow observations

Five rounds in a row found a new form of the same open-ended input. A deny-by-default on git words with any shell expansion would end the series, as `21-build.md` itself argues for commands.
