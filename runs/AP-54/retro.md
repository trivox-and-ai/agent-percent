---
ticket: AP-54
stage: retro
role: supervisor
result: done
commit:
model: opus
tokens_out: total 65685
started: 2026-12-18
ended: 2026-12-18
---

## Summary

A careful, leak-free ticket that cost about 543000 recorded tokens: the plan and its decision 210944 (39 %), the build
183143 (34 %), the three checks 117726 (22 %). The decider did the most useful work. It moved the setting out of
`~/show.env`, which every shell and the show load, and into the page unit's drop-in, and it had the check scripts
committed so that a tester could repeat them. Two parts of the decision are not yet proven: the scan of the pull
request's text (condition 8) and the CI run that the `finish` skill asks the record to name. The committed `restart`
would also have restarted the live page for a tester holding no slot, if the permission check had not refused it.

| Stage | Assessment |
|---|---|
| Plan (`01`, 114544) | Thorough on the fill rules, but it chose `~/show.env`, which leaks the folder's path into every shell and into the show's unit. It also deleted its own check scripts, though `finish` already says each proof must be one "the tester can run in its own clone". The decider caught both (`03`, Workflow observations). |
| Compliance at the plan (`02`, 31007) | `clear`. It missed the `~/show.env` exposure that the decider called the plan's main flaw. It is cheap, but here it added nothing. |
| Plan decision (`03`, 96400) | Earned its cost. Ruling 1 (the drop-in), ruling 3 (images, untracked files, the PR text, short needles, phone and email shapes) and ruling 4 (committed, repeatable checks) shaped everything that followed. It left DoD 1 ("shows the content of the specification") to a check that only the builder can make, by counting against the specification. `06` and `07` both say that they could not check it. |
| Build (`04`, 183143) | Strong. It ran 10 seen-to-fail rows from a committed test file (27 tests). Step 2 waited for the heavy slot. It took the precondition count twice, merged `origin/main` and validated before the push (AP-33 proposal 2 held). Two gaps: its step-3 scan has no `--text`, so the PR body was never scanned before `gh pr create` (condition 8), and it names no CI run. It has no Workflow observations section. |
| Compliance (`05`, 37074), review (`06`, 30959), test (`07`, 49693) | One round on `2d465b5`. Each repeated the live read-only checks and gave counts only. The tester's 30 cases found the two real weaknesses in the tool, a traceback on a missing input (cases 28 and 29) and a `restart` that reaches the real `systemctl`, but recorded them as notes. None of the three checked the PR text against condition 8. CI on `2d465b5` was green (run 50100042960, success at 16:26:35, before the checks commit at 16:30), but no record says so. |

Recurring from earlier retros:
- **The CI gate** (AP-33 proposal 1) was followed in effect but not in the record. No AP-54 record names a run.
  The wording asks the build record to name a run that only exists after that record is pushed (proposal 2).
- **Merge `main` before the push** (AP-33 proposal 2): held (`c46d2db`, "the board validated (60 tickets)").
- **The tester names the decider's conditions** (AP-53 proposal 3): held (`07`: 12, 13, and why not 4 to 6).
- **The heavy slot** (AP-21 proposals 1 and 2): the build held it for step 2 only. The tester held none, yet its first
  `restart` case reached the real `systemctl`. It was stopped by the permission check, not by the tool (proposal 3).
- **The private list is still missing** (`04`, `06`). There is an open request, so no proposal.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `board/in-review/001-AP-54.md`, `## Comments`: add "- 2026-12-18, supervisor (AP-54 retro): before the merge, the session runs `python3 infra/prod-server/cv_live.py scan --pid <page MainPID> --page 8018 --text <PR title and body file> --text <merge message file>` and merges only on `hits: 0`; the close record quotes the counts (condition 8 of `runs/AP-54/03-plan-decision.md`)." | Condition 8: "the PR title and body file and the merge commit message, before each is sent". `04-build.md` line 99: "It runs again after step 2 and before the merge, with the PR body and the merge message as `--text`". The step-3 scan rows of `04-build.md` have no `--text`, and the scan before step 2 reads "extra texts read: 0". The PR (#54) was opened at `2d465b5` with no scan recorded. `05`, `06` and `07` do not mention the PR text. | fix | applied: the comment is on the ticket; the scan runs before the merge and its counts go into the ticket |
| 2 | `.claude/skills/finish/SKILL.md`, step 1: replace "Its exit code is the gate, and the build record names the run and its conclusion before step 2." with "Its exit code is the gate. The prompt of each of the three in step 2 names the run and its conclusion, and each of their records quotes them under Evidence." | The build record is committed before the push, so it can name the run only through another commit, which starts another run. `04-build.md` names no run, and neither do `05` to `07`. The gate did hold (run 50100042960 on `2d465b5`, success at 16:26:35, checks commit at 16:30), but nothing in the kitchen shows it. In AP-33 the same gap hid three red runs. | fix | applied on `agent/process-ap54-retro`, with its own compliance and review |
| 3 | `infra/prod-server/cv_live.py`, `restart()`: at the top, when `arguments.lock` or `arguments.marker` is given and `AGENT_PERCENT_SYSTEMCTL` is unset, print "refused: a made-up lock needs a stub systemctl" and return 2. Add a row to `test_cv_live.py` that runs `restart --lock <scratch lock>` without the stub and asserts exit 2 and no call. See the row fail once with the refusal removed. | `07-test.md` Workflow observations: "The first batch of my own cases included a `restart` against the real `systemctl` with a made-up lock; the permission check refused it and nothing ran." With a scratch lock, `restart` takes no deploy lock (condition 5) and restarts the live page for an agent without the heavy slot. Only the permission check stood in the way. | fix | applied in 4da5e66; its test seen to fail (`reached systemctl`), then pass |
| 4 | `infra/prod-server/cv_live.py`, `main()`: wrap the call in `try`/`except (OSError, subprocess.CalledProcessError) as error`, print `failed: <class name>` only (no path, no message) and return 2. Add two rows to `test_cv_live.py`, a missing `--excluded` file and a `--repo` that is not a repository, each asserting exit 2 and that no output holds the given path. | `07-test.md` cases 28 and 29: "Python traceback, exit non-zero" and "traceback from `git`". A traceback prints file paths, and ruling 5 forbids home paths on the terminal. `finish`: "A file that cannot be read counts as missing, never as a crash". The plan did not list the files the scan reads, and the review did not notice. | fix | applied in 4da5e66; two tests seen to fail (uncaught `FileNotFoundError`, `CalledProcessError`), then pass |
