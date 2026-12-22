---
ticket: AP-52
stage: plan-decision
role: decider
result: approved-with-conditions
commit: db2df0f877db9f5057fe45480e1235d51bf7f0d0
model: opus
tokens_out: total 70143
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The addendum `06-plan.md` is approved. Its read of the live results meets the purpose of condition 15: it found no
attempt with `left` 99999 since AP-55's deploy, so nothing goes to AP-55's decider and the build may start. Condition 15
is amended (below): the build's committed `live` mode repeats the read once, and the build stops if that run finds an
attempt with `left` 99999. Conditions 1 to 14 and 16 to 22 of `05-plan-decision.md` stand as written.

## What was done

Read on the commit above:

- `.claude/rules/RULES.md`, `CLAUDE.md` and **`.claude/skills/finish/SKILL.md`** (the first paragraph again, for the
  commands set below);
- the ticket, `05-plan-decision.md`, `06-plan.md` and `07-compliance-plan.md`;
- `docs/templates/run-record.md`, and the hooks in `.claude/hooks/` for the paths and commands they govern.

`git diff --stat 5c9d27b HEAD` shows only the three run records 05, 06 and 07. Nothing in the code, the hooks, the agents
or the finish skill changed since 05 was written. Its table "The plan against the first paragraph of the finish skill"
and its check of the commands still hold.

I did not read the live results, started nothing, built nothing and called no outside service.

## Ruling on the addendum

| Point of `06-plan.md` | Ruling |
|---|---|
| 1. Conditions 1 to 22 adopted as written, part D's `run` replaced by condition 20 | Accepted. The adoption is complete. Part D's change is the one condition 20 asks for, not a departure |
| 2. Part A stays out of the diff | Accepted. The read gives no reason to touch the measure (condition 2) |
| 3. The finish skill named as read | Accepted. It meets condition 18 and `docs/workflow.md` stage 6 |
| 4. The read made with a scratch script | Accepted as the gate for the build, with condition 15 amended for the record (below) |
| 5. Next steps | Accepted. Compliance's light look is in (`07`, clear), so `board.py move in-progress` may follow this record |

### Does the read as done meet condition 15?

**As the gate, yes. As the evidence, not yet.**

Condition 15 has two jobs.

- **A gate:** do not build on a measure that leaves attempts with no way. The read does that job. It read the right
  file, the right way (`O_RDONLY | O_NOFOLLOW`, regular files only, nothing written), over the right window (`at` at or
  after 1797936177, `withdrawn` not true), and printed counts only. Compliance found nothing private in the output
  (`07`). The result, no attempt with `left` 99999, is the one that lets the build start. Holding the build back to make
  the same read with a script that only the build creates would block the line for no gain. That order was my error in
  05, and the addendum's workflow observation is right.
- **A record that someone else can check:** condition 15 told the reviewer to check by reading that the script reads only
  that file, in that way. A script that was not kept cannot be checked. That part is met only when the committed script
  has made the same read. Hence the amendment.

The read proves no Definition-of-Done item, so a scratch script is enough for the gate, as long as the committed run
confirms it.

### What about the attempts after the read?

The read covers attempts up to 2026-12-22T14:43:42Z. The live agent keeps running, so later attempts may show `left`
99999. The amended condition covers this: the committed run counts the whole window again, up to the time it runs.

## Conditions

Conditions 1 to 14 and 16 to 22 of `05-plan-decision.md` stand as written. This record replaces condition 15 only.

**15. (amended) The live read: a gate before the build, then a record by the committed script.**

- **The gate is met** by the read in `06-plan.md`: two attempts since 1797936177, both with two keys, both with `left`
  up to 49999, both `better`, none with `left` 99999. The build may start once `board.py move in-progress` accepts the
  move.
- **The repeat.** `services/runner/replay_fixture.py` gets a `live` mode, as conditions 13 and 15 of 05 describe:
  - It reads only the file it is given, opened read-only, without following a link, and only when it is a regular file.
  - It counts events with `kind` `attempt`, `at` at or after 1797936177 and `withdrawn` not true.
  - It prints counts only: the number of attempts, their count by keys held (0, 1, 2, finished) and `left` band (up to
    49999, 50000 to 99998, 99999), how many had `better` true, the `id` of each attempt with `left` 99999, and the `at`
    of the latest attempt it counted.
  - Once its bad-shape tests (condition 13) pass, and before the first replay run in the heavy slot, the **developer**
    runs it once, alone, from the developer's clone:
    `python3 -B services/runner/replay_fixture.py live ~/show/agent-percent/services/runner/results/story.jsonl`
  - The build record marks this step "reads another checkout". It quotes the output next to the counts of `06-plan.md`.
- **Its result:**
  - If an `id` with `left` 99999 is printed, the build stops before the replay. That case goes to AP-55's decider, as
    05 says, and the build waits for the ruling.
  - Fewer than 2 attempts, or one of the two attempts in `06-plan.md` counted in another band, is a disagreement with
    the scratch read. The build record explains it, or the build comes back to me before the replay.
  - More attempts than 2, all outside the band 99999, need no ruling. The record states the count and the latest `at`.
- **Who checks it:**
  - The reviewer checks by reading the `live` mode, as 05 says: it reads only the file it is given, in that way, and
    prints only counts and ids. The reviewer also checks that the build record quotes the output with the mark.
  - Neither the reviewer nor the tester runs it against the show's checkout. The tester runs only the bad-shape tests of
    condition 13 in its own clone.
  - Compliance checks the quoted output at the second look, as `07` says.

The command gives the show's checkout as `~/show/...`, as 05 did. An absolute path is a home-directory path, which
`tools/check_private.py` refuses in a public record; the shell expands `~` before the script sees it. It is checked below.

## Commands checked against the hooks and the agents' rules

| Command (who runs it) | `.claude/hooks/` | Agent's rules |
|---|---|---|
| Condition 15's `python3 -B services/runner/replay_fixture.py live ~/show/agent-percent/services/runner/results/story.jsonl` (developer) | `usage_guard.py`: names neither switch variable. `private_data.py`: not `gh`, and names neither the private list nor the token file. `show_checkout.py`: governs Edit, Write and NotebookEdit only, and this is a read by a script that writes nothing. `merge_email.py`: not a merge | The developer has no agent file. The finish skill asks that a step touching another checkout is marked, and it is. It runs alone, not chained (`RULES.md` §5) |
| Reviewer: reading `replay_fixture.py` | none applies | `reviewer.md`: reading in its own clone |
| Tester: the bad-shape tests of condition 13 | none applies | `tester.md`: its own clone, light |

The other commands of 05 are unchanged and were checked there. The hooks have not changed since.

## Heavy slot

As in 05:

- **Heavy:** only the replay runs. These are the builder's selection runs (condition 8), its two runs on the change
  (condition 9), the tester's two runs and its broken run (condition 11), and the reviewer's, if it repeats one. Each
  holds the slot from `show start` until the container check after `show stop`.
- **Light:** everything else, including the repeat of condition 15. It is a file read, run before the first replay. It
  needs no slot and may run beside other work.

## What would make me revisit

Every point of 05's list stands. Whoever sees one of these brings it back before the build goes on. The reviewer treats
one that came true without a later ruling as blocking:

- The committed `live` run prints an `id` with `left` 99999. This goes to AP-55's decider first, then to me if the
  measure changes.
- The committed run disagrees with the scratch read on the two attempts of `06-plan.md`, and the build record cannot
  explain why.
- The `live` mode needs to read more than the one file, or to print anything but counts, ids and the latest `at`.
- After condition 8's selection, fewer than 5 stand-in answers stay at the wall.
- The broken replay (rotation off) cannot be made to fail.
- The lab image is not in the cache, or the usage guard stops the replay twice in a row.
- The two replay runs of condition 9 differ.
- The build needs to change a file that condition 2 keeps out.
- The first live run after the deploy shows a stuck spell in which no mode changed, or tokens above 561,484
  (condition 14). This goes to the `pm` first.

## Evidence

- `git log --oneline` on the clone: db2df0f (compliance clears the addendum), a9bc4cf (the addendum), 30a9d2c (05).
- `git diff --stat 5c9d27b HEAD`: three files, all in `runs/AP-52/` (05, 06, 07). No code, hook, agent or skill file.
- `06-plan.md`: the read's output and its method (`O_RDONLY | O_NOFOLLOW`, regular file only, `python3 -I -B`, counts
  only, made at 2026-12-22T14:53Z).
- `07-compliance-plan.md`: `result: clear`, no objection to point 4, and a second-look check of the committed `live` run.
- `.claude/hooks/show_checkout.py` lines 2 to 6: it governs Edit, Write and NotebookEdit on the show's checkout, not
  reads.
- `python3 tools/check_private.py files` in the clone, after writing: exit 0, nothing refused. A first run refused two
  lines that named the show's checkout by an absolute home path; they now use `~`. It warned that the private list is
  missing in this clone, so names were not checked; this record names no person.

## Decisions and open points

- Point 4 of the addendum is accepted as the gate. Condition 15 is amended so that the committed script repeats the read
  and is quoted beside it.
- Open: none for the decider. The build may start after `board.py move in-progress`.

## Workflow observations

- A condition that orders a step before the build must name a command that exists before the build. If it does not, it
  must say how a throwaway script is checked. 05's condition 15 did neither. When a decider sets a pre-build step, it
  should check that every command named in it exists on the decision's commit.
