---
ticket: AP-82
stage: retro
role: supervisor
result: done
commit: b37517f
model: opus
tokens_out: total 59824
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The product passed one round of checks. The ticket cost 619973 recorded tokens over eight records: build 194328
(31 %), plan-decision 123537 (20 %), plan 112565 (18 %), test 55666, test intent 39676, checks at the end 62252 and
compliance at the plan 31949. Half the cost went on stages before the build, and they earned it. The decider found the
one binding gap: `begin` and `end` would have written the live file from any checkout. The process faults are things
found late. The plan did not list every caller of the writer, did not name nine test files that name the changed files,
and missed a test of another ticket that scans `serve.py`'s text. The test intent set `HOME=` on the command line,
which a hook refuses, and three later stages had to work around it.

| Stage | Assessment |
|---|---|
| Test intent (`01`, 39676) | Cheap and useful. It settled copy against import for the folder rule early, and the plan and the decider agreed with it. One rule could not be run: "`HOME` pointing at a scratch folder" for the suites (line 88). `.claude/hooks/private_data.py` refuses `HOME=` in any shell command (proposal 2). |
| Plan (`02`, 112565) | Sound on the folders, the narrowed sweep, the marker skip and the page-only deploy shape (`changed()` read correctly). It missed three things: `main` calls `export()` after `begin` and `end`; nine test files that name the changed files (`04` finding 7); and AP-33's text check on `serve.py`, which later forced a change from the plan (`05` Decisions) (proposal 1). |
| Compliance at the plan (`03`, 31949) | `clear`, cheap. Its notes (no live `AGENT_PERCENT_DEV_STATE`, no home path in committed output, the deferred unit comment) were followed up at the second look. |
| Plan decision (`04`, 123537) | Earned its cost. Finding 1 (`begin`/`end` becoming writers of the live file) is binding, and was fixed by condition 1 without a new plan round. Findings 6 and 7 fixed the tester's environment and its list of suites. Its two observations are the evidence for proposals 1 and 2. |
| Build (`05`, 194328) | Thorough: 23 broken versions, each seen to fail, and an honest, flagged deviation (the page reads `HOME` only). It lost the message of one `test_cv_live.py` failure ("the loop that ran it" kept only the name). The rule from AP-64 proposal 2 was not met there. The coordinator's pre-push run (one file at a time, `nice -n 10`, load per file) followed AP-72 proposal 1, which is still on its unmerged process branch. All passed. |
| Compliance (`06`, 27173) | `clear`, cheap. It gives no CI run (see Recurring). |
| Review (`07`, 35079) | `merge`. It started after the test record to keep one test-running agent beside the thinking. It quoted the CI of pull request 83 by its jobs, not by run number. It broke the sweep by hand and saw it caught, and it said which proof it took on trust (the 23-version script) and why. |
| Test (`08`, 55666) | `pass`, 28 cases, with real page processes on free ports and the hook-safe wrapper for the home folder. It ran condition 1 itself (case 6) and found a real limit of `results-check`: a file new in the results folder is not flagged, only a changed or removed one (case 4). Its prompt named the pull request, not the CI run. |

**What the review caught that the build should have:** nothing in the product. The decider, before the build, caught
what the plan should have (finding 1, proposal 1).

**What it missed:** nothing found. The tester's case 4 (`results-check` ignores new files) is a property of the check,
and DoD 1's fail side was written for a file already present. It is recorded as a note in `08`. No ticket is needed for
this change.

**Done by hand:** setting the home folder inside a wrapper script (`08`) and inside the tests (`05`) instead of on the
command line (proposal 2). Committing `01-test-intent.md` was left to "whoever owns it" (`02` Decisions). The
coordinator did it in its own commit (fe808e5).

**Rules ignored or unclear:**
- `finish` step 1, "Keep each failed test's name and message in the build record": the `test_cv_live.py` message was
  lost (`05` line 120). It is the only case in this ticket, and the coordinator's one-file-at-a-time run now prints each
  file's output. No proposal.
- `finish` step 1, "The prompt of each of the three agents in step 2 names the CI run": not followed for compliance or
  the tester (coordinator: "the tester's prompt named the CI run's pull request but not its run"). This is the sixth
  ticket in a row. It is already the maintainer request `admin/requests/2026-12-22-ci-run-in-check-prompts.md` (AP-72
  proposal 5, on `agent/process-ap72-retro`), so there is no new proposal.

**Recurring from earlier retros:**
- **AP-72 proposal 1 (suites one file at a time, `nice 10`, load per file):** held (`05`, After the build), although it
  is not on `main` yet.
- **AP-72 proposal 5 (CI run in check prompts):** came back. It waits for the request above.
- **AP-52 proposal 1 (review after test when the slot is involved):** held in spirit. The reviewer started after `08`
  for load reasons.
- **AP-52 proposal 3 (the decider checks the commands it sets against hooks):** held. The decider found the `HOME=`
  conflict, but in the test intent's commands, which no rule makes anyone check (proposal 2).
- **AP-67 proposal 1 (`files` by every checker):** held in `07`. `08` does not mention it.
- **The deploy beside a test suite (AP-84)** happened during this build, from another merge. It is filed on
  `agent/process-ap72-retro` and is not proposed again. This ticket's own merge is a page deploy, a heavy step. The
  decider's condition 5 (the merge's health read) is the coordinator's and is not recorded yet.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, the plan paragraph that begins "The plan names, for each Definition-of-Done item": insert before it "The plan runs step 1's search (`git grep -l -F -e <base name> -- '*test_*.py'`) for each file it will change, names every test file found and reads those that check a file's text. A plan that moves where a file is written or read lists every caller of the function that does it, commands included." | `04` finding 1: the plan "names `export` as the only writer", but `main` runs `export()` after `begin` and `end`. This was a binding condition. `04` finding 7: the search finds nine test files besides the plan's four. `05` Decisions and observations: AP-33's `test_no_path_is_written_in_the_code` forbade `Path.home` in `serve.py`, and the build changed from the plan, which "read `serve.py` but not the tests that scan its text". Step 1 already has the command, so the plan only runs it earlier. | fix | to apply on the process branch `agent/process-ap72-retro` after this merge (finish, plan paragraph) |
| 2 | `.claude/agents/tester.md`, step 3, after the sentence ending "and the case row says so.": add "No shell command sets `HOME` (`.claude/hooks/private_data.py` refuses `HOME=`). A case or a test intent that needs another home folder sets it inside the test (`mock.patch.dict(os.environ, ...)`) or in a wrapper script written with the file tools." | `01` line 88 asks for the suites to run "with ... `HOME` pointing at a scratch folder". `04` finding 6 and condition 3 had to fix this. `05` observations: the hook refuses `HOME=` "also in a Python edit script given on the command line". `08` What was done: "the home folder was set only inside a wrapper script (the hook denies it on the command line)". Three stages paid for one line of the test intent. | fix | to apply on the process branch `agent/process-ap72-retro` after this merge (tester step 3) |

## What was done

Read the ticket `board/in-review/001-AP-82.md` and the eight records in `runs/AP-82/`, summaries first, then the
decisions, the observations and the parts quoted above (`04` findings, `05` suites and After the build, `08` cases).
Read `git log base..HEAD` (14 commits), `.claude/rules/RULES.md`, `.claude/skills/finish/SKILL.md` (the plan
paragraph and steps 1 and 2), `.claude/agents/tester.md` (steps 1 to 3) and the `HOME` pattern in
`.claude/hooks/private_data.py`. Read the retros of AP-72, AP-52 and AP-67. Read the coordinator's unmerged branch
`agent/process-ap72-retro` (AP-83, AP-84, the two requests, the finish changes) so that no proposal repeats them.

## Evidence

- Tokens from the eight records' `tokens_out`: 39676 + 112565 + 31949 + 123537 + 194328 + 27173 + 35079 + 55666 =
  619973.
- `.claude/hooks/private_data.py` line 67: `GIT_SETTINGS` matches `HOME=` or `HOME+=` not preceded by a word character
  or `$`. Line 285 gives the refusal text.
- `git diff main agent/process-ap72-retro -- .claude/skills/finish/SKILL.md` (in the development repository): adds
  AP-72 proposals 1 and 4 only. Nothing about plan-time test search, callers or `HOME`.
- `grep -n -i "test intent" .claude docs/workflow.md`: only `docs/workflow.md` line 20 (stage table). No agent file
  gives the test intent's command rules, so proposal 2 goes in `tester.md`, which the tester reads at both stages.
- `python3 tools/check_private.py files` in this clone, alone at `nice -n 10`: exit 0, with the warning that the
  private list is empty here.

## Decisions and open points

- Both proposals tighten or clarify and loosen nothing, so they are the supervisor's to apply.
- No deletion proposed. The sentence on CI runs in check prompts, the strongest candidate, already waits for the
  maintainer.

## Workflow observations

None beyond the above.
