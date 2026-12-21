---
ticket: AP-68
stage: retro
role: supervisor
result: done
commit:
model: sonnet
tokens_out: total 94028
started: 2026-12-21
ended: 2026-12-21
---

## Summary

A sound fix in one round of checks, for 801657 recorded tokens: planning 42 %, build 33 %, checks 25 %. The plan
reproduced the server's state first and so avoided a fix that would have passed its tests and failed live. The weak spot
is the review: it did not answer the one question the build left for it, and its own attempts were few. Nothing here
holds the merge; all four proposals are small and fit a process branch after it.

| Stage | Assessment |
|---|---|
| Plan (`01`, 167292) | The best stage of the ticket. It found that the old script writes the files and leaves the timer off, so "enable what was just written" fails here. It missed that `fetch-depth: 0` in `ci.yml` conflicts with `tools/check_ci_tests.py`. |
| Compliance at the plan (`02`, 31561) | `clear`, with three notes that the second look checked one by one. |
| Plan decision (`03`, 140162) | Earned its cost. It cut the masked-unit part and one state field, and found two gaps (a hold or an unreachable repository hid a failed repair; a caught error could lose the reload). It read `ci.yml` and also missed the conflict above. |
| Build (`04`, 264010) | Thorough: the bug reproduced first, 31 new broken versions, each condition answered. It met the CI conflict without weakening either side. It says openly that 96 older broken versions were not run. |
| Compliance (`05`, 33644) | `clear`; quotes the CI run. |
| Review (`06`, 36425) | `merge`; quotes the CI run. It ran the new class and saw the old script fail. For item 2 it relied on the builder's list of broken versions. Beyond the old script, its step 3 is reading. It does not mention the build's open point "For the reviewer to weigh". |
| Test (`07`, 128563) | `pass`, and the strongest check: its own walk on real history from the live server's state of the day, with controls, and all 177 broken versions. It names conditions 10 to 12. It ran two parts of the broken versions at once, though `tester.md` says one suite at a time; no part hit a time limit. |

**What the review caught that the build should have:** nothing. **What it missed:** the build's open point (a commit on
the failed list that a person deploys by hand gets no units, and the run does not say so). The README states the rule and
the automatic path never meets it, so it does not hold the merge. Proposal 1.

Recurring from earlier retros:
- **CI before the checks** (missed in AP-66): held. All three records quote run 50843359023.
- **The plan checked against the `finish` skill** (AP-61 proposal 2): held in the plan and in the decision.
- **The decider's conditions named by the tester** (AP-53): held.
- **The private-data hook and here-documents**: met again by the build and the test. The file tools took the text, as the
  hook says. The cost is small, so there is no proposal.
- **The private list is missing**: has an open request, so there is no proposal.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/agents/reviewer.md`, step 1: replace "then the build record's summary in `runs/<KEY>/`." with "then the build record's summary and its "Decisions and open points" in `runs/<KEY>/`; your record answers each point left to the reviewer." | `04`, Decisions and open points: "For the reviewer to weigh; it was not changed here." `06` never mentions it. Step 1 sends the reviewer to the summary only, so the question had no sure way to reach it. | fix | accepted; on the process branch after this merge |
| 2 | `infra/prod-server/deploy`, `NOTHING`: add `"infra/worker/"` after `"infra/monitor/"`. Beside the "unlisted" check in `test_deploy.py`, add a case that a file under `infra/worker/` restarts nothing, with a broken version that removes the entry. Unlisted paths still restart the show. | `07`: the restart at 16:04 "come[s] from `infra/worker/install-worker.sh`". Repeated here: `changed("1d985de", "8ba4d62")` gives group `show`, and `nothing` with the entry added. That script is for worker PCs; `services/` does not name the folder. The open tickets AP-64 and AP-67 concern the same folder. | fix | accepted; same process branch, with the test and its broken version, checked by compliance, review and test there |
| 3 | `infra/prod-server/seen_to_fail_deploy.py`: accept `--part <i>/<n>`, which runs `MUTATIONS[i-1::n]`, refuses a part outside 1 to n, and prints the part in its last line. Name it in the "Run:" text. | `07`: "The slice runner needed a wrapper because `seen_to_fail_deploy.py` takes name fragments only." The build ran 51 of the versions and left 96. AP-36 has to decide how CI runs these scripts and can use the same option. | fix | accepted; same process branch |
| 4 | `STATUS.md` line 49: replace "`deploy` takes about 9 of its 12 minutes" with "`deploy` takes about 4.5 of its 12 minutes (2026-12-21)", and add a dated comment with the same figure to AP-12, whose comment of 2026-12-17 says 9. | Run 50843359023, job `deploy`: 16:14:03 to 16:18:26, 4 min 23 s with this change. The last four runs on `main` took 3 min 17 s to 3 min 27 s. `04` left the new time open "until CI runs it", and no later record gives it. | fix | accepted; same process branch |

## What was done

Read the ticket; all seven records; `git log base..HEAD`; the parts of `deploy`, its tests and
`seen_to_fail_deploy.py` that the proposals touch; `RULES.md`; the `finish` skill; `reviewer.md` and `tester.md`; AP-12,
the pm record that filed the ticket, and the retros of AP-61, AP-62 and AP-66.

## Evidence

- Tokens: 167292 + 31561 + 140162 + 264010 + 33644 + 36425 + 128563 = 801657. The pm record that filed the ticket
  (156611) is not counted, because it re-ranked the whole board.
- Proposal 2, with the branch's `deploy` loaded as a module in the clone: `changed("1d985de", "8ba4d62")` is
  `('show', False, False)`; with the entry added it is `('nothing', False, False)`. `changed("3ab2901", "HEAD")` is
  `('nothing', False, False)`, so this merge should restart nothing.
- Proposal 4: `gh run view <run> --json jobs`, start and end of the job `deploy`, for the run above and the last four
  on `main`.
- No suite was run: the retro does not hold the heavy slot.

## Decisions and open points

- Proposals 2 and 3 change code, so on this branch they would need a new round of checks and would delay the repair of
  the live board. They fit one process branch with 1 and 4, as AP-66's retro fixes did.
- After the merge, condition 9 of the decision is still to do: the finish record states the heavy slot, any pause and
  the last deploy result, with the time. AP-63 proves the live effect.
- No proposal for the missed CI conflict: `check_ci_tests.py` stopped it in the build, and one case does not pay for
  another line in the `finish` skill.
- No deletion is proposed: nothing in these records shows a rule that cost more than it gave.

## Workflow observations

- A condition that names a fixed start commit ages when `main` moves. Condition 11 (compare with the live server on the
  day) caught that here, and it is a good pattern for later deploy tickets.
