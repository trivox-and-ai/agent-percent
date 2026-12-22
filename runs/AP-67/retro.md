---
ticket: AP-67
stage: retro
role: supervisor
result: done
commit: f6ff435
model: opus
tokens_out: total 79764
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The product passed one round of checks, and the ticket cost 585253 recorded tokens across seven records. The build took
215429 of them, the decider 111054 and the plan 105526. The process fault is a new one. Widening the check made it refuse
a file version that an earlier merge of `main` (4cf0ed5) had brought into the branch, and `commits` reads every version
in the range. The coordinator found a fix by hand: a new branch with the merge left out. The rule that fixes it is still
missing (proposal 2). One problem came back from AP-66: a checker quoted refused values in its record (proposal 1).

| Stage | Assessment |
|---|---|
| Plan (`01`, 105526) | Sound. It lists eleven forms, defines the allowance as a set the registry names (the first eighth, two-colon matches only) and has a broken version for each row. It spotted that the maintainer's earlier answer did not cover the three ranges and asked for a request. Two weak points: two broken versions were described by what they do, not by the text they change, and one pass case (`std::vector`) could not fail under any version. It did not run `commits` with the new pattern, and that is how the merge problem got through. |
| Compliance at the plan (`02`, 29087) | `clear`. It ran `files` and agreed the request was needed. One of its conditions (step 1 could go ahead alone) was too loose, and the decider overruled it. |
| Plan decision (`03`, 111054) | Worth what it cost. It found the address-followed-by-a-colon gap (condition 2). It found that two broken versions were not texts in the code (condition 3) and that `install` writes to the shared hooks folder in a worktree. It kept the loosening for the maintainer. One premise was wrong: it assumed the build ran in a full clone (condition 4). The builder found the mistake and corrected it. |
| Build (`04`, 215429) | Thorough. 59 broken versions, none missed, each also run against version 0. It ran every suite that names a changed file (AP-60 proposal 1 held). It ran the live hook in a throwaway clone. It found and reported two of its own broken versions that were wrong. It found the `commits` failure itself and left the branch rewrite to the session that owns the push, which was the right call. |
| Compliance (`05`, 29106) | `clear`. It read the new `EXCEPTED` values and the rewritten test data in full (condition 5) and matched the request's answer to the maintainer's message. It gave CI as "success" without a run number, as in AP-60 and AP-63. |
| Review (`06`, 33456) | `merge`. It quoted CI run 51108200014 and proved each item by hand in a throwaway repository. It answered every revisit line and passed the merge-order note along. It did not rerun the seen-to-fail script, but the tester did. |
| Test (`07`, 61595) | `pass`, 28 cases. It did condition 6 by its own hand (AP-63 proposal 3 held). When its first 46 inputs did not catch the "ignores the number of colons" version, it added cases until one did. It measured the cost of large inputs. But it quoted six refused inputs in the record, and the coordinator had to rewrite them (proposal 1). |

**What the review caught that the build should have:** nothing of the product. Before the checks, the build's own
`commits` run caught the merge-commit version, which the plan should have caught (proposal 2).

**What it missed:** nothing found in the product. The merge order the build record sets ("AP-67 merges after AP-64 and
AP-52") was accepted as a note, and nobody asked what it costs. AP-52 is in `backlog` with no build date, so waiting for
it holds back a finished guard for an unknown time (proposal 3).

**Done by hand that a script or rule should do:** rebuilding the branch on `main` without the merge (`04`, After the build), and
rewriting the tester's quoted values (`07`, Note by the coordinator).

**Rules ignored or unclear:** the template's line "run `python3 tools/check_private.py files`" before handing a record over.
The plan and the decider skipped it and said the check "reads the private list" (`01` Evidence, `03` Evidence). Compliance
ran it without trouble (`02`, `05`). The privacy hook refuses only a command that *names* the list's folder. The tester
neither ran it nor said why (proposal 1).

Recurring from earlier retros:
- **Refused values quoted in a checker's record** (AP-66 proposal 3, which put the hint in the template): came back in `07`.
  A hint in the template does not reach the tester at the moment it writes (proposal 1).
- **Run the tests that name a changed file** (AP-60 proposal 1): held (`04`, Suites).
- **The tester's own broken versions** (AP-63 proposal 3): held (`07`, cases 4 to 7).
- **The reviewer quotes CI on the checked commit** (AP-69 proposal 3): held. Compliance and the tester again give only
  the conclusion. The rule is clear and earlier retros made no proposal for it, so this one makes none.
- **A failure kept by name** (AP-64 proposal 2): no test failed. One `test_deploy.py` run was cut off by a time cap and is reported
  as such, not as a pass.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/agents/tester.md` and `.claude/agents/reviewer.md`, in the paragraph "Write one file, the record path you were given": add at its end "Before your final message, run `python3 tools/check_private.py files` in your clone. Name every input it refuses by its form, in words, and never quote it." In `docs/templates/run-record.md`, under `## Evidence`, replace "run `python3 tools/check_private.py files`" with "run `python3 tools/check_private.py files` (any agent may run it: the check reads the private list itself, and no hook refuses the command)". | `07`, Note by the coordinator: six inputs rewritten in words. The same note appears in AP-66 `06` and `07`, and AP-66 proposal 3 moved the hint into the template only. `01` Evidence: "the plan writer did not run the check, which reads the private list". `03` Evidence: "was not run here, because it reads the private list". `02` and `05` ran it without trouble. `.claude/hooks/private_data.py` refuses only a command that names the list's folder ("No tool may name the directory"). | fix | accepted: applied on a process branch after this merge, with its own checks. |
| 2 | `.claude/skills/finish/SKILL.md`, after "never merge such a branch into a ticket branch.": add "When the change makes `tools/check_private.py` refuse more, the plan runs `python3 tools/check_private.py commits base..HEAD` with the new check, as it runs `files`. If a merge of `main` in the range brings a version the new check refuses, the branch is rebuilt on `base` under a new name, with its own commits in order and without the merge. It is never force-pushed." | `04` Decisions 1: `commits origin/main..HEAD` exit 1 on line 485 of the page test, which came in with merge 4cf0ed5. `04` After the build: the coordinator replayed the branch as `agent/AP-67-ipv6-shortform` by hand. `04` Workflow observations: "A plan that widens the check should run `commits origin/main..HEAD` with the new pattern before the build". | fix | accepted: applied on a process branch after this merge, with its own checks. |
| 3 | Merge AP-67 without waiting for AP-52. Add a dated comment to the AP-52 ticket: "Its branch holds a merge of `main` from before fec922c, whose page test has the plain link-local example that the privacy check now refuses. Before its next push, rebuild the branch on `main` without that merge, as `finish` says (AP-67 retro, proposal 2)." | `04` After the build: "AP-67 therefore merges after both". AP-64 is merged (707a478). AP-52 sits in `board/backlog/` with no build date. The cost of waiting falls on a finished guard, and the cost of rebuilding falls on the branch that carries the old version. | fix | accepted with a corrected reason: AP-52 is not idle in the backlog but in progress on its branch, waiting for its tester's replays. AP-67 merges first anyway, because it closes a privacy gap now and replaying AP-52's commits onto `main` is cheap (done for this branch). The comment goes on AP-52's ticket on its own branch once its current build step ends. |
| 4 | `.claude/skills/finish/SKILL.md`, the plan paragraph, after "each step that touches a checkout, service or folder other than the ticket's own is marked": add "; `python3 tools/check_private.py install` writes to the hooks folder that `git rev-parse --git-path hooks` names, which in a worktree is the main checkout's, so a step that installs the hooks runs in a throwaway `git clone`". | `03` claims table: "`install` affects only the clone it runs in: **only for a full clone**". `03` Workflow observations: "a trap for every ticket that tries the live hook". `04` Live hook: the build folder was a worktree and the decider "assumed a full clone". The trap is only avoided because each builder checks for it again. | fix | accepted: applied on a process branch after this merge, with its own checks. |

## What was done

Read the ticket, all seven records of `runs/AP-67/` (summaries first, then the bodies), `git log` from `e5feb03` to
`f6ff435`, `.claude/rules/RULES.md`, `.claude/skills/finish/SKILL.md`, `.claude/agents/tester.md`, the paragraph of
`.claude/agents/reviewer.md` that tells it how to write the record, the header and the refusal rules of
`.claude/hooks/private_data.py`, `docs/templates/run-record.md`, the docstring of `tools/check_private.py` and its
`install`, and the AP-52 ticket. Also read the retros of AP-64, AP-60 and AP-63, the last three closed tickets, and AP-66's
proposals for the template hint.

## Evidence

- Branch `agent/AP-67-ipv6-shortform`, head `f6ff435`, detached in this clone. It starts at `e5feb03` and holds no merge
  commit. The checks were run on `6990793`.
- Tokens per record (`tokens_out`): 01 105526, 02 29087, 03 111054, 04 215429, 05 29106, 06 33456, 07 61595; total 585253.
- `git diff e5feb03 707a478 -- services/runner/test_show.py` is empty: the current `main` has not touched the page test
  since the branch was rebuilt. `git merge-tree --write-tree HEAD 707a478` shows one conflict, the rank rename of this
  ticket's board file. `finish` step 1 already covers that case.
- `grep -n "Use no absolute paths" .claude/agents/*.md`: it appears in compliance and tester. Neither file tells the agent to
  run the privacy check on its own record.
- `runs/AP-66/06-review.md` line 47 and `runs/AP-66/07-test.md` line 88: each has a coordinator's note that rewrote quoted
  addresses.
- `tools/check_private.py` line 312: `install` uses `git rev-parse --git-path hooks`.

## Decisions and open points

- The decider's other observation was that a plan table should quote the line each broken version changes. No proposal
  for it. The decider caught both cases in the same pass, the builder's script is already held to exact text, and no extra round
  came of it.
- `commits` mode could skip versions that are already on `main` (`04` option b). No proposal for it. It would narrow what the
  guard reads, so the maintainer would have to decide, and proposal 2 makes it unneeded.
- Condition 7 (run `install` in the main checkout after the merge, with its `cmp`) is still open for the close record.

## Workflow observations

None beyond the proposals.
