---
ticket: AP-42
stage: retro
role: supervisor
result: done
commit:
model: claude-opus-5-5
tokens_out: total 51893
started: 2026-12-16
ended: 2026-12-16
---

## Summary

A clean operation. The live show moved to its own checkout with at most 5 s of downtime and no rollback. All three
items were proven, each with a seen-to-fail. Compliance, review and test agreed in one round. The cost was in the
preparation: about 461000 tokens in all, of which 213000 went to the plan and its decision for a change with no code.
The plan found nine faults in a README that AP-41 had called proven. The decider then had to add conditions so that the
plan could run at all in the agent's shell, where nothing carries over between commands and each command has a time
limit. Three problems came up during the run that no stage had foreseen. The coordinator forbade one planned step after
the decision. A `pgrep -f` matched its own command line. A results check would have passed or failed depending on how
long the show had been up.

| Stage | Assessment |
|---|---|
| Plan (119468) | Thorough and honest. Its "What must not happen" list and its notes on what each command prints made both compliance looks quick. It found F1 to F9 in the README by reading against the real server and corrected them in the plan, not in the file. It was written for one long interactive shell, as if variables and long steps would survive between commands. It did not mark the step that touched the development checkout. |
| Compliance at the plan (30726) | `clear`, proportionate. Its notes were followed: the record was grepped for the name and the home folder, and F6 went to AP-43. |
| Plan decision (93908) | The stage that earned its cost. Conditions 1 and 2 (literal values, detached long steps with an exit-code file) were needed for the plan to work at all. It also made sure AP-43 was on the board before the close. |
| Deploy (111059) | Did what the plan and the decision said, kept a precise record and recorded its own deviations. It proved item 1's refusal from a worktree because the coordinator forbade the pull after the decision, and it said so. It reported the 400-event window and the `pgrep -f` self-match. |
| Compliance (32644) | `clear`. It repeated the scans it could, and it said which check it could not make: the private list is still missing (request open since AP-18). |
| Review (32024) | `merge`. It checked the live state read-only instead of trusting the record, and it found the record's open point already closed. Its `model:` field is empty. |
| Test (41288) | `pass`, 17 cases, against the live service. It ran outside its clone, as a deploy ticket requires, but it also tried `show start` from the development checkout. That is a write against the live port that the guard should refuse, and it was stopped only by the permission check. Case 16 is time-bound and the record says so. |

Recurring from earlier retros: the `pgrep -f`/`pkill -f` trap (AP-18 proposal 4) was fixed only in `tester.md`, and it
came back in the deploy, which no agent file covers. An empty `model:` in a check record was seen in AP-18 (compliance)
and now in the review. The missing private list has its own open request (`admin/requests/2026-12-14-private-list.md`),
so it gets no proposal here. Unrelated work on the branch, raised in five retros up to AP-41, did not come back: the
only merge is from `origin/main`.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, first paragraph, after "...the decider does not approve a plan whose pass rests on one.", add: "A plan that changes a running server is written for the agent's shell: every command stands alone, with values written as literals and nothing carried in variables; a step that can outlast the command timeout runs detached and writes its exit code to a file; processes are found by their pid file, never by `pgrep -f` or `pkill -f`; and each step that touches a checkout, service or folder other than the ticket's own is marked, so that whoever owns it can refuse before the decision." | `03-plan-decision.md` conditions 1 and 2, and its observation: "Plans written for the deploy stage assume one long interactive shell. The agent's tool gives a new shell per command and has a timeout." `04-deploy.md`, Decisions: "The coordinator who started this deploy forbade pulling `main` there", after the plan and the decision. Its observations: `pgrep -f` "matches its own command line ... This happened twice in this run", and "A deploy plan should mark which steps touch other checkouts". The same trap is in AP-18's `14-test.md` and `18-test.md`, where it was fixed for the tester only. | fix | fixed in 95155b9 on branch agent/process-ap42-retro, its own pull request |
| 2 | `.claude/agents/tester.md`, step 3, after "work nowhere else.", add: "When the ticket's items are about a live service, you may also look at that service, its checkout and its files, read-only, and run the tests the ticket names there. Never run a command there that could start, stop or write, not even one that a guard should refuse: prove the refusal in your clone." | `07-test.md`, What was done: "One extra command, `show start` from the development checkout, was refused by the permission check before it ran". The guard's refusal of `start` was already covered by case 12 and AP-41's tests, so the attempt added nothing. If the guard had failed, it would have started a second show against the live lab. The current text ("work nowhere else") cannot be followed on a deploy ticket, and it says nothing about what is allowed there. | fix | fixed in 95155b9 on branch agent/process-ap42-retro, its own pull request |
| 3 | `board/backlog/033-AP-43.md`, fourth DoD item, after "(F3, F7)", add: "; the best of before is checked against the whole `story.jsonl`, not the page's `/story?after=0` window of the last 400 events, so that the check gives the same answer an hour after a start" | `04-deploy.md`, Workflow observations: the check "passed because it ran 4 minutes after the start, but an hour later it would have failed and triggered a rollback the show did not need". `07-test.md` case 16: "it would be empty after an hour of replays, so the check is time-bound". `06-review.md` says this is carried to AP-43, but AP-43's text names only F3 and F7, not the window. | ticket | applied on branch agent/process-ap42-retro once this ticket (which creates AP-43) is on main; small enough to do now, so no new ticket |
| 4 | `.claude/skills/finish/SKILL.md`, the line "When an agent returns, put the token count its task reports into `tokens_out` of its record as `total <n>`", add: "and, when `model:` is empty, the model it ran on" | `06-review.md`: `model:` empty, while its siblings `05-compliance.md` and `07-test.md` name `claude-sonnet-5-5`. AP-18's retro saw the same for a compliance record (round 3). Without it, `docs/token-budget.md`'s model per stage cannot be checked from the records. | fix | fixed in 95155b9 on branch agent/process-ap42-retro, its own pull request |

## What was done

Read the ticket, all seven records under `runs/AP-42/` (summaries first, then the decisions and observations of the
plan, the plan decision and the deploy, and the checks in full), `git log base..HEAD`, `.claude/rules/RULES.md`,
`.claude/skills/finish/SKILL.md`, `.claude/agents/tester.md`, `docs/workflow.md` (stage table), `board/backlog/033-AP-43.md`,
the `blocked_by` handling of `tools/board.py`, and the retros of AP-41 and AP-18. AP-22's retro is not on `main`; only
the commit that applied it (`a12993f`) was read, by its message and file list.

## Evidence

- `git log --oneline base..HEAD`: 8 commits, all AP-42's, plus one merge of `origin/main` (`7e85eb6`). No other ticket's
  work.
- Tokens from the records: plan 119468, compliance at the plan 30726, plan decision 93908, deploy 111059, compliance
  32644, review 32024, test 41288; total 461117.
- `grep -rn "pgrep\|pkill" .claude docs`: only `.claude/agents/tester.md:19`.
- `board/in-review/001-AP-42.md` still says `blocked_by: AP-41`. `tools/board.py` line 139 counts only references that
  still block, and AP-41 is done, so this is harmless and gets no proposal.

## Decisions and open points

- No proposal for F1 (a DoD item that assumed the maintainer at the terminal). It came from moving AP-41's items word
  for word, which the finish skill now does before the build. The plan found it and worked around it.
- No proposal for the cost of the plan. The nine README faults are the AP-41 kind of "written procedure taken as
  proven", which AP-41's proposal 2 already addresses in `reviewer.md`. That change arrived after the README was
  accepted.
- The deploy stage has no agent file and no skill (it is AP-24's). Proposal 1 puts the shell rules in the plan, the one
  place a deploy run is checked before it starts. Once AP-24 builds the deploy command, it can take them over.

## Workflow observations

None beyond the above.
