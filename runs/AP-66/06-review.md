---
ticket: AP-66
stage: review
role: reviewer
result: merge
commit: 01eddab98959cb7cea290c2a84c2dc5008313ab4
model: sonnet
tokens_out: total 36202
started: 2026-12-21
ended: 2026-12-21
---

## Summary

The check lets eight listed values pass in `infra/worker/install-worker.sh` only; the script equals the maintainer's file (`cmp`) and is mode 100755. The check's self-test passed (84 tests) and my own broken versions were refused. No blocking finding; CI is not read yet (not pushed).

## What was done

Read the ticket, the diff of `base...HEAD` without `runs/`, the decision file and the build record. Ran the self-test and tried breaking the exception by hand.

## Definition of Done

| Item | Proof |
|---|---|
| Script byte for byte, executable | `cmp ~/inbox/ap-worker/install-worker.sh infra/worker/install-worker.sh` says the same; `git ls-files -s` shows 100755. Proven. |
| Only the listed addresses, only at that path | Constants `EXCEPTED_PATH` and `EXCEPTED` in `tools/check_private.py`, compared as whole words. My try: a copy under another name was refused (4 lines); seven changed values appended to the script were each refused: a listed range with another prefix length, with a longer prefix length, with a letter before it, with a decimal after it and with a letter after it, one listed address with its last digit changed, and one with a port. The self-test has the rest. Proven. |
| Other kinds still refused | Appended a home path to the script: refused. The self-test covers email, credential, phone and private list. An email on an example domain passed, which is the check's old harmless rule. Proven. |
| Every mode, installed copy, no exception for branch or commit message | In the self-test (tests for staged, commits, files, pre-push; `seen_to_fail_private_exception.py` is described as 50 broken versions). I ran the self-test only, not that script (about 2 min by the build record). The installed copy is the same tool file, written by `install`. Proven by the tests, with the above limit. |
| List cannot be widened by the file; description says so | The path and values are constants in the tool; the module help text and `tools/README.md` state the exception. Proven. |
| Compliance record: script read whole, no personal details | `runs/AP-66/02-compliance-plan.md` has this statement at plan stage. I grepped the script for emails, host names, keys and home paths and found none. The stage record on the built commit is not there yet (the compliance agent runs beside me). Open until it is. |
| Guide links work, CI green | The guide has no links to the script. The build record says that was on the coordinator's instruction; it names the scripts, which sit beside it. CI: not pushed, so not read. Open. |

## Evidence

- `python3 tools/check_private.py --self-test`: Ran 84 tests in 113.6 s, OK.
- Tried the cases above with `python3 tools/check_private.py files` in the clone. I restored the script with `git checkout` and removed the copy afterwards.
- CI run: none, because the branch is not pushed.

## Findings

- Note: `infra/worker/README.md` does not link the script, but DoD item 7 says "the guide's links". Either the coordinator's instruction should be written into the ticket, or the links added. It does not change behaviour.
- Note: the compliance record for the built commit (the script read whole) and the CI time (condition 7 of the decision, self-test now about 2 min) are still to be read; both need the compliance run and the push.
- Note: `runs/AP-66/04-build.md` names commit `e34598b`; HEAD is a merge of main on top. Not important.

No blocking findings.

## Note by the coordinator, 2026-12-21

The row "Only the listed addresses" quoted the seven tried values. The privacy check refuses addresses in a record, so
they are described in words instead. No finding or verdict was changed.
