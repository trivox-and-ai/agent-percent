---
ticket: AP-72
stage: retro
role: supervisor
result: done
commit: 087e411
model: opus
tokens_out: total 59821
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The product passed one round of checks. The ticket cost 675224 recorded tokens over eight records: build 189122 (28 %),
plan 157563 (23 %), decider 117545 (17 %), pm 46831, checks 133852. The process faults are around the push. Four
timing tests failed in code the ticket does not touch, while three test-running agents shared two cores with the live
show. The branch was pushed anyway, although `finish` step 1 says a failure is fixed before the push. The checks then
started before CI had passed, and compliance and the tester were not told the CI run. Ticket keys and ranks collided
across clones and were reserved by hand.

| Stage | Assessment |
|---|---|
| Plan (`01`, 157563) | Sound and careful. It ran the wider check over `main` and the open branches (AP-67 proposal 2 held). It found the two test lines to rewrite, fixed the tester's timing inputs exactly, and saw that item 5 could only be proven after the merge. Expensive for a one-pattern change: about a quarter of the ticket. |
| Compliance at the plan (`02`, 30311) | `clear`, cheap. Its note 4 (no whole address in tests, timing inputs not committed) was useful at the second look. |
| Plan decision (`03`, 117545) | Earned its cost: it found the key-then-two-colons form the plan said was found (condition 3), and sent item 5 and the pool's redaction to their tickets before the build. Its observation shows AP-67's build record had claimed a docstring said something it did not say. |
| Product review (`04`, 46831) | Moved item 5 word for word into AP-76 and wrote the AP-65 item as a comment for the coordinator. Its observation is the first record of the key problem. |
| Build (`05`, 189122) | Thorough: 73 broken versions, none missed; AP-66's and AP-67's scripts still at 0; medians of three timing pairs. It caught its own conflict with AP-67's once-only texts and solved it without editing AP-67's script. The timing script stayed in scratch (line 124). After the build the coordinator ran eight suites; four tests failed by timing under load, named by test and message (AP-64 proposal 2 held), and the push went ahead. |
| Compliance (`06`, 28514) | `clear`. It ran `files` (AP-67 proposal 1 held). "CI run: not named in the prompt." |
| Review (`07`, 39586) | `merge`. It quoted CI run 51158318485, probed the edges itself and repeated three timings with a script of its own, because the builder's was not committed. |
| Test (`08`, 65752) | `pass`. It used both the old and the new check, three broken versions of its own, `files` and `commits`, and medians, one process at a time. It started while CI on the commit "was running". |

**What the review caught that the build should have:** nothing in the product. Its one process note was that the timing
script was not committed (proposal 4).

**What it missed:** nothing found. The remaining gaps (key then two colons, address then colon and word, a short hex
key) are named in the module text and `tools/README.md`, and an agent's reading covers them.

**Done by hand:** reserving keys AP-74 to AP-82 in prompts (proposal 3); moving AP-76's rank to 039 after a clash with
AP-74 (`05`, After the build); adding AP-72's item to AP-65 on its own branch (`04`); filing the deploy failures as AP-81
and adding a pool failure to AP-71 on other branches (`05`, After the build).

**Rules ignored or unclear:**
- `finish` step 1, "A failure is the build's to fix before the push, even one that passes on a second run". The push
  went out with four failures in code the branch does not change. The rule does not say whether that case counts (proposal 2).
- `finish` step 1, "The prompt of each of the three agents in step 2 names the CI run ... No check starts on a commit CI
  has not passed". Compliance was not told the run (`06` Evidence). The tester started while CI was running (`08` Summary).
  This is the fifth ticket in a row where compliance or the tester gives no CI run (AP-60, AP-63, AP-67, AP-52, here)
  (proposal 5).

**Recurring from earlier retros:**
- **AP-64 proposal 1 (the pool's tests fail under load):** filed as AP-71, still in the backlog at rank 3. The same test,
  `Record.test_a_lost_workers_job_resumes_on_another_from_the_last_state`, failed again here. Its cost now falls on every
  ticket whose changed files the pool's tests name. Proposal 1 lowers the load; AP-71 remains the fix.
- **AP-64 proposal 2 (failures by name):** held.
- **AP-67 proposals 1 and 2 (`files` by every checker; `commits` for a wider check):** held. The build found AP-52's
  branch carrying refused versions and handed it on; `commits origin/main..HEAD` was 0 after AP-52's merge.
- **AP-52 proposal 1 (review after test with the slot):** not applicable; no stage held the heavy slot.

**Not proposed:** the tester's note that `staged` refuses a commit whose author address is not a no-reply one is the
check working as designed (`tools/check_private.py` line 236). It cost the tester one test identity and no rerun.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, step 1: after "and run every test file found, not only the tests the plan names." add "Run them one file at a time, at `nice 10`, and only while no other agent runs a test suite on this server: the coordinator starts at most one test-running agent beside the live show's thinking. The record names the load (`uptime`) at the start of each file." | `05` After the build: suites ran "while the live show thought and two other suites ran (load about 5 on two cores)". `test_deploy.py` took 1974 s with 2 failures; `test_pool.py` took 786 s with 1 failure and 1 error, all four timing in untouched code. AP-64 `15` and `17` saw the same pool failures under load. The coordinator has since kept to one test-running agent; this writes that down. | fix | to apply on a process branch after the merge (finish step 1) |
| 2 | `.claude/skills/finish/SKILL.md`, step 1: after "Keep each failed test's name and message in the build record, not only the summary line." add "A failure in a test of code the branch does not change holds the push unless the same test also fails on `base` under the same load, or an open Bug already names it. Then the record names that Bug and the push goes on." | `05` After the build: four failures, then AP-81 filed and AP-71 commented, and the branch pushed (CI on d62ed38 green, `07` Evidence). The rule as written held the push. Practice did not. One of the two must change, and letting such a push go is a loosening. | maintainer | request `admin/requests/2026-12-22-push-with-failures-in-untouched-code.md`, filed on the process branch after the merge; until answered, step 1 holds such a push |
| 3 | New Task, "`board.py new` gives the same key in two clones that have not pushed": `new` reserves its key with a push the remote refuses when the key is taken (for example `refs/keys/AP-n`, pushed with an empty expected lease), takes the next key when refused, and works as today without a remote. A test runs `new` in two clones of one bare repository, neither pushing its branch, and gets two different keys; it is seen to fail on today's code. No open ticket is about key allocation. | `04` Workflow observations: "a key taken on a branch not yet pushed is invisible to it, so the coordinator had to name the key by hand". On `base`, `board/README.md` says "Next free key: AP-77" while AP-78 to AP-82 are used on other branches (AP-52 retro, proposal 4 outcome; this ticket's AP-81). Coordinator: AP-74 to AP-82 were reserved in prompts. The rank clash AP-76/AP-74 (`05`, After the build) has the same cause. | ticket | new Task AP-83, filed on the process branch after the merge |
| 4 | `.claude/skills/finish/SKILL.md`, after "The record lists each version with the test that failed." add "A Definition-of-Done item proven by a measured time or size is measured by a script committed with the change (or put in `runs/<KEY>/`). The script builds its inputs from pieces, runs `base` and the new code alternately, and prints the median ratio. The checkers run that script and do not write their own." | `05` line 124: the timing script stayed in scratch. `07` Findings: "timing script not committed, so the builder's times cannot be repeated exactly; I repeated them with my own script". `08` measured T1 to T6 again with its own script. `01` Workflow observations: AP-67's row 20 had not fixed its inputs exactly. | fix | to apply on a process branch after the merge (finish, broken-versions paragraph) |
| 5 | `.claude/skills/finish/SKILL.md`, step 1: replace "The prompt of each of the three agents in step 2 names the CI run and its conclusion, and each record quotes them under Evidence." with "The reviewer's prompt names the CI run and its conclusion, and its record quotes them under Evidence." Merging still needs CI green (step 6), and "No check starts on a commit CI has not passed" stays. | `06` Evidence: "CI run: not named in the prompt"; `08`: CI "was running and is not part of this record". The AP-67 and AP-52 retros record the same for compliance and the tester and made no proposal. The reviewer quoted it each time (`07`: run 51158318485). The sentence is paid for in every finish and has not been followed in five tickets. | maintainer | request `admin/requests/2026-12-22-ci-run-in-check-prompts.md`, filed on the process branch after the merge |

## What was done

Read the ticket `board/in-review/001-AP-72.md` and all eight records in `runs/AP-72/`, summaries first and then the
decisions and observations. Read `git log base..HEAD` (14 commits), `.claude/rules/RULES.md`, `.claude/skills/finish/SKILL.md`
(the plan paragraph and steps 1, 2 and 4 to 6), `board/README.md` and `tools/board.py` (`new`, `keys_on_branches`).
Read the retros of the last three closed tickets: AP-52, AP-67 and AP-64.

## Evidence

- Tokens from the eight records' `tokens_out`: 157563 + 30311 + 117545 + 46831 + 189122 + 28514 + 39586 + 65752 = 675224.
- `tools/board.py` lines 249 to 256 and 370: `new` takes keys from the README counter, `board/` and `runs/` of all local
  and remote-tracking branches. It cannot see a key in another clone that has not been pushed.
- `git log -1 --format=%ci d62ed38`: 20:11:01Z. `08` says CI on it was still running when the test ran.
- `python3 tools/check_private.py files` in this clone: exit 0, with the warning that the private list is empty.

## Decisions and open points

- Proposals 2 and 5 loosen a gate or a record requirement and wait for the admin dialogue.
- AP-71 (the pool's flaky tests) is the lasting fix behind proposal 1. Its rank is the `pm`'s call.

## Workflow observations

None beyond the above.
