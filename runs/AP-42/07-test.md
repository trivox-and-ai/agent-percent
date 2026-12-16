---
ticket: AP-42
stage: test
role: tester
result: pass
commit: c869954540ddd0d62681e0921f64ba7ad52b5ad5
model: claude-sonnet-5-5
tokens_out: total 41288
started: 2026-12-16
ended: 2026-12-16
---


## Summary

The deploy holds on the live server: the service, the page and the show's check all name the show's own checkout at
`fdc9bbd` on `main`; the page answers 200 locally and under its public name; the tests pass in that checkout and leave it
clean; results, films and the best attempt are kept. 17 cases run, 0 failed.

## What was done

Read-only checks of the live service and `~/show`, the show's tests under `nice`, and `show think 0` / `show check` from
both checkouts. No service, unit, file of `~/show` or container was changed; no model was called; nothing is left running.
One extra command, `show start` from the development checkout, was refused by the permission check before it ran and was
not retried.

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `systemctl --user cat agent-percent-show`, Exec lines | name `%h/show/agent-percent` | both ExecStart and ExecStop name it: pass |
| 2 | `is-active` | active | active: pass |
| 3 | page process line and its pid file | `serve.py` under `~/show/agent-percent` | `python3 ~/show/agent-percent/services/runner/../web/live/serve.py`: pass |
| 4 | local config `agent-percent.checkout` | `show` | `show`: pass |
| 5 | HEAD an ancestor of `origin/main` | exit 0 | 0: pass |
| 6 | `git status --porcelain` in `~/show` (before and after tests) | empty | 0 lines both times: pass |
| 7 | worktree lists of both checkouts | the show's checkout is not a worktree of the development one | development list has 6 entries, none is `~/show`; the show's own list has only itself, detached: pass |
| 8 | `show check` in `~/show` | allowed | `allowed: the show's own checkout, at fdc9bbd on main`, 0 (also after the tests): pass |
| 9 | page on 127.0.0.1:8018 and under the public name (name read from the environment inside a script, codes only) | 200, 200 | 200, 200: pass |
| 10 | `services/runner/test_show.py` in `~/show`, nice 10 | OK, tree clean | 70 tests OK, clean: pass |
| 11 | `infra/prod-server/test_show_checkout.py` in `~/show` | OK, tree clean | 19 tests OK, clean: pass |
| 12 | `show think 0` from the development checkout (should be refused) | refused, 2, nothing made | `refused: this is a development checkout ...`, exit 2: pass |
| 13 | `show check` from the development checkout; and with only `AGENT_PERCENT_PORT` set | refused, 2 | both refused (second: needs both port and lab name), 2: pass |
| 14 | `show think 0` from `~/show` | runs from the show's checkout | exit 0, "Nobody is connected"; the agent ran at once with `--ideas 0` and left no process of the show's own behind (the one seen belonged to another tester's temporary show): pass |
| 15 | Results kept: files of the old results folder (except pid, log, level, live frame, beat, `in`, `watched`) present in the new one | none missing | none missing; films 96 old, 99 new (new ones written since): pass |
| 16 | Best attempt: `best.json` route/time/reached/left old vs new; page's last `better` event vs `best.json` | equal | equal; page and file both give time None, reached `blue key` 26.46: pass |
| 17 | Nothing deleted: old results folder, the unit copies | still there | old folder present; `.before-AP-41` and `.before-<date>` units present: pass |

Checks that need a line of note. Case 16: the page window holds a `better` event now, as the deploy record predicted; it
would be empty after an hour of replays, so the check is time-bound. Not run: an Edit-denied hook case against `~/show`
(the hook's own suite is covered by AP-41's tests); the ticket's DoD does not need a live proof of it beyond that.

## Decisions and open points

- Case 14 found that `show think 0` from the show's checkout exits 0 and starts a short agent; this is the expected
  behaviour of the command with zero ideas, not a fault.
- `show start` from the development checkout was not run by this test (blocked by the permission check; the guard's
  refusal of `start` is covered by case 12's code path and AP-41's tests).
- Note: the development checkout is at `f6ba296`, so `git pull` there was done safely after the move, as the README says.

## Workflow observations

The load average was high (about 9) from another tester's show; the tests still passed under `nice`.
