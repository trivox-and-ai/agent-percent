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

The five proposals of `retro.md` are settled: three fixes to a skill, the board tool and a test, one item added to
AP-16, and one open item removed from `STATUS.md`. The board tool no longer hands out a key that another branch uses,
and the timing test of the data hook measures the margin the settings give instead of a fixed ten seconds. Both new
checks were seen to fail first, and what CI runs passes on this loaded server.

## What was done

- `.claude/skills/finish/SKILL.md`, first paragraph (proposal 1): "The board tool does not start a ticket without
  that." is replaced by the explicit step `python3 tools/board.py move <KEY> in-progress` before the first build
  commit, which the tool refuses without the plan's clearance.
- `tools/board.py` (proposal 2): `Board.keys_on_branches` lists the refs with `git for-each-ref refs/heads
  refs/remotes` and runs `git ls-tree -r --name-only <ref> -- board runs` for each; every `AP-n` in those file names
  counts as used, and `new` takes the next key above all of them. It returns nothing when the root has no `.git` of its
  own (so a folder inside some other repository does not borrow that repository's keys), when git fails or when git is
  not installed.
- `tools/tests/test_board.py`: `test_new_skips_the_keys_of_other_branches`. A throwaway repository on its first
  commit (AP-1), a local branch `side` with `board/backlog/002-AP-7.md`, a remote-tracking ref `origin/other` with
  `runs/AP-12/01-plan.md`, and the work tree back on the first commit, where neither key is visible. `new` must give
  AP-13 and set the counter to AP-14. The tests without git (all the others) still pass, so the case without a
  repository is covered.
- `board/README.md`: the row of `new` says which keys it stays above.
- `tools/tests/test_check_private.py` (proposal 3): a helper `data_hook_timing` reads the hook's timeout from
  `.claude/settings.json` and `TIME_LIMIT` from the hook. `test_the_data_hook_denies_when_it_takes_too_long` now gives
  the hook a limit of one second and the subprocess one second plus that margin (60 - 30 = 30), and a run past it
  fails with "the hook did not deny within its limit plus the margin of 30 seconds" instead of an error. A comment
  says the hook overruns its limit by many seconds under load. `test_the_time_limit_is_below_the_timeout_of_the_hook`
  uses the same helper.
- `board/backlog/003-AP-16.md` (proposal 4): the retro's Definition-of-Done item on printing the environment or a
  token variable, `updated: 2026-12-15`, and a dated comment naming the AP-34 retro and the review's evidence.
- `STATUS.md` (proposal 5): the AP-34 open item is removed; `last_updated` is already 2026-12-15.

## Evidence

**Board tool, seen to fail first.** The test was added before `tools/board.py` changed:

```
python3 -m unittest tools.tests.test_board.BoardTest.test_new_skips_the_keys_of_other_branches
AssertionError: 'AP-13 created' not found in 'AP-2 created: board/backlog/002-AP-2.md\n'
Ran 1 test in 0.789s
FAILED (failures=1)
```

After the change: `Ran 1 test in 1.104s`, `OK`. On this repository the new scan reads 12 refs in 0.07 s and finds keys
up to AP-38, above the counter's AP-35, so the next `new` here would give AP-39.

**Timing test, seen to fail when the hook does not deny in time.** In a scratch copy of the tracked `tools/` and
`.claude/` with the new test, the line `signal.alarm(TIME_LIMIT)` of the data hook was replaced by `pass`, so the hook
never gives up:

```
Ran 1 test in 31.081s
FAILED (failures=1)
AssertionError: the hook did not deny within its limit plus the margin of 30 seconds
```

**The old test fails under load and the new one passes**, at a load average of about 6.5 to 8 on 2 processors:

| Test | Hook | Result |
|---|---|---|
| old (`timeout=10`), from `HEAD` | unchanged | `subprocess.TimeoutExpired ... timed out after 10 seconds`, `FAILED (errors=1)` |
| new, with `test_the_time_limit_is_below_the_timeout_of_the_hook` | unchanged | `OK`, 13.3 s for both |
| new | alarm removed | `FAILED (failures=1)` after 31.1 s |

**What CI runs**, in this worktree (load average 8.0):

| Step | Result |
|---|---|
| `python3 tools/board.py --self-test` | 26 tests, OK |
| `python3 -m unittest discover -s tools/tests -p test_usage_guard.py` | 16 tests, OK |
| `python3 tools/board.py validate` | board is valid: 21 tickets |
| `python3 tools/board.py export` | 21 tickets and 6 epics exported (to the scratch directory) |
| `python3 tools/check_private.py --self-test` | 31 tests, OK, in 73.4 s |
| `python3 tools/check_private.py files` | exit 0, with the warning that the private list is empty |
| `python3 tools/check_private.py commits` | run by the commit hook on each commit of this round, with the same warning |

## Decisions and open points

- The test gives the hook one second plus the margin, not the margin alone: with the real limit of 30 the hook is
  killed at 60, so it may overrun by up to 30; with a limit of 1 the same overrun ends at 31.
- A root without a `.git` of its own sees no other branches. The throwaway boards of the self-test live in temporary
  folders, and a board inside another repository must not take that repository's keys.
- The counter in `board/README.md` stays at AP-35. `new` now goes above it on its own, and changing the line by hand
  is what proposal 2 exists to end.
- The ticket stays in `in-review`; this round needs new compliance, review and test (skill step 4).

## Workflow observations

- The full private self-test took 73 s at this load; the timing test is no longer the one that fails.
