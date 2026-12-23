---
ticket: AP-77
stage: retro
role: supervisor
result: done
commit:
model: opus
tokens_out: total 62885
started: 2026-12-23
ended: 2026-12-23
---

## Summary

The product passed in round 2. The process cost a whole round for one reason: the reviewer's clone was made before the
tester's record holding the live suite (H1) was committed, so review 10 could only say `change`. The ticket cost
1299793 recorded tokens over thirteen records, plus an interrupted builder that was never counted. The builds took
362189 (28 %). The split that made AP-82 took 150879 (decision and pm). Round 1's checks took 413102 and round 2's took
260274 (20 %). The split was earned: build 03 found the fault, not a check. Round 2 was not.

| Stage | Assessment |
|---|---|
| Test intent (`01`, 41461) | Cheap and exact. It named the regex gap in `render()` and the AP-57 overlap before the build. It also said early that item 3's live half needs the coordinator's H1. |
| Compliance at the plan (`02`, 34614; `06`, 37274) | `clear` both times, cheap. Its notes (no drop-in value printed, test state folder only, the page line in test renders only) became tests or rows. |
| Build (`03`, 262937) | Thorough: 12 broken versions, and it found the binding fault itself. Once installed, the exporter's `dev-state.json` in the show's results would make every show or page deploy record `results_check: failed`. It did not loosen `results-check` and handed the fault on (RULES §4). The fault came from AP-25's plan and AP-47's plan and decision, which none of those stages saw (proposal 2). One 14-minute run could have been a class run first (`03` observations). |
| Decision (`04`, 103625) and pm (`05`, 47254) | Earned their cost. Ruling (b) moved the file in AP-82 first, kept "restarts nothing" and loosened nothing. The pm filed AP-82 word for word. Two record files got the number `05-` because the decider named a later stage's file. Harmless (`05`, `06` observations). The key had to be fixed by hand again (AP-83 is about that). |
| Build, amended (`07`, 99252 + the lost builder) | The session's connection dropped between the code commit and the record. The second builder had to run every check again, about 35 minutes on two cores (`07` observations). The full test search caught a broken AP-82 sentence test that the plan's list would have missed (AP-82 retro proposal 1 held). The pre-push run was one file at a time at `nice -n 10` with the load per file (AP-72 proposal 1 held). |
| Compliance (`08`, 115338; `11`, 45597) | `clear`. `08` is expensive for a look that found nothing to block. `11` caught a record claiming a STATUS line that does not exist (`07` Round 2, the unit comment). No CI run quoted. |
| Test (`09`, 178674) | `pass`, with the heavy slot. It ran H1 once and cleaned up its own AP-74 leftovers. It worked out the step 7 failure from the journal (a race in `remedy()`, outside this change) and found the seventh leftover, an AP-52 image a day old. It asked for a bug ticket that nobody has filed yet (proposal 3). "CI: the prompt names pull request 85 and no conclusion." |
| Review (`10`, 119090) | `change`. It was correct for the clone it was given, which did not hold `09`. The finding was the coordinator's ordering, not the build's (proposal 1). |
| Test (`12`, 119272) | `pass` without the slot. H1 rests on `09` at `61b9b98`. It asks whether a heavy run carries over to byte-identical files (proposal 4). |
| Review (`13`, 95405) | `merge`. It decided the carry-over itself, from `git diff 61b9b98..HEAD`, and checked `09`'s timing against the user journal. It quoted CI run 51313793319. |

**What the review caught that the build should have:** nothing in the product. Review 10's one finding was a fault of
the ordering of the checks. Review 13's notes (the stop is called "for good" without the `deploy install` caveat in
three documents, and the unit comment names two settings where the documents name three) are documentation notes. The
build left them on purpose because a `.service` change restarts the show.

**What it missed:** nothing found in the product. Not yet shown and not claimed: the live install (H0) and a fresh
`/dev-state`, both AP-47's.

**Done by hand:** the coordinator wrote the exporter's drop-in by hand (three settings, mode 600, values from the server's
private settings, not printed). This is decision condition 2, and it is right that no script in a public repository
holds those values. No check opened the drop-in: `08` and `11` say so, and `09` checked its mode only. That is
acceptable while AP-47's second look compares `/dev-state` with the kinds of value. The coordinator also removed the
AP-52 image by hand after looking at it. AP-74 item 2 (count only images the test made) is the fix for that.

**Rules ignored or unclear:**
- `finish` step 2: "the reviewer starts only after the test record is in". The record was "in" in the session but not
  in the clone. Step 3 says "a clone holds only what is committed" for the retro, and step 2 says it only for files
  the tester makes (screenshots). It does not say it for the test record itself (proposal 1). Also, the trigger
  ("the build held the heavy slot, or its record lists a run in a browser, a page server or a container") does not
  plainly cover a heavy step that the tester, not the builder, runs.
- `finish` step 1, "The prompt of each of the three agents in step 2 names the CI run": not followed for `08`, `09`,
  `11` or `12`, the seventh ticket in a row. This waits for `admin/requests/2026-12-22-ci-run-in-check-prompts.md`, so
  there is no new proposal.
- `finish` step 1, "Keep each failed test's name and message in the build record": H1's two failures are only in `09`,
  because the tester, not the builder, ran it (`13` note 1). The rule did not foresee this. Proposal 3 gives the
  failures a home that lasts.

**Worker use** (the maintainer asked retros to reflect on it): no worker PC was used. Every offline suite ran on this
2-core server beside the live show's thinking. That includes `test_deploy.py` at 14 minutes (`03`), the 35-minute
re-run after the lost connection (`07`), and the tester's and reviewers' repeats. H1 needs this server's user manager
and cannot move. The offline suites could have moved. Whether to move them is decided case by case under the
maintainer's pending heavy-slot strategy (`admin/requests/2026-12-22-worker-jobs-and-the-heavy-slot.md`, pull request
86). No proposal until a worker run gives evidence.

**Recurring from earlier retros:**
- **AP-82 proposal 1 (the plan searches tests and callers):** held at build time (`07` observations).
- **AP-72 proposal 1 (one file at a time, `nice -n 10`):** held (`07` tables).
- **AP-72 proposal 3 / AP-83 (keys collide across clones):** came back (`05` observations, "fixed by hand twice in two
  days"). AP-83 is open at rank 045, so there is no new proposal.
- **AP-72 proposal 5 / CI run in prompts:** came back. It waits for the request.
- **AP-52 proposal 1 (review after test when the slot is involved):** followed in intent, but defeated by the clone's
  timing (proposal 1).

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, step 2: replace "When the build held the heavy slot, or its record lists a run in a browser, a page server or a container, the reviewer starts only after the test record is in and holds the slot then; its prompt names the test record's path." with "When the build held the heavy slot, its record lists a run in a browser, a page server or a container, or an item is proven by a heavy step the tester runs, the reviewer starts only after the test record is committed, from a clone of that commit, and holds the slot then; its prompt names the test record's path and the commit." | `07` Round 2: "the reviewer's clone was made before the test record 09 (with the live suite H1) was committed, so it saw no H1 evidence". `10` Summary: "`change`, one blocking finding: the live deploy suite (H1) has not been run". `10` observations: "The review was started before the ticket's own heavy run, so it could only end in `change`". Round 2 cost 260274 tokens (`11`, `12`, `13`). | fix | to apply on the process branch `agent/process-ap77-retro` after this merge (finish step 2) |
| 2 | `.claude/skills/finish/SKILL.md`, the plan paragraph: replace "A plan that moves where a file is written or read lists every caller of the function that does it, commands included." with "A plan that moves where a file is written or read, or installs or starts something that writes one, lists every caller of the function that does it, commands included, and every check that reads that folder (such as `results-check` on `services/runner/results/`) and how it treats the file." | `03` Decisions: "`results-check` will report the exporter's file ... every show or page deploy after the install will record `checks.results_check: failed`". `04` observations: "The plan of AP-25 put a non-show file into the show's results folder, and no stage compared that with the rule of `results-check`." This was found by the build of the second ticket after the plan (AP-25, then AP-47's plan and decision). It cost the decision, the pm run, a second plan compliance look (`06`) and a re-ordered AP-82. | fix | to apply on the process branch `agent/process-ap77-retro` after this merge (finish, plan paragraph) |
| 3 | New Bug, P1, epic EPIC-06: "The deploy's live test fails step 7 by a race in `remedy()`". Version `61b9b98`. Steps: H1 as in `09`. Expected: step 7 passes when the monitor restarts the show. Actual: `remedy()` leaves its loop on the first page answer and reads the show's `ActiveEnterTimestampMonotonic` while the unit is still activating, so it can read the old value. The Definition of Done asks that the check wait for the show unit to be `active` before reading the stamp, that a stand-in test with an activating unit is seen to fail on today's code, and that H1 exits 0 together with AP-74. It is P1 because H1's exit 1 was let go into this merge, under the maintainer's rule for such Bugs (pull request 86). No open ticket is about `remedy()`. AP-74 covers the leftovers only. | `09` note 3: "Step 7 is a race in the suite ... It deserves a bug ticket." `13` note 1 confirms it from the journal (09:49:07.8 stop, 09:49:11.5 oneshot done, 1.2 s window) and asks "file a bug". `09` observations: "Two failures that are not the ticket's make H1's exit code useless as a signal". `grep -rn remedy board/` finds no ticket. | ticket | new P1 Bug AP-89, filed on the process branch `agent/process-ap77-retro` after this merge |
| 4 | `.claude/skills/finish/SKILL.md`, step 2, after "Tick the Definition-of-Done items that both records show as proven, and no others.": add "A heavy run recorded at an earlier commit of the branch counts for a later one when `git diff <earlier>..<later>`, outside `runs/` and `board/`, changes no file the run reads or runs. The test record quotes that diff, and the reviewer checks it." This lets a check count for code it did not see, so it loosens step 4's "each of the three counts only for the code it saw". | `12` Decisions 1: "The result relies on an earlier run for H1 ... If a test record must hold its own live run, this one does not." `12` observations: "The process could say whether a heavy run carries over when the files it exercises are byte-identical." `13` Decisions: "A heavy run carries over to a later commit here because every file it exercises is unchanged." Two agents had to judge this on their own. On a 2-core machine, the alternative is a second 13-minute H1 for two README lines. | maintainer | request `admin/requests/2026-12-23-heavy-run-at-an-earlier-commit.md`, filed on the process branch after this merge; until answered each check counts only for the code it saw |

## What was done

Read the ticket `board/in-review/001-AP-77.md` and the summaries of all thirteen records in `runs/AP-77/`, then their
Decisions, Workflow observations and the bodies of `07`, `09`, `10` and `13` where they bore on the process. Also read
`git log base..HEAD`, `.claude/rules/RULES.md`, `.claude/skills/finish/SKILL.md` (whole), `board/backlog/038-AP-74.md`,
the heading of `board/backlog/011-AP-56.md`, `admin/requests/` (list) and the retros of AP-82, AP-72 and AP-69. Checked
the coordinator's facts against the records. The lost connection, the reviewer's clone, the drop-in and the AP-52 image
are all in `07`, `09` and `10`. Pull request 86 is not on `base`, so its decisions are cited as pending.

## Evidence

- Token sum over the thirteen records' `tokens_out`: 1299793. Builds: `03` 262937 + `07` 99252. Round 2: `11` 45597 +
  `12` 119272 + `13` 95405 = 260274.
- `grep -n 'CI run' runs/AP-77/08* 09* 11* 12*` gives no quote of a run. `10` and `13` quote runs 51299041937 and
  51313793319.
- `grep -rln -i 'remedy\|step 7' board/` gives only `board/backlog/011-AP-56.md`, where "step 7" is another plan's
  step and not this race.
- `git log --oneline -3 base -- .claude/skills/finish/SKILL.md` shows that AP-82's and AP-72's retro fixes are on
  `base` (a3b67ce, b2108c4, 312d85a).
- `finish` step 2, lines 76 to 80 on `base`: the reviewer-after-test sentence quoted in proposal 1. Line 111: "a clone
  holds only what is committed", in step 3 only.

## Decisions and open points

- Not proposed: a short build record written right after each code commit (`07` observations). There was one lost
  connection in this run, and the cost was about 35 minutes of tests once.
- Not proposed: the decider naming a later stage's record number (`05`, `06` observations). It confused nobody.
- Open, the coordinator's: `07` Round 2 promises a STATUS line for the unit comment's "two settings" on the next
  process branch, and `11` note 1 says it is not there yet. Nothing tracks it except the records.

## Workflow observations

The ticket is a good case for the maintainer's question about worker use. The live suite has to run here. The offline
suites, about an hour on this machine over the run with repeats, did not have to.
