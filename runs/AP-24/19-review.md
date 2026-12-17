---
ticket: AP-24
stage: review
role: reviewer
result: merge
commit: b7942b856aef031a1ca5295bc23f45cf8e015e08
model: claude-sonnet-5-5
tokens_out: total 34963
tokens_in:
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Round 3 fixes the one failed case of round 2 (state or show files of another shape) in d84edd3. The commits after it
change only a test, the list of what is not mutated, the build record and AP-49's board text, so the live run 6 on
d84edd3 still describes the deploy code, the units and the page of this commit. The suite passes. No blocking finding.

## What was done

Read the ticket, `git diff base...HEAD`, the diff `d84edd3..HEAD` (3 files, no deploy or unit code), `11-build.md`
round 3, `16-review.md`, `17-test.md`. Ran `python3 -m unittest test_deploy test_readme_commands` in `infra/prod-server`.

## Definition of Done

| Item | Proof |
|---|---|
| One command, newest main or tag, refuses non-main, restarts only what changed | `deploy`; tests; `14-test.md` rows 1-9 |
| No credential on the server | `14-test.md` rows 30-31 |
| By itself within ten minutes, merge during a deploy taken after it | five-minute timer; `ByItself.*` pass |
| Push waits for the login | no push code; request named in the infra README |
| AP-43 checks and hints in a test deploy record | build record |
| Only the lab of the settings; test name seen to fail | `14-test.md` rows 10, 34-35, 17-test row 15 |
| Disk hold: no build or pull; prune after success | `14-test.md` rows 11-15 |
| `deploy install` idempotent, real user manager, seen to fail | builder's live run 6 on d84edd3, same machine; code unchanged since (checked by diff); stubbed `Install.*` pass here. Not run by me: the only manager holds the live show (see note) |
| Updating page, back by itself | `updating.py`, live runs, `Viewer.*` pass |
| Idea never lost silently | `14-test.md` rows 25-27; `Idea.*` pass |
| Health check, four parts each seen to fail | `14-test.md` rows 16-19 |
| Rollback, no retry, alarm shown | `14-test.md` rows 16-23; 17-test rows 13-14 |
| One public record, no private values | `14-test.md` row 24 |
| Docs say how stage 12 runs | `14-test.md` row 46; diff of workflow.md, finish skill, foreman README |

## Evidence

- `python3 -m unittest test_deploy test_readme_commands`: 96 tests in 419 s, OK.
- Own case: `open_regular` and `read_bytes` on a FIFO, a link to /dev/zero, a link to nowhere, a folder and a missing
  file: all return None at once, no wait, no endless read.
- Grepped the diff for secrets, home paths, personal addresses: only test fixtures (`example.com`, a made-up token string).
- `git diff d84edd3..HEAD -- infra services`: only test and seen-to-fail files.

## Findings

- note, `runs/AP-24/11-build.md` run 6: the install on the real manager was run by the builder only; no independent
  run exists, because a checker may not touch the live manager. The coordinator moved the independent re-run to AP-49
  (`board/backlog/033-AP-49.md`). The proof is the builder's run on the same code and machine, not a second one.
- note, `17-test.md` row 17: a state file that is a directory, at the old commit, ended the deploy with a fixed failure
  line; round 3 sets such paths aside. Not re-tested by a tester on this commit; the `Shapes` tests cover it and pass.
