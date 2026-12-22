---
ticket: AP-52
stage: plan
role: developer
result: done
commit:
model: opus
tokens_out:
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The live read of condition 15 found **no attempt with `left` 99999** since AP-55's deploy: 2 attempts, both with two
keys, both with a measured `left` (up to 49999) and both `better`. Nothing goes to AP-55's decider on that account.
This addendum adopts conditions 1 to 22 of `05-plan-decision.md` as written, with one departure in how the read was
made (below), which goes back to the decider.

## What was done

Read: `.claude/rules/RULES.md`, `CLAUDE.md`, the ticket with its comments, `01-plan.md` to `05-plan-decision.md`, and
**`.claude/skills/finish/SKILL.md`** (its first paragraph, the one the plan stage answers to). In
`services/runner/lab/lab.py`, the lines that write an `attempt` event (`Lab.tell`, and the facts at lines 182 to 206),
to know the fields to count.

### The live read (condition 15), marked: reads another checkout

- **File read:** only `~/show/agent-percent/services/runner/results/story.jsonl`, the public show's story. Opened with
  `O_RDONLY | O_NOFOLLOW`, read only when a regular file. Nothing in that checkout was written, and no other file of
  it was read. No container, browser or show was started; no live service was touched.
- **Counted:** events with `kind` `attempt`, `at` at or after 1797936177 (2026-12-22T10:42:57Z), and `withdrawn` not
  true. Keys held is the length of `reached`; "finished" is an attempt with a `time`. Bands of `left`: up to 49999,
  50000 to 99998, 99999.
- **Made at** 2026-12-22T14:53Z. The latest counted attempt was at 1797950622.96 (2026-12-22T14:43:42Z).

Output, counts only:

```
attempts since 1797936177 : 2
unreadable lines (whole file): 0
keys 2, left <=49999: 2
better true: 2
ids with left 99999: []
```

| Keys held | `left` up to 49999 | 50000 to 99998 | 99999 |
|---|---|---|---|
| 0 | 0 | 0 | 0 |
| 1 | 0 | 0 | 0 |
| 2 | 2 | 0 | 0 |
| finished | 0 | 0 | 0 |

`better` true: 2 of 2. Attempts with `left` 99999: none, so no `id` to give.

**Reading.** The merged measure (AP-55) gives a way under `USED` past the red door on both live attempts, and both
were judged better. The wall of 79 attempts scored the same is gone in the live results. Two attempts are too few to
say whether the agent still gets stuck at a new place; that is what this ticket's rule detects, and condition 14's
first live run after the deploy is where it shows.

## Points of the addendum

1. **Conditions 1 to 22 of `05-plan-decision.md` are adopted as written.** They replace the plan's text wherever the
   two differ. In particular:
   - the re-fly mode is renamed `again` (condition 4);
   - `around` asks with `lab.USED` first and every group only when that gives no way (condition 16);
   - "further along" is the judge's order `[keys, -left]` (condition 17);
   - `run` is a whole number, not a start time (condition 20; this replaces the plan's part D "the time of its run's
     `start`");
   - the stand-in model answers only `--json-schema` calls and counts them (condition 10);
   - the broken versions are applied by a committed script with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`
     (condition 19);
   - the README gives the reason for the list of known deaths (condition 21);
   - the page line is written with `textContent`, and its checks fail without `node` (condition 22).
2. **Part A stays out of the diff** (condition 2). The read gives no reason to change `judge`, `USED`, `CLOSED`,
   `NO_WAY`, `look`, `ways.py` or `seen_to_fail_judge.py`.
3. **The finish skill is read**, as `docs/workflow.md` stage 6 asks. Its first paragraph is answered point by point in
   05's table "The plan against the first paragraph of the finish skill"; this addendum adds nothing to that table.
4. **Departure, for the decider.** Condition 15 names the command
   `python3 services/runner/replay_fixture.py live ...`, the committed script of condition 13. That script does not
   exist before the build, and the coordinator ordered the read before any code. The read above was made with a short
   script of the developer's own in a scratch folder outside the repository, run with `python3 -I -B`, not kept, and
   doing what condition 15 says: the same file, read-only, no link followed, counts only. The reviewer therefore
   cannot check that script by reading it as condition 15 expects. Proposal: the build's `live` mode of
   `replay_fixture.py` is written as condition 13 says, and its first run against the show's story (marked "reads
   another checkout") is quoted in the build record next to these counts. The decider rules whether that is enough or
   the read is repeated first.
5. **Next:** compliance's light look at this addendum in `07-compliance-plan.md` (condition 18), then the decider's
   ruling on point 4, then `board.py move in-progress` and the build in the heavy slot when it is free.

## Evidence

- The script's output, quoted above, from one run with `python3 -I -B` on the file named, at 2026-12-22T14:53Z.
- `date -u -d @1797950622 +%FT%TZ` gives 2026-12-22T14:43:42Z.
- Attempt fields: `services/runner/lab/lab.py` lines 182 to 206 (`reached`, `left`, `better`, `time`, `withdrawn`) and
  `Lab.tell` at line 89 (`at`, `kind`).
- `python3 tools/check_private.py files` before the commit: exit 0, nothing refused. It warned that the private list is missing in this clone, so names were not checked; this record names no person.

## Decisions and open points

- No attempt with `left` 99999: nothing for AP-55's decider (condition 15).
- Open: the decider's ruling on point 4 (how the read was made).

## Workflow observations

- Condition 15 named a script that only the build creates, while ordering the read before any code. A condition
  that orders a step before the build should name a command that exists before the build, or say that a throwaway
  script is allowed and how the reviewer checks it.
