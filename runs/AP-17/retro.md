---
ticket: AP-17
stage: retro
role: supervisor
result: done
model: claude-opus-5-5
tokens_in:
tokens_out: total 59765
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Two rounds were enough, and the rule of the last retro (a way around a guard is a failure) worked at once: the first
test failed on one. One hole is still open and no stage saw it: when the question for the usage hangs and several
calls wait for it, the later ones outlast the hook's timeout, which by the guard's own comment denies nothing.

| Stage | Assessment |
|---|---|
| Build 1 | Good: usage was measured before the design was chosen, the denials were seen to fail, and a live stop is shown. It missed the switches an agent can set and the cost log, and tested parallel calls only with a quick answer. It also carried a decision on another ticket and a new ranking. |
| Review 1 | `merge` on code that the test failed, as in AP-13. It named the variable that marks the question but did not try to set it, and took a one-off figure in the build record as "its cost is recorded". It did name the unrelated files, as the new instruction asks. |
| Test 1 | The most useful stage: 43 cases, one real failure, and the missing cost log. It ran a hanging question (case 20) and five calls at once (case 31), but never both together. |
| Build 2 | Small and complete: two changes, new tests seen to fail first, nothing unrelated. |
| Review 2 | Good probes of its own. It saw that a switch name split by quotes is let through and called it harmless for the session; the danger is the session such a command starts. |
| Test 2 | Ran the failed case first, as now instructed. It took the split name for the limit "hidden in a script", which is not what the guard's file says literally. |

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/hooks/usage_guard.py`, `current()`: do not wait for the lock without end. Try `LOCK_EX \| LOCK_NB` in a short loop and raise `TimeoutError` after 40 seconds, so that waiting (40) and asking (40) stay below the 90 seconds in `settings.json`. Add a test to `tools/tests/test_usage_guard.py` with a hanging `claude` and four calls at once, with shortened times, and see it fail first. | Run for this retro with a stand-in `claude` that sleeps: of four calls at once, two were denied after 40 and 80 seconds and two had no answer after 90. The file itself says "a hook that times out denies nothing". The fourth Definition-of-Done item promises a denial here. | fix | applied, with the test |
| 2 | `.claude/agents/tester.md`, end of step 2, add: "For a guard or gate, also set every variable and file it trusts as an agent could, and combine a slow or failing helper with parallel calls." `.claude/agents/reviewer.md`, end of step 3, add: "For a guard or gate, set every variable and file it trusts as an agent could." | `02-review.md` item 6 accepts the marker variable without trying it; `03-test.md` case 41 failed on it. Cases 20 and 31 of `03-test.md` each pass alone, and together they are proposal 1. | fix | applied |
| 3 | `.claude/hooks/usage_guard.py`, docstring: replace "or by hiding a switch in a script" with "or by hiding a switch from the check, in a script or by splitting its name". | `05-review.md` (name split by quotes: rc=0) and `06-test.md` case 11 (split by a variable) both got past the check. Both records rest on a limit that the file names only for scripts. | fix | applied |
| 4 | `.claude/skills/finish/SKILL.md`, step 2: replace "A fix commit holds only the fix and the records of this ticket." with "Every commit on the branch, the first build included, holds only this ticket's work and records; other decisions and rankings go on their own branch." | `dce581f` carries the operational-agent decision, the AP-5 milestone and a new ranking; both reviews list them as needed by no item. Unrelated work was also noted in the retros of AP-13 and AP-15. The present sentence covers only fix commits, and `e604cad` kept to it. | fix | applied; tickets and decisions that travel along get a commit of their own |

## What was done

Read the ticket, its six records, the evidence, the log of `base..HEAD`, the hook with its tests and settings, the
rules, the reviewer and tester agents, the `finish` skill, the gate in `tools/board.py`, the open tickets of the
workflow, and the retros of AP-11, AP-13 and AP-15.

## Evidence

Four copies of the hook started at once, with an empty cache folder of their own, a stand-in `claude` that only sleeps,
and a limit of 90 seconds for each call, as in `settings.json`:

    2 exit 2 40 s Paused: the plan usage cannot be read (TimeoutExpired). Stop here and
    1 exit 2 80 s Paused: the plan usage cannot be read (TimeoutExpired). Stop here and
    3 no answer within 90 s (timeout of the hook in settings.json)
    4 no answer within 90 s (timeout of the hook in settings.json)

## Decisions and open points

- That Claude Code lets a call through when its hook times out is taken from the guard's own comment. It was not
  tried here, because no real session may be started for a retro.
- Proposals 1 to 4 change code or agent files, so applied together they cost one more review and test. Proposal 1 is
  worth that round by itself.
- No ticket and no maintainer request is proposed. No deletion either: no rule was shown to be useless here.

## Workflow observations

- Known cost: 108123 tokens, for review 1 and both tests. Review 2 and both builds are not counted. The session
  can still fill in `05-review.md`; AP-3 has the item for the tool.
- Came back: a first review that merges what the test fails (AP-13), a hole explained as harmless (AP-15), and
  unrelated work on the branch (AP-13, AP-15).
- Did not come back: lost records, and a tester that reads the reviews or leaves out the case that had failed.
