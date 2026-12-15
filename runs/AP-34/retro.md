---
ticket: AP-34
stage: retro
role: supervisor
result: done
model: claude-opus-5-5
tokens_in:
tokens_out: total 61072
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The change is small and right, and one round was enough. Most of the cost was in the process: the plan was built before
compliance cleared it, the board tool handed out a key already in use, and a timing test that fails on this server was
noted by three stages and fixed by none. What the test measures does show a real fact: the time limit is not kept.

| Stage | Assessment |
|---|---|
| Plan | Good. It says what the guard must stop, what it does not stop and what covers that, as the `finish` skill asks for a guard. |
| Compliance at the plan | Run after the build, by mistake, on the plan's own commit; `clear`, 19414 tokens. It judged the plan alone, and its one request (no real token or login name in the records) was checked at the second look. |
| Build | Well proven: 25 failures on the unchanged code, then OK, and the CI set run. It started from `backlog` without the clearance and recorded that openly. It ticked "What CI runs passes" while one test of that set errors, with a reason. |
| Compliance at the change | `clear`, 25595 tokens. It read the diff by eye for names, because the private list is still empty. |
| Review | `merge`, 32111 tokens. Good probes of its own (case, backslash, null byte, `python3 -c`). It found that `GH_TOKEN` in the environment is not covered; it is out of the ticket's scope and nothing settles it yet. |
| Test | `pass`, 42863 tokens, about 65 cases. It reproduced the failure on the base tree itself instead of trusting the record. |

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, first paragraph: replace "The board tool does not start a ticket without that." with "Before the first build commit, run `python3 tools/board.py move <KEY> in-progress`; the tool refuses it without that clearance, and a build of a ticket still in `backlog` or `todo` is the skip this check exists for." | The ticket went straight from `backlog` to `in-review` (`9cbee56` creates it in `backlog/`, `d9979d0` moves it to `in-review/`); it was never in `in-progress`. `check_plan` in `tools/board.py` runs only in `move`, for `in-progress` and `in-review`, so the gate the skill names was never asked. `02-build.md`, addendum: the build ran before the first compliance look. | fix | Applied: the first paragraph of `.claude/skills/finish/SKILL.md` now names `python3 tools/board.py move <KEY> in-progress` before the first build commit (`07-build.md`). |
| 2 | `tools/board.py`, `Board.new`: also take as used every `AP-n` in the file names under `board/` and `runs/` of every local and remote-tracking branch (`git for-each-ref --format='%(refname)' refs/heads refs/remotes`, then `git ls-tree -r --name-only <ref> -- board runs`), so the next key is above all of them. Add a test to the board self-test with a second branch holding a higher key, and see it fail first. | `02-build.md`: on a branch made from `main` the tool gave AP-21, which `9c59a76` on `agent/AP-18-prototype` already uses; it was renamed to AP-34 and the counter set to AP-35 by hand. `main` still says "Next free key: AP-21" while keys up to AP-33 are taken on other branches. Pull requests are the only way to `main` (`RULES.md` §5), so the counter on `main` cannot be kept current by hand. | fix | Applied: `Board.keys_on_branches` in `tools/board.py` reads `git ls-tree` of every local and remote-tracking ref; `new` stays above every key found. Test `test_new_skips_the_keys_of_other_branches` seen to fail first, then passes; `board/README.md` updated (`07-build.md`). |
| 3 | `tools/tests/test_check_private.py`, `test_the_data_hook_denies_when_it_takes_too_long`: replace `timeout=10` with the margin the settings really give, read as in `test_the_time_limit_is_below_the_timeout_of_the_hook` (the hook's timeout in `settings.json` minus `TIME_LIMIT`, now 60 - 30 = 30 seconds), and say in a comment that the hook overruns its limit by many seconds under load. | Run for this retro at a load average of 8.6 on 2 processors: the hook with `TIME_LIMIT = 1` denied correctly, with `TimeoutError`, after 16.2 seconds; the test, which allows 10, errors (`Ran 1 test in 10.099s`). It errors on `origin/main` too (`02-build.md`, `06-test.md` case 14). The build, the compliance look and the test each passed it on to the retro. The present test fails on a loaded machine and says nothing about the margin that matters. | fix | Applied: the test allows one second plus the hook's timeout minus `TIME_LIMIT` (31 s), with the comment. Fails when the alarm is removed from the hook; passes at a load of about 7 on 2 processors where the old test errors (`07-build.md`). |
| 4 | `board/backlog/003-AP-16.md`, new Definition-of-Done item: "A command that prints the environment or a token variable (`env`, `printenv`, `set`, `echo $GH_TOKEN`) is denied on any desktop that is broadcast, or the environment holds no secret there; the data hook's docstring says which." | `05-review.md`, Evidence: `printenv GH_TOKEN`, `echo $GH_TOKEN` and `env \| grep GH_` all pass the hook. `RULES.md` §1 says secrets are "passed by environment, never echoed", and nothing stops the echo. AP-34 covers only the token file. AP-16 is the open ticket about security practice. | ticket (AP-16) | Added to the Definition of Done of AP-16, with `updated: 2026-12-15` and a dated comment naming this retro. |
| 5 | `STATUS.md`, Open items: delete the item "The command line GitHub login of the development server keeps its token as plain text; agents are denied reading it (AP-34)." | `05-review.md`, second note: it describes a guard, not something left to do, so it never closes. The fact is kept in the docstring of `.claude/hooks/private_data.py`, where an agent who meets the denial reads it. | fix | Applied: the item is removed from `STATUS.md`. |

## What was done

Read the ticket, its six records, the log and diff of `base..HEAD`, the rules, the `finish` skill, the gates in
`tools/board.py` (`new`, `move`, `check_plan`, `problems`), the data hook's time limit and its two timing tests, the
hook timeouts in `.claude/settings.json`, the Definitions of Done of AP-3 and AP-16, and the retros of AP-1, AP-14 and
AP-17. Ran the timing test once and the hook once on its slow input with a long timeout.

## Evidence

- `git show --stat 9cbee56`: `board/backlog/015-AP-34.md` created. `git show --stat d9979d0`:
  `.../015-AP-34.md => in-review/001-AP-34.md`. No commit holds an `in-progress/` file for AP-34.
- `tools/board.py`, `move`: `if column in ("in-progress", "in-review"): self.check_plan(key)`; nothing else calls it
  before a build.
- `git log --oneline` of the main checkout: `9c59a76 docs(AP-21): ...` on `agent/AP-18-prototype`; `board/README.md` on
  `base`: "Next free key: AP-21".
- Timing, in this clone:

      uptime: load average: 8.60, 10.26, 10.43   (nproc: 2)
      test_the_data_hook_denies_when_it_takes_too_long: Ran 1 test in 10.099s, FAILED (errors=1)
      the same call, timeout 120 s: exit 2 after 16.2 s, "the command cannot be checked (TimeoutError)"
      the hook on `ls`: exit 0 in 0.19 s

  The overrun is in the check, not in starting Python. The hook's timeout in `settings.json` is 60 and `TIME_LIMIT`
  is 30, so at this load the real hook still denies in time, with about 15 seconds to spare.

## Decisions and open points

- No proposal blocks this merge. Proposals 1 to 3 touch a skill, the board tool and a test, so applied here they cost
  one more round of compliance, review and test (skill step 4). Proposal 5 changes `STATUS.md` only.
- The plan look after the build is not proposed as a check that refuses the close: by record numbers it would refuse
  AP-34 for a skip that is already recorded and was cleared. The lasting answer is the stage guard of AP-3, whose
  items already say that the next stage is computed from the records; nothing is added there.
- The build's own tokens are not recorded (plan and build have empty token fields). AP-3 already promises that; not
  proposed again.
- No deletion from `RULES.md`: nothing in this ticket showed a rule there to be useless. Earlier problems did not come
  back: the clone held all six records (AP-14 retro, proposal 3), and every commit holds only this ticket's work (AP-17
  retro, proposal 4).

## Workflow observations

- The guard denies shell text that only names the folder, so the review and the test wrote their probes with the file
  tools. That is the intended behaviour, and the hook's docstring already says it.
- About 120000 tokens for the three checks of a 48-line change; one round, so nothing was wasted on repeats.
