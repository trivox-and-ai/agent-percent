---
ticket: AP-13
stage: retro
role: supervisor
result: done
model: claude-opus-5-5
tokens_in:
tokens_out: total 60508
started: 2026-12-14
ended: 2026-12-14
---

## Summary

The independent tester paid for itself on its first ticket: it found a hole in the merge gate that the build and the
review had let through. Two weak spots remain: the gate does not notice a changed Definition of Done, and every small
fix costs a full new round of checks.

| Stage | Assessment |
|---|---|
| Build 1 | Good tests, seen to fail first. The record list was matched by the start of a name, and no test tried a name that only looks like a record. |
| Review 1 | Came close: it noted that executable files in record folders pass, but called it a note and did not try file names. Verdict `merge` on code that the test failed. |
| Test 1 | The most useful stage: 65 cases, one real failure, one gap in the test suite found by mutation. Its setup script ran in the real checkout and made a commit there; it reset that and reported it openly. |
| Build 2 | Fixed the cause, not only the reported name, and replaced an instruction that had not held with separate clones. It also carried unrelated answers of the maintainer, which the second round had to read. |
| Review 2 | Confirming. It read the test of the new pattern and ran the suite. |
| Test 2 | 53 new cases, all passed, but the case that had failed was not among them and the mutations were not repeated. Its token count was not filled in. |

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `tools/board.py`, `check_records`: also refuse when the texts of the Definition-of-Done items differ from those in the same ticket at the reviewed or the tested commit. Compare texts only, since ticking is allowed, and find the ticket by key, since its column changes. Add a test to `tools/tests/test_board.py` and see it fail first. | In a throwaway clone of `8108271` I deleted six of the seven items after both checks: `move AP-13 done` moved the ticket, and after a commit `ready AP-13` said it was ready to merge. Merges need no person now, so this gate is the last one. | fix | moved to AP-14 as a Definition-of-Done item: it changes the same gate and agents, and nothing here depends on it |
| 2 | `.claude/agents/tester.md`, step 2, add: "If an earlier test record of this ticket says `fail`, first run its failed cases again and list them in your table." | `03-test.md` failed on row 25 (`STATUS.md.py`). No case in `06-test.md` uses that name, so the passing record does not show that the failure is gone. I ran it on `8108271`: it is refused now. | fix | moved to AP-14 as a Definition-of-Done item: it changes the same gate and agents, and nothing here depends on it |
| 3 | `.claude/skills/finish/SKILL.md`, step 4, add: "Apply together all fixes that change anything but records, then repeat step 2 once. A fix that this ticket's merge does not depend on may instead become a Definition-of-Done item, with its exact text, of the next ticket that changes the same file; its outcome names that ticket." | A one-line wording fix in an agent file makes both records stale. One round cost 105041 tokens here (review 31184, test 73857). Proposals 1, 2 and 4 touch the gate and the agents that AP-14 changes anyway. | fix | moved to AP-14 as a Definition-of-Done item: it changes the same gate and agents, and nothing here depends on it |
| 4 | `.claude/skills/finish/SKILL.md`, step 3: "Start the `supervisor` agent with the key, a clone made as in step 2 and a record path inside it; copy only the record back." In `.claude/agents/supervisor.md`, the description: "Give it the ticket key, its clone and the record path, nothing else", and after the "Never edit" line: "Work only in your clone." | The skill and the agent still say "only the key", which points the supervisor at the real checkout. This retro was given a clone, against the written step. Test 1 showed what happens without one. | fix | moved to AP-14 as a Definition-of-Done item: it changes the same gate and agents, and nothing here depends on it |

## What was done

Read the ticket, all six records, the diff and log of `main..HEAD`, the rules, the three agents, the `finish` skill,
the board tool, the related decisions, the AP-11 retro and the tickets AP-3, AP-12 and AP-14. AP-2 has no retro.

## Evidence

Both checks ran in a throwaway clone of `8108271` with a minimal finished retro:

- A new `STATUS.md.py`: `refused: AP-13: STATUS.md.py changed after 05-review.md`.
- Six of seven Definition-of-Done items deleted: `AP-13 moved: in-review -> done`, then, committed,
  `AP-13 is ready to merge`.

The Definition of Done of AP-13 itself was compared between `2d10d8d` and `8108271`: only the ticks changed.

## Decisions and open points

- If proposal 1 waits for AP-14, the gap stays open until then. The pull request of AP-13 is not affected by it.
- AP-14 has 14 Definition-of-Done items; `docs/workflow.md` splits a ticket above about 12. Consider that before it is
  built, above all if items from this retro are added.
- No deletion is proposed: no rule was found that this ticket showed to be useless.

## Workflow observations

- Known cost: 134776 tokens for two reviews and one test. Both builds and the second test are not counted.
- Missing token counts came back for the third ticket. AP-3 already has the item. The session can still fill in
  `06-test.md` by hand, as the last line of the `finish` skill asks.
- The AP-11 problem of fixes that no reviewer saw did not come back: the tool now refuses it.
