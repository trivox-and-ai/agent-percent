---
ticket: AP-52
stage: retro
role: supervisor
result: done
commit: c0de6a4b82810968250f40cbc4ea35f87f663f93
model: opus
tokens_out: total 59841
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The product is sound: one round of compliance and test, two rounds of review. The process cost 1,728,420 recorded
tokens (06 has none): build 799,066 (46 %), the decider's four records 491,369 (28 %), plan and pm 212,713, checks 225,571.
Three faults: a review that the finish skill says must wait for the test ran beside it and could only say `change`; the builder's
replay clones left about 830 MB of films and filled the user's disk quota; two of the builder's four replay starts were
lost because the usage guard's probe asked the stand-in model instead of the real one.

| Stage | Assessment |
|---|---|
| Plan (`01`, 130620) | Strong diagnosis: the flat measure (`[2, -99999]` for 79 ideas) was found from the code and the records, and it priced the run (about 500k tokens per `think 15`). |
| Compliance at the plan (`02`, `07`) | `clear` twice, cheap (about 29k each). The fixture conditions held through the build. |
| Plan decisions (`03`, `05`, `08`) | `03` earned its cost: it split part A out as AP-55, merged first, the cheapest fix. `05` (168072) was a full recheck after five days of merges. That was necessary but expensive. Its condition 15 named a script that only the build would create (`06`, `08` observations). |
| Product review (`04`, 82093, shared) | Filed AP-55 word for word in two commands. |
| Build (`09`, `11`, 799066) | Thorough: 45, then 67 broken versions, a committed fixture and a stand-in. Of four replay starts, one gave a full run: two were stopped by the guard and one film was refused (`09`, run table). Its replay clones were not cleaned up (coordinator: about 830 MB, "Disk quota exceeded"). The film refusal of on4 was never explained. A full disk fits, but the records cannot show it. |
| Decision on the build (`10`, 152438) | Correct ruling to give condition 9 to the tester, and it found a real crash in `report`. Its `result: changes` is not one of the decider values in the template. |
| Compliance (`12`, 31291) | `clear`. It gives CI only as "success", without the run (as in AP-67). |
| Review (`13`, 37615) | `change`, correctly under `reviewer.md`, but avoidable. It ran beside the tester without the slot. `finish` step 2 says "When the build held the heavy slot ... the reviewer starts only after the test record is in and holds the slot then". The coordinator's view that the skill does not say which checker proves such an item is not borne out by the text. The rule was there and was not followed. |
| Test (`14`, 90407) | The strongest check: three equal replays, the broken replay, 352 tests, no guard stop (a tool call every 4 minutes). It deleted its own scratch files. |
| Review (`15`, 36921) | `merge`, based on the tester's runs and the code's unchanged diff. It is right, and it should have been the only review. |

**What the review caught that the build should have:** nothing in the product. Its one block, DoD 5, came from starting
it too early.

**What it missed:** nothing found.

**Done by hand:** removing the builder's film folders (coordinator). Replaying the branch onto `main` without the merge
followed AP-67 proposal 2, now in `finish`. It worked as written. Removing the deploy suite's two leftover test units
(`11`, After the build) belongs to AP-74.

**Recurring from earlier retros:**
- **Rebuild a branch when a merge brings a version the wider check refuses** (AP-67 proposal 2): held.
- **The reviewer quotes the CI run** (AP-69 proposal 3): held in `13` (run 51127260020). Compliance and the tester give
  only the conclusion again; as in AP-67, no proposal.
- **A proof that only the builder made** (AP-55 proposal 2): the decider gave it to the tester (`10`). The review still
  ran before the tester (proposal 1).
- **The decider checks the commands it sets** (AP-69 proposal 2): checked against hooks and agent rules. It did not
  check that the command exists yet (proposal 3).

**Outside this ticket:** the live page's agent had not thought since 2026-12-17 because no bounded thinking runs were
started after the maintainer's pauses. This delayed the first live use of the change. None of this ticket's records
covers it, so there is no proposal here.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, step 2: after "the reviewer starts only after the test record is in and holds the slot then" add "; its prompt names the test record's path. A review started before that record is in does not count and is not run again with a new agent of the same kind; start it once, after the test." | `13` and `14` checked the same commit, 10ef1e6. `13` Evidence: "The tester's two runs are still to come". Its only blocking finding was "It needs the heavy slot, so I could not run it". The build held the slot (`09`, runs on1 to on4), so the existing rule applied. `15` repeated the review once the test was in: 36921 more tokens and one more round. | fix | applied in 6219146 (finish step 2) |
| 2 | `services/runner/README.md`, end of the test-show paragraph (line 67 onward): add "A test show's films stay in its checkout's `services/runner/results/`, and `show forget` only renames that folder. Whoever ran the test show deletes that folder and every `results-*` beside it once its record has the counts, and the record says so. A clone made only for the run is deleted whole." | Coordinator: about 830 MB of film folders from the builder's replay clones hit "Disk quota exceeded" until removed by hand. `09` used a fresh clone per start, five runs. The `show` script keeps complete films on `stop` (line 85) and `forget` only renames (`mv "$results" "$results-…"`). `14` deleted its own files, so the tester already does this. The builder had no such rule. | fix | applied in a5264ef (`services/runner/README.md`) |
| 3 | `.claude/skills/finish/SKILL.md`, the plan paragraph: after "and against the rules of the agent it gives the command to (`.claude/agents/<role>.md`)" add ", and that each command exists on the decision's commit; a step ordered before the build names a command that exists then, or says that a throwaway script is allowed and how the reviewer checks it". | `05` condition 15 ordered a read "before any code" with a script that only the build creates. `06` departed from it and sent the departure back. `06` and `08` Workflow observations both name this, and `08` amended condition 15. | fix | applied in 6ecb7f8 (finish, plan paragraph) |
| 4 | New Bug for the usage guard: `.claude/hooks/usage_guard.py` runs its probe as `PROBE = ["claude", ...]`, found by `PATH`, so a stand-in first on `PATH` answers the guard's question and the guard denies (or is fed). DoD: the probe's program is resolved without the caller's `PATH` (a fixed path from the guard's own settings); a test puts a stand-in first on `PATH` and asserts that the guard does not call it; a broken version that goes back to `PATH` makes that test fail. It is a tightening, but it touches a guard and its cost in the replays (`10`, observations: the replay would then call the real model for the guard's question), so it needs its own plan. No open ticket is about the guard: AP-36 only runs its tests. | `09` run table: on1 and on3 "stopped at the first thought: 1 refused call", two of four starts of about 7 to 8 minutes each on the heavy slot (`14` observations). `11` Decisions: the stand-in then had a single `refused` count, so the guard's question could not be told apart. `10` observations: "The usage guard finds its question's program by `PATH`". | ticket | new Bug AP-78, filed in c57daf5 (AP-74 to AP-77 are taken on open branches) |

## Coordinator note after the close

CI on the close commit b8c618b was cancelled, not failed: the `board` job reached its 5-minute limit at 5 min 1 s
(run 51139167398; every other job passed). The run before took 4 min 45 s for the same job. Its longest step is
`services/runner/test_show.py`, which grows with every page ticket. The token here may not re-run a job, so this record
commit starts a new run. The lasting fix keeps every limit and moves `test_show.py` into a job of its own, applied with
this retro's three fixes on the process branch after the merge. Applied in 80202a7: `services/runner/test_show.py` runs in a job `show` of its own with `timeout-minutes: 5`.
