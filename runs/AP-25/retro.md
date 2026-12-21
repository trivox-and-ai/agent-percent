---
ticket: AP-25
stage: retro
role: supervisor
result: done
commit: 8644dc091cee73119548e96bf0fd0018a7f4cf56
model: opus
tokens_out: total 63817
started: 2026-12-18
ended: 2026-12-18
---

## Summary

A large P1 state exporter with careful plans and a careful build. It needed two check rounds because the session
started the review without the heavy slot, before the test. The test then held the slot, and a second review held it
after the test. The skill has said to do it in that order since the AP-21 retro. The records show about 912000
tokens: planning 397797 (44 %, two plans, two plan clearances and two decisions), build 357518 (39 %), checks 156449
(17 %). Of the checks, the review that could not run the browser cost 32836 and the repeat review 39616. A
sixth Definition-of-Done item (the alarm line) moved in from AP-40 after the first approval, which explains the
second plan. That plan cost about 209000 tokens and was the right response.

| Stage | Assessment |
|---|---|
| Plan (`01`, 99052) | Sound design: a script with no model call, and one public file made only of enums, checked keys and fixed sentences. Its weak point was the start markers (`begin`), and it named that itself. |
| Compliance at the plan (`02`, 22659) | `clear` with three notes. Proportionate. |
| Plan decision (`03`, 66799) | Earned its cost. It found two faults that would have broken against the repository: closing a stage by its record's file name, and running the exporter from the show's checkout. |
| Second plan (`04`, 80045) | It covered the alarm item moved in from AP-40. It read the monitor's code instead of guessing, carried the eight conditions over in a table and moved the installed-only proofs to a follow-up (AP-47). |
| Compliance at plan 04 (`05`, 34190) | `clear`. Its note says the Summary's list of changes made the second read cheap. |
| Plan decision (`06`, 95052) | Earned its cost again. It found four faults that the plan and compliance missed: an unbounded loop reusing the earlier public file, an unnamed checkout, systemd's default `AccuracySec` of one minute (which alone breaks "within a minute") and private data in failing test output. It sent the monitor's torn write to a Bug of its own (AP-48). |
| Build (`07`, 357518) | Thorough. It checked the plan's claims against `main` at the start, as the pm's comment asked. It caught 76 broken code versions and 9 broken page versions with a committed script, and each version is asserted to occur once. A stale `.pyc` once let a broken version pass (L1a); the build found the cause and runs with `-B` (proposal 3). The record does not name the CI run on its commit, which `finish` step 1 asks for since the AP-33 retro (proposal 2). |
| Compliance (`08`, 40526) | `clear`, and it read the evidence outputs and screenshots too. Proportionate. |
| Review, round 1 (`09`, 32836) | `change`, correctly under `reviewer.md` step 2. Its only blocking finding was that the reviewer could not repeat the builder's browser runs without the heavy slot. This was a fault in the session's ordering, not in the code (proposal 1). |
| Test (`10`, 43471) | `pass`, 12 cases. It held the slot and used ports and a results folder of its own (condition 12). It repeated `page_check.py` and `within_minute.py`, and it lists what AP-47 is left to prove. |
| Review, round 2 (`11`, 39616) | `merge`. It repeated both browser runs on ports of its own, named CI's conclusion on its commit and explained a 30.9 s outlier. This round existed only because of round 1's ordering. |

Recurring from earlier retros:
- **The heavy slot and the check order** (AP-21 proposals 1 and 2, AP-33 round 2). The agents kept the slot rule:
  the first reviewer ran no browser without the slot. The session's ordering broke it again. The skill's condition
  "a reviewer that needs a heavy run" is only known once the reviewer has run, so the session cannot act on it.
  This is the third time the ordering has cost a round. Proposal 1.
- **CI named before the checks** (AP-33 proposal 1). Not followed: `07-build.md` names no CI run, and only `11-review.md`
  states CI's conclusion. The record is committed before the pull request exists, so the rule asks for a second
  edit that changes the commit CI ran on. Proposal 2 moves the duty to a place where it can be met.
- **Decider conditions for the tester** (AP-53 proposal 3): held. `10-test.md` says which conditions are
  build-time and which is its own.
- **Findings for the pm** (AP-53 proposal 1): held. The two tickets set by condition 1 of `06` (AP-47, AP-48) were filed
  before the build.
- **The private list is still missing** (`08`, `09`, `10`, `11`). It has an open request
  (`admin/requests/2026-12-14-private-list.md`), so there is no proposal.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, step 2: replace "A reviewer that needs a heavy run gets the slot after the test record is in." with "When the build held the heavy slot, or its record lists a run in a browser, a page server or a container, the reviewer starts only after the test record is in and holds the slot then; compliance may run beside the tester." | `07-build.md` lists `page_check.py` and `within_minute.py` (headless Chrome, own port) and `7f76781` says "start the build (heavy slot)". Commit `901c21a` (16:32, 2026-12-17) records compliance and review on `29b0205` before any test, and `1573547` (08:08, 2026-12-18) records the test. `09-review.md` finding 1, its only blocking finding: "I could not repeat them ... The tester stage, which holds the slot, can supply this". `11-review.md` repeats the same runs with the slot. 72452 review tokens across two rounds, where one would have done. AP-21 retro proposal 2 and AP-33 round 2 cost a round in the same way. | fix | applied on `agent/process-ap54-retro` (40c56fc), checked with that branch's compliance and review |
| 2 | `.claude/skills/finish/SKILL.md`, step 1: replace "Its exit code is the gate, and the build record names the run and its conclusion before step 2." with "Its exit code is the gate. Give the run's number and conclusion to compliance, review and test in step 2." and `.claude/agents/reviewer.md`, step 1: after "then the build record's summary in `runs/<KEY>/`." add "Name under Evidence the CI run you were given and its conclusion. A commit without a green run is a blocking finding." | `07-build.md` mentions no CI run; it was committed (`20be0c4`) before the in-review push (`29b0205`), so naming the run there would need a new commit with a new CI run. `08-compliance.md`, `09-review.md` and `10-test.md` do not mention CI. Only `11-review.md` does: "CI on this commit: success". AP-33 retro proposal 1 added the build-record duty after three red-CI rounds; one ticket later, it was not followed. | fix | applied already by AP-54's retro proposal 2 on `agent/process-ap54-retro` (d1588ca): finish step 1 now has each of the three prompts name the CI run and each record quote it; the build record no longer names it. A missing green run is already a stop at step 1 ("No check starts on a commit CI has not passed"), so no second blocking rule is added |
| 3 | `.claude/skills/finish/SKILL.md`, first paragraph: after "The build applies the broken versions by a script committed with the change." add "The script runs the tests with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`: a stale `.pyc` can let a broken version pass." | `07-build.md` line 82: "in an earlier run one version (L1a) passed because two versions of the same size, written within one second, shared a stale `.pyc`." Its Workflow observations ask for the same. `runs/AP-25/evidence/mutations.py` lines 348 to 350 now do it. `services/runner/seen_to_fail_page.py` and `seen_to_fail_browser.py` are the next scripts likely to be reused. | fix | applied on `agent/process-ap54-retro` (40c56fc) |
| 4 | `.claude/skills/finish/SKILL.md`, first paragraph, the limit sentence: replace "(a file of the wrong shape, a clock step, two runs at once)" with "(a file of the wrong shape, a clock step, two runs at once, a default of a library or a timer the code relies on, such as systemd's `AccuracySec`)". | `06-plan-decision.md` Summary: "A systemd timer's default accuracy of one minute would break 'within a minute' once the exporter is installed", which became condition 6. Its Workflow observations: such a default was "missed by both the plan and compliance". The other input kind it names, the program's own earlier output, is already covered by "including those it wrote itself". | fix | applied on `agent/process-ap54-retro` (40c56fc) |

## What was done

I read the ticket (`board/in-review/001-AP-25.md`), the Summary of every record in `runs/AP-25/` (`01` to `11`), the
Workflow observations of each, and the bodies of `09-review.md`, `10-test.md` and `11-review.md`. I also read
`git log base..HEAD` with times, `.claude/rules/RULES.md`, `.claude/skills/finish/SKILL.md`, `.claude/agents/reviewer.md`,
`docs/templates/run-record.md`, and the Summary and proposals of the retros of AP-33, AP-53 and AP-21, the last three
retros on `main`.

## Evidence

- Tokens, from `tokens_out` of each record: 99052, 22659, 66799, 80045, 34190, 95052, 357518, 40526, 32836, 43471,
  39616, which add up to 911764.
- Order of the checks: `git log --date=iso base..HEAD`, with `901c21a` 2026-12-17 16:32 (compliance, review), `1573547`
  2026-12-18 08:08 (test) and `8644dc0` 08:36 (second review).
- `grep -n CI runs/AP-25/*.md` matches only `11-review.md:19`.
- `07-build.md:82` and `runs/AP-25/evidence/mutations.py:348-350` for the `.pyc` case.
- `06-plan-decision.md:22` and `:158-160` for `AccuracySec`.
- `grep -h '^stage:' runs/*/*.md`: one record outside AP-25 uses `stage: decision`, which is not in the template's list.
  It is not this ticket's, so there is no proposal.

## Decisions and open points

- No proposal on the plan's cost. The second plan followed a Definition-of-Done item added after the first approval,
  and the decider's four findings on it justified the round.
- `03-plan-decision.md` asked for decider stages in the template's stage list. That is done (`plan-decision` is
  there). `06` asked for follow-ups filed with their own key, which happened (AP-47), so neither gets a proposal.
- Compliance's wish for a louder warning when the private list is missing waits on the open request.

## Workflow observations

The records had good Summaries, so most stages could be judged without reading their bodies. Only the review and test
bodies were needed, to see why round 1 failed.
