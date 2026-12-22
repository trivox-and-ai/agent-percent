---
ticket: AP-64
stage: test
role: tester
result: pass
commit: 6e0c337fd51eca5f3a0f0eaa3e5cfbc5d07b5d11
model: sonnet
tokens_out: total 29364
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The change is one wording edit in `.claude/skills/finish/SKILL.md` step 1 (retro proposal 2 of AP-64). It matches the proposal word for word, breaks nothing around it, and the one test file that names the skill passes. No failure. CI on this commit: success (as given by the caller).

## What was done

In a copy of the clone, one command at a time, no container, browser or show. `AGENT_PERCENT_DEV_STATE` pointed to a scratch folder for the devstate tests. There is no earlier failed test record for this change and no plan decision conditions apply to it (it is a retro fix, not a plan).

## Evidence

| # | Case | Expected | Happened |
|---|---|---|---|
| 1 | `git diff base...HEAD --stat` | one file, only SKILL.md | 1 file, 4 insertions, 3 deletions |
| 2 | Word diff of the edit | only the two proposed sentences added; the rest only re-wrapped | added ", even one that passes on a second run." and "Keep each failed test's name and message in the build record, not only the summary line."; nothing else changed in words |
| 3 | The added phrase searched in the flattened text, at HEAD and at `base` (the seen-to-fail pair) | found at HEAD, absent at `base` | count 1 at HEAD, 0 at `base` |
| 4 | Reverse patch applies cleanly | the change is self-contained | `git apply --check -R` ok |
| 5 | `git grep -l -F SKILL.md -- '*test_*.py'` | tests naming the file | `tools/tests/test_devstate.py` only |
| 6 | `python3 -B tools/tests/test_devstate.py` (incl. the Documents test that reads the skill's text) | all pass | 74 tests, OK, 23 s |
| 7 | `python3 tools/board.py validate` | valid | board is valid: 71 tickets |
| 8 | `check_private.py commits base..HEAD` | no finding | no finding (warning only: the private list is empty, already tracked in an admin request) |
| 9 | Other places that state the rule (`git grep` of "before the push", "summary line", "second run" in `.claude`, `docs`) | no contradiction | none contradict; only the skill carries the rule |
| 10 | Very long lines, odd characters in the new text | none | no new line over 120 characters in the edited paragraph; plain ASCII |

## Decisions and open points

- By reading: the instruction now closes the reading that a failure that passes on rerun is no failure, and names what the build record must keep. No test checks this wording; case 3 is the only mechanical proof it is present.
- Note: the instruction does not name which record (`15-build.md`) beyond "the build record"; adequate.

## Workflow observations

No test pins the new sentence, so a later rewording could drop it unseen; a small test like the Documents one could cover it. Not a failure.
