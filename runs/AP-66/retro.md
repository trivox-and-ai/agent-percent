---
ticket: AP-66
stage: retro
role: supervisor
result: done
commit:
model: sonnet
tokens_out: total 89567
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Strong work on a guard, in one round of checks, for 628232 recorded tokens; plan and decision are 40 % of them. The
planning found a real old hole: `commits` saw one name for each file version. One step was not followed: the three
checks ran on a commit that was never pushed, so no CI run existed, and no record gives the reason.

| Stage | Assessment |
|---|---|
| Plan (`01`, 143251) | Applied the `finish` skill's plan rules and says so point by point (AP-61 proposal 2). A prototype showed seven cases that would have passed wrongly. Two faults: a count of seven where the history has six, and no case for a second finding on the line of a listed value. |
| Compliance at the plan (`02`, 37251) | `clear`. It read the script whole and accepted the early install in the shared hooks. It gives the length as "about 250 lines"; the file has 312. The checksum matches and the second look says 312, so nothing is open. |
| Plan decision (`03`, 110397) | Earned its cost. It refused to put an unreviewed guard into the hooks all worktrees share, added rows 14b and 25g, and corrected the count. |
| Build (`04`, 178406) | Thorough: 50 broken versions, each with its failing test and reason. That exposed a test (row 30) that refused for the wrong reason. The live hook was seen to refuse the script first. It says openly what differs from the plan and which conditions are open. |
| Compliance (`05`, 45003) | `clear`, with the whole-script statement the ticket asks for. |
| Review (`06`, 36202) | `merge`, with near misses of its own. Two items are marked "Open", though `reviewer.md` allows `merge` only when every item is proven. The missing CI run left no way to prove one of them. |
| Test (`07`, 77722) | `pass`, 40 rows, all of the decider's conditions for the tester named. Condition 7 and the CI item were not run, for want of a CI run. It found that one NUL byte turns the address check off, and that this is old behaviour. |

**What the review caught that the build should have:** nothing in the code. **What it missed:** nothing seen here.

**Unclear:** the plan, its compliance and the decision all had the guide's script names become links. The coordinator
reversed that during the build. The ticket's comment explains it, but was committed only with the check records, so the
reviewer had to raise it as a note.

Recurring from earlier retros:
- **CI before the checks** (AP-33, AP-25 and AP-54 proposals): held in AP-61 and AP-62, not here. Proposals 1 and 2.
- **A record refused by the privacy check**: AP-14 had one, this ticket two. Proposal 3.
- **Plan checked against the `finish` skill** (AP-61 proposal 2): held in the plan and in the decision.
- **The private list is missing**: has an open request, so no proposal.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | This ticket, before the merge: push, wait for CI, and add a dated comment to the ticket's file with the CI run and its conclusion, the time of the `board` job against the 240 s of condition 7, and why the checks ran before the push. Tick Definition-of-Done item 7 only then. Above 240 s the new tests are made cheaper, as condition 7 says, and step 2 is repeated. | `05`: "the branch is not pushed, by design"; `06`: "CI: not pushed, so not read. Open."; `07`: "CI time: not run". `finish` step 1: "No check starts on a commit CI has not passed." `03` condition 7 gives the CI reading to the tester. | fix | applied on this branch: the ticket's comment of 2026-12-21 holds the CI run, the job's time and the reason; item 7 is ticked after it |
| 2 | `.claude/skills/finish/SKILL.md`, step 1, after "No check starts on a commit CI has not passed." add: "One exception: when the change publishes something under an exception to the privacy check, compliance's second look runs before the first push, and only after its `clear` is the branch pushed. Review and test still wait for CI." It lets one check start without CI, so it is the maintainer's. | Step 1 pushes, which publishes, before compliance has looked at the finished change, while `compliance.md` says "What is published once cannot be taken back." The hook cannot help here: `03` ruling 4 says it "cannot see a telling word beside an allowed range". The records do not say that this was the reason for not pushing. | maintainer | maintainer: `admin/requests/2026-12-21-compliance-before-the-first-push.md`; not applied |
| 3 | `docs/templates/run-record.md`, the hint under `## Evidence`: after "a claim without evidence is not a result" add "; before handing the record over, run `python3 tools/check_private.py files` and describe a refused value in words, never quote it". One place reaches every role; no agent file changes. | `06` and `07` each end with a coordinator's note: "The privacy check refuses addresses in a record, so they are described in words instead." The coordinator had to edit two checkers' records by hand. AP-14's retro: the scan "refused a record that quoted a public address". The command also reads files not yet added to Git. | fix | accepted; applied on a process branch after this merge, with that branch's own compliance and review |
| 4 | `tools/check_private.py`, the description's paragraph "What it does not find": after "text inside a picture, an archive or an encoding like base64," add "an IP address or a phone number in a file that holds a NUL byte, an IPv6 address written with only two colons,". Words only. Make it on the process branch, not here, so that this ticket needs no second round. | `07` case 36, repeated for this retro: a text with a private address is refused, and the same text plus one NUL byte passes. `01` "Not stopped" and `02` condition 4 name the IPv6 form. `reviewer.md` and `tester.md` judge a way around a guard by whether "the guard's own file names that limit"; this file names neither. | fix | accepted; applied on the same process branch; the two-colon form itself is AP-67 |

## What was done

Read the ticket; all seven records; `git log base..HEAD` and the changed documents; `RULES.md`; the `finish` skill;
the agent files of compliance, reviewer, tester and pm; the CI workflow; `tools/check_private.py`; the retros of AP-61,
AP-62 and AP-25, and the lines of AP-14's that concern the scan.

## Evidence

- Tokens: 143251 + 37251 + 110397 + 178406 + 45003 + 36202 + 77722 = 628232.
- `git log --merges base..HEAD`: `01eddab` is the merge of `main`, as `finish` step 1 asks, though its subject
  ("in review; tokens ...") does not say so.
- Proposal 4, through `Scan().content` with a made-up private address: refused as text, no finding with a NUL byte added.
- No suite was run: another build shares the machine, and the checks had run them.

## Decisions and open points

- For the `pm`: finding IPv6 addresses with only two colons is a change of the check itself. No open ticket is about it.
- After the merge, condition 4 of the decision (install the check in the main checkout, compare with `cmp`) is still to
  do. It is in `STATUS.md`, so it is not a proposal.
- No deletion is proposed: nothing in these records shows a rule that cost more than it gave.

## Workflow observations

- The self-test takes 99 to 114 s here, and the build, the review and the test each ran it. On two processors, with
  another build running, that is close to the default limit of a tool call.
