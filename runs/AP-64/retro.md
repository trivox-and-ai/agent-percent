---
ticket: AP-64
stage: retro
role: supervisor
result: done
commit:
model: opus
tokens_out: total 55896
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The pool came through one round of checks with every item proven against a stand-in. The ticket cost 1406376 recorded
tokens. Before any plan, the board stage took 641391 of them (46 %): three pm records and nine board checks. The process
fault is at the push. The pre-push run of `test_pool.py` failed 3 of 178 tests under load, and only its summary line was
kept. The branch went out after one clean rerun. The reviewer then hit three failures again and named them. The suite
depends on timing on this 2-core server, and nobody has fixed it.

| Stage | Assessment |
|---|---|
| Product review (`01`, `06`, `11`; 294696) | `01` split the request well: the mechanism goes in AP-64 against a stand-in, the real worker goes in AP-65. The maintainer's guide arrived after `01`, so `06` rewrote the Definition of Done line by line against it (its own observation: filing before the contract was final cost one rewrite). `11` is a board-wide pick of AP-68 and AP-55. Its 156611 tokens sit in this kitchen only because the previous pm record was here. |
| Board checks (`02` to `10`; 346950) | Two real catches, both about faithfulness to the maintainer. `03`: the decision recorded as the maintainer's three things the session did not say. `08`: the files in `infra/worker/` were not the maintainer's files unchanged. Each needed one more round. Neither check saw the pull between item 15 and the guide's "Worker names ... stay on the server". The decider found it later (`14` observation). |
| Plan (`12`, 139535) | Sound and complete, and the stand-in is rendered from the guide's own script. It read the heavy-slot decision's revisit line as permission. |
| Compliance at the plan (`13`, 37544) | `clear`. Its three notes became conditions. |
| Plan decision (`14`, 124963) | Earned its cost. It ruled the heavy-slot reading a loosening, made the build stricter until the maintainer answers, and had the request filed. The other ten conditions were all built. |
| Build (`15`, 353811) | Thorough: 178 tests and 179 broken versions, each caught. Running `seen_to_fail.py` before the commit found four weak tests while fixing them was still cheap. Its own suite runs passed. The flaky tests showed up only in the coordinator's pre-push run (see below). |
| Compliance (`16`, 31685) | `clear`. It says plainly that a full read of about 2800 lines was impractical and that it relied on the conditions, greps and the other two checkers. |
| Review (`17`, 48476) | `merge`. It quoted CI run 51106629938 (AP-69 proposal 3 held), mapped every item to tests and read the secret-refusal code. Its own loaded run failed 3 of 178 and it named each test with its message. It traced one failure to the fixed 30 s `git check-ignore` timeout (`pool.py` line 462) and two to answer timeouts. It handed that to this retro. |
| Test (`18`, 73691) | `pass`, 31 cases. It made its own broken versions by hand (AP-63 proposal 3 held) and found the `tick=1` override that makes the hand cases short. Its three notes are small product gaps: `submit` accepts a `run.sh` that is not executable; a checksum failure leaves files in `results/<id>/`; a damaged `pool.json` reads as "no jobs" and prints nothing. |

**What the review caught that the build should have:** the names of the failing tests. The coordinator ran the right
suite (AP-60 proposal 1 held), saw three failures and kept only `FAILED (failures=3)`. "Which three is not known"
(`15`, After the build). It pushed after one clean rerun, although `finish` step 1 says "A failure is the build's to fix
before the push". The reviewer had to spend a full 431 s run to recover the names (proposals 1 and 2).

**What it missed:** the tester's three notes. They are not failures, but no record yet sends them to a ticket. The pm's
next pick should take them up as notes from a merged ticket (AP-65 is the natural home), and that path already exists.

**Rules ignored or unclear:** `finish` step 1, "A failure is the build's to fix before the push". A failure that does not
come back on a rerun was treated as no failure (proposal 2).

Recurring from earlier retros:
- **Run the tests that name a changed file** (AP-60 proposal 1): held. That run is what exposed the flaky tests.
- **The reviewer quotes CI on the checked commit** (AP-69 proposal 3): held.
- **The tester's own broken versions** (AP-63 proposal 3): held.
- **A plan leaning on a maintainer decision's revisit line** (AP-60 proposal 2 and AP-55 proposal 3 in other forms):
  it came back in the plan, and the decider caught it in the same pass at no extra round. No proposal.
- **The private list is empty** (`02`, `07`, `16`, `17`): already waiting on the maintainer in
  `admin/requests/2026-12-14-private-list.md`. No proposal.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | The `pm` files a Bug, P1, "The worker pool's tests fail at random on a loaded server". Steps: run `nice -n 10 python3 -B infra/worker/test_pool.py` while another build runs. Expected: 178 pass. Actual: 3 fail, and a different set each run. Definition of Done: (a) the `git check-ignore` call in `infra/worker/pool.py` (line 462, `timeout=30`) takes its limit from `TIMEOUTS`, so the override in `AGENT_PERCENT_POOL_TIMEOUTS` reaches it; (b) the answer timeouts the tests set (`answer=3` and `answer=4` in `test_pool.py` lines 52 and 556) get a margin; (c) the suite passes three runs in a row on this server beside a busy process, and each change is seen to fail under the same load before it is made. Ranked before AP-65, which changes the pool and would meet these failures before every push. | `17` Evidence: `Ran 178 tests in 431.5s, FAILED (failures=3)`: `Placing.test_free_17_gib_need_6_is_placed`, `Record.test_a_lost_workers_job_resumes_on_another_from_the_last_state`, `Record.test_a_restart_finds_the_job_by_its_record` ("`git check-ignore` could not be run"). `15` After the build: 3 of 178 failed in 869 s under load, and a run alone passed in 445 s. `17` Findings: "They will make pre-push runs here fail at random." No open ticket is about this: AP-65 is the first real worker and no backlog ticket names the pool's tests. | ticket | ticket: AP-71 (Bug, P1, EPIC-06), ranked before AP-65. Not fixed here: the fix must first be seen to fail under load, which needs its own build. |
| 2 | `.claude/skills/finish/SKILL.md`, step 1: replace "A failure is the build's to fix before the push." with "A failure is the build's to fix before the push, even one that passes on a second run. Keep each failed test's name and message in the build record, not only the summary line." | `15` After the build: "Only its summary line was kept, so which three is not known", followed by "A second run alone ... passed all 178", and the push. `17` needed its own full run under load to name the three. The rule as written already forbade the push, so this only closes the reading that a failure that does not repeat is no failure, and it costs one sentence. | fix | accepted: applied on a process branch after this merge, with its own checks. |

## What was done

Read the ticket, the summaries and observations of all 18 records, the bodies of `15` (After the build), `16`, `17` and
`18`, `git log` of the branch, `.claude/rules/RULES.md`, `finish` step 1, the timeout constants and the
`git check-ignore` call in `infra/worker/pool.py`, the timeout strings in `infra/worker/test_pool.py`, the backlog's file
names, and the summaries of the retros of AP-60, AP-63 and AP-69, the last three closed tickets.

## Evidence

- Branch head `54aee8eb61be0b143c037b130b894a1b0851c3f0`, detached in this clone. The checks were on `8b259fc`. Commits
  since `e5feb03` on `main`: `c3000d8` (the pool), `b6316d2` (cut test requires one run), `789fa85` (build record),
  `7596090` (merge of `origin/main`), `8b259fc` (in review), `54aee8e` (checks).
- Tokens per record (`tokens_out`): 01 71781, 02 38339, 03 42823, 04 31537, 05 47039, 06 66304, 07 28155, 08 44916,
  09 30511, 10 38655, 11 156611, 12 139535, 13 37544, 14 124963, 15 353811, 16 31685, 17 48476, 18 73691; total
  1406376. Board stage (01 to 11): 641391.
- `infra/worker/pool.py` line 40 `ANSWER_SECONDS = 10`, line 61 `OVERRIDE = "AGENT_PERCENT_POOL_TIMEOUTS"`, lines
  461 to 462 `git check-ignore` with `timeout=30`, which is not in `TIMEOUTS`. `infra/worker/test_pool.py` line 52
  `TIMEOUTS = "answer=3,connect=3,call=10,rsync=10,tick=0.2"`, line 556 `answer=4`.
- `.claude/skills/finish/SKILL.md` lines 47 to 52: the step-1 test run and "A failure is the build's to fix before the push."
- `grep -ril 'flak\|timing\|under load' board/backlog board/todo board/in-progress`: AP-12, AP-20, AP-26, none about
  the pool's tests.

## Decisions and open points

- Proposal 1 needs the `pm` to file and rank the Bug. Proposal 2 is a tightening that the session can apply.
- For the `pm`: the tester's notes 1 to 3 in `18` need a home, most likely AP-65's Definition of Done.
- `11-pm.md` is board-wide work recorded in this kitchen. That only distorts AP-64's cost figure, so no proposal.

## Workflow observations

- For this retro, the summaries and the Workflow observations sections were enough for every stage except two parts:
  the build's After-the-build section and the review's Evidence.
