---
ticket: AP-14
stage: build
role: developer
result: done
model: claude-opus-5-5
tokens_in:
tokens_out:
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Built as planned in `03-plan.md`: the scan, the private list, the hook on shell commands, the `compliance` agent and
its two gates in the board tool.

## What was done

- `tools/check_private.py` replaces `tools/check_emails.py`. It runs before each commit (files, names, identity,
  message), before each push, in CI, and inside the hook.
- `.claude/hooks/private_data.py` checks every text that `gh` sends, denies what it cannot read, denies switching the
  git hooks off and denies naming the private list.
- `.claude/agents/compliance.md`, the `finish` skill, `docs/workflow.md`: the first look replaces the safety check and
  moves behind the plan, because there is no design to judge before that.
- `tools/board.py`: no ticket starts without a cleared plan, none closes without a cleared change.
- Six made-up addresses in test records of AP-15 now use reserved example domains, so that the files scan clean.

## Evidence

- `evidence/each-check-off.txt`: with each check switched off at least one test fails; with all on they pass.
- `evidence/gate-tests-before.txt`: the gate tests fail on the former board tool.
- `evidence/tests-after.txt`: the tests of the scan, the hooks and the board.
- The scan over the whole history found the same six made-up addresses and nothing else. The private list was still
  empty at that time.

## Decisions and open points

- The private list waits for the maintainer to fill it. Until then every local run warns.
- The first version of the plan was blocked; `02-compliance-plan.md` says why.

## Workflow observations

- The merge hook also denies a shell command that only writes a file quoting a merge, as its message says.
