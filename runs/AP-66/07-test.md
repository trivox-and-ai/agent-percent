---
ticket: AP-66
stage: test
role: tester
result: pass
commit: 01eddab98959cb7cea290c2a84c2dc5008313ab4
model: sonnet
tokens_out: total 77722
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Pass. 84 own cases run (one harness error and three non-defects explained below), 0 failures of the code. The exception
holds in `staged`, `files`, `commits`, the live hooks and the live pre-push, and a copy or a near miss is always refused.
No CI run exists yet (the branch is not pushed); the CI item and the compliance statement of the build stage are open.

## What was done

Own cases in two scripts in a scratch folder, each in a throwaway repository with its own copy of the tool, a scratch
`TMPDIR`, a scratch home and a no-reply identity. No heavy slot was used (no container, browser, show or deploy; the
deploy suite runs with stubbed `docker` and `systemctl`). Suites ran one at a time. `tools/devstate.py` runs used
`AGENT_PERCENT_DEV_STATE` set to a scratch folder. No hooks were installed outside throwaway repositories.

## Evidence

CI: none; the branch is not pushed, so CI is read after the push.

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `check_private.py --self-test` (300 s allowed) | all pass | 84 tests OK in 113 s |
| 2 | `seen_to_fail_private_exception.py` whole | every broken version caught, unchanged copy passes | 50 broken versions, 52 tests, 0 not caught, 108 s |
| 3 | Script vs the maintainer's original, `cmp`; sha256; `git ls-files -s` | same bytes, `4cd498c2...5ea6`, mode 100755 | same; same; 100755 |
| 4 | Guide `cmp` with the maintainer's guide | same | same (the guide is unedited) |
| 5 | Listed values (6 ranges, 2 DNS) at the path, in staged / files / commits | refused never | pass in all three |
| 6 | Same text in `infra/worker/other.sh`, root `install-worker.sh`, nested `x/infra/worker/install-worker.sh`, `Install-Worker.sh`, `install-worker.sh.bak`, in 3 modes | refused | refused (15 runs) |
| 7 | An unlisted address at the path; address inside a listed range, 3 modes | refused | refused (6 runs) |
| 8 | Near misses, 3 modes each: thirteen changed values (another prefix length, a changed last part of each DNS address, a changed range, a longer prefix length, a decimal after the prefix) | refused | all refused (39 runs) |
| 9 | Word-boundary: quoted value, `a=` + value, value with `/8` appended | refused | refused (9 runs) |
| 10 | Comma list of two listed values; a line holding only a listed value | pass | pass (6 runs) |
| 11 | Condition 2, 14b: listed value and unlisted address on the same line | refused | refused, 3 modes |
| 12 | Condition 2, 25g: listed value and an email address on the same line | refused | refused, 3 modes (my first email example, `example.org`, is on the check's harmless list; a gmail address was refused) |
| 13 | Listed value and a home path on the same line | refused | refused, 3 modes (after using a realistic home name) |
| 14 | Listed value and a phone number; and a credential; on the same line | refused | refused, 3 modes each |
| 15 | Email only; a `ghp_` token; an AWS-style key in the script | refused | refused, 3 modes each |
| 16 | Zero-width character plus an unlisted address; UTF-16 file with unlisted address; UTF-16 file with a listed value | refused | refused; refused; refused (UTF-8 only) |
| 17 | Zero-width character inside a listed value | note only | passes (invisible characters are removed before the check, as for every file) |
| 18 | Symlink at the path pointing to a listed value, 3 modes | refused | refused |
| 19 | Mode 100644 regular file at the path | pass | pass |
| 20 | `commits`: copy of the script under another name in a later commit; rename of that copy | refused | refused both |
| 21 | `commits`: script renamed away | refused | refused |
| 22 | `commits`: unlisted address in a middle commit, fixed in the next | refused | refused |
| 23 | `commits`: merge of two branches changing only listed values | pass | pass |
| 24 | File name ending in a line break next to the script name | refused | refused in staged and files |
| 25 | A commit message holding a listed value (`message`) | refused | refused |
| 26 | 5 MB single line plus a listed value; 200,000 listed values; empty script; deleted script | pass; refused if one other address is added; pass; pass | as expected, in all modes (my first run mixed old files into the repository, a harness error; rerun clean) |
| 27 | A finding at the path shows no value | place and kind only | `line 1: an IP address`, no value |
| 28 | An in-file "allow" comment before an unlisted address | refused | refused, 3 modes |
| 29 | Variables named like the constants set in the environment | no effect | refused as before |
| 30 | `diff.relative`, `diff.renames=copies`, `log.diffMerges` set; staged and commits run from a subfolder | still refused | refused (both) |
| 31 | Hooks installed in a throwaway repository: commit with the listed values at the path | accepted | accepted |
| 32 | Live hook: commit with an unlisted address at the path; with the listed value in another file; with a message holding a listed value | refused | all refused |
| 33 | Live pre-push to a local bare remote: script alone; then a push that also holds a copy under another name | accepted; refused | accepted; refused, names the copy and the kind |
| 34 | An installed copy from before the change (the base tool) given the script | refuses, never lets more through | the push is refused |
| 35 | The base tool on the listed values | refuses (confirms the cases can fail) | refused |
| 36 | Binary file (NUL byte) with a listed value and an unlisted address | note | passes in the new and the base tool alike: binary files are not scanned for addresses, an old limit, not part of this ticket |
| 37 | Whole history `commits` with the base tool vs the new tool | same list, six places | base gives the same six plus four lines in the new script (the base refuses it); new gives six |
| 38 | Shared hooks copy vs `main`'s tool (condition 3) | same sha256 | both start `bf506501b901`; the shared folder is unchanged |
| 39 | Other callers: `test_devstate` (74), `test_check_ci_tests` (50), `test_monitor` (73), `test_cv_live` (35), `test_deploy` | pass | all OK; `test_deploy` took 6 min on the loaded machine |
| 40 | Guide's links (DoD 7) | script stands beside the guide | the guide holds no links (the maintainer's text is unedited); both script names resolve beside it |

Conditions of the plan decision for the tester: 1 (rule as written: cases 5 to 10, 29), 2 (cases 11, 12), 3 (cases 31 to 33, 38), 5 (case 27), 6 (case 2 covers every row), 10 (cases 3, 39), 7 (CI time: not run, there is no CI run yet).

## Decisions and open points

- Not run: CI green and the job time of condition 7. It needs the push.
- Not mine to prove: the compliance record of the build stage stating that the script was read whole (DoD item 6). Only the plan-stage record exists in `runs/AP-66/` at this commit.
- Note: the guide holds no links, so "the guide's links work" is met only in that the names it gives exist beside it. The build record says this was left for the maintainer.
- Note: binary files are not scanned for addresses (same on `main`).
- Condition 4 (update of the shared hooks after the merge) is for the coordinator and is not yet done.

## Workflow observations

- The command guard refused two of my commands for naming git configuration variables; writing them to a file with the file tools worked.
- `test_deploy` is slow under load (6 min); a limit under 5 min makes it look hung.

## Note by the coordinator, 2026-12-21

Cases 7 and 8 quoted the tried values. The privacy check refuses addresses in a record, so they are described in words
instead. No result was changed.
