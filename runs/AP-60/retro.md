---
ticket: AP-60
stage: retro
role: supervisor
result: done
commit:
model: opus
tokens_out: total 68001
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The product came through in one round of checks, but the ticket cost 1171797 recorded tokens. Two avoidable pieces cost
about 182000 of them: a build that only found the plan out of date (93345), and a CI fix after the build (88723). The
build's own tests passed, but a CI test that was already in the branch failed: `test_board_lag.py`, which patches the
page by exact text. The build never ran it.

| Stage | Assessment |
|---|---|
| Product review and board checks (`01` to `03`, 123428) | Good. The pm understood the maintainer's four sentences and moved AP-31's item without weakening it. It also saw the "nothing in progress on `main`" gap, which became AP-61. The board review found one stale line in `STATUS.md`. |
| Plan (`04`, 140479) | Sound and complete, with broken versions for every check and a contrast table that the decider recomputed exactly. It was written on 2026-12-17 against AP-25's *approved plan*, five days before AP-25's code merged. |
| Compliance at the plan (`05`, 32641) | `clear`, with three notes that the build followed. |
| Plan decision (`06`, 111407) | Earned its cost: it overruled where the bar goes and gave the stale state an expiry. Its first revisit line was the one that came true. |
| pm pick (`07`, 64648) | Right. Its ticket comment told the builder to compare the decision with AP-25 and AP-61 as merged before building. But it gave that comparison to the builder (proposal 2). |
| Build, blocked (`08`, 93345) | Correct behaviour: it found three changes of meaning, built nothing and sent them to the decider. All of its value was a comparison that the decider then did again. |
| Plan decision again (`09`, 106786) | Earned its cost. It rechecked all three points ("The build record is right" three times), made three clear rulings, added a set test between the page and `STAGES` so the next drift fails a check, and checked its commands against `tester.md` (AP-69 proposal 2 held). |
| Build (`10`, 378586: 289863 build and 88723 after CI) | Thorough: 31 light and 6 browser broken versions, and it re-measured D on today's `main` instead of trusting old findings. It ran only `test_show.py` and `test_devstate.py`. `test_board_lag.py` had been in the branch since merge `e116353` (13:24), before the build started (13:29). So "the merge of `main` came after them" in its After-CI section is wrong (proposal 1). Its sweep for other members of the kind, after CI, was good. |
| Compliance (`11`, 28415) | `clear`. It gives CI only as "success", with no run number. |
| Review (`12`, 47083) | `merge`. It re-ran the browser checks in the heavy slot after the tester, as `finish` step 2 says, and answered every revisit line. It found a teardown race in the ticket's own `browser_run.py`. To run that script it had to create a `main` ref in its clone (proposal 4). |
| Test (`13`, 44979) | `pass`. It applied its own mutations, so AP-63 proposal 3 held, and said plainly that the browser re-run was not its job. CI is given as "success (from the prompt)". |

**What the review caught that the build should have:** nothing of the product. CI caught the `board-lag` break, which the build
should have caught (proposal 1).

**What it missed:** nothing found.

**Rules ignored or unclear:**
- `finish` step 1 says each checker's prompt "names the CI run and its conclusion". Compliance and the tester got only the
  conclusion, as in AP-63. The reviewer quoted run 51078586543. The rule is clear, so there is no proposal.
- No rule tells a builder which tests to run beyond its plan's. A plan written before another ticket added a test that
  reads the same file cannot name that test.

Recurring from earlier retros:
- **Merging `origin/main` breaks a test** (AP-61, caught locally in 2df5baa): it came back in a new form, caught only by CI.
  Proposal 1.
- **A plan whose facts come from another ticket's record** (AP-55 proposal 3, revisit lines): the revisit line worked, but
  it was checked by the most expensive agent first. Proposal 2.
- **CI on the checked commit** (AP-66, AP-69 proposal 3): held for the review. Compliance and the tester still give only
  the conclusion.
- **The tester's own steps** (AP-63 proposal 3): held.

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/skills/finish/SKILL.md`, step 1: after "run `python3 tools/board.py validate`." add "Then run every tracked `test_*.py` that names a file the branch changed (`git grep -l -F -e <file name> -- '*test_*.py'` for each path in `git diff --name-only base...HEAD`), and not only the tests the plan names. A failure is the build's to fix before the push." | `10` After CI: two `test_board_lag.py` cases failed on PR #73 (`0 != 1` on `old.count(state)`). That cost 88723 tokens and a CI round (13:56 to 14:10). `git log` shows that the file reached the branch in `e116353` at 13:24, before the build. `test_board_lag.py` line 32 names `services/web/live/index.html`, the file the build rewrote, so the grep finds it. The builder's own sweep after CI used this grep ("Only `test_board_lag.py` matched"). AP-61's retro recorded the same kind of break after a merge of `main`. | fix | accepted: applied on a process branch after this merge, with its own checks. |
| 2 | `.claude/agents/pm.md`, after the paragraph "**The work goes on.**", add: "When the ticket you name has a decided plan, and a ticket named in that decision's "What would make me revisit" has merged since, name `plan-decision` as its next stage, so the decider checks those lines against the merged code. Do not give that check to the builder." | `07` comment: "The builder first compares the decision's first revisit line with AP-25's state file as merged ... if either differs in meaning, the decision goes back to the decider". `08` (opus, holding the heavy slot) spent 93345 tokens, built nothing and ended `blocked`. `09` then made the same comparison again: its Evidence ends each point with "The build record is right". One decider pass would have done both. | fix | accepted: applied on a process branch after this merge, with its own checks. |
| 3 | `tools/check_private.py`, `Scan.content`: for data that starts with the PNG signature, scan the text chunks (`tEXt`, `iTXt` and `zTXt`, decompressed) and `eXIf` instead of every printable run of the file. Add a test with an address in a `zTXt` chunk (which the scan misses today) and one whose `IDAT` holds an `@` run by chance. | `10` Evidence, "Privacy": the scan refused `lab-1280.png` as "an email address" because "the compressed pixel data happened to hold one with an `@`". The builder recompressed the image data until the scan passed. A guard that refuses by chance teaches agents to reshape files until it passes. The change scans less of `IDAT` but more of compressed metadata, so it changes a guard, and the maintainer decides. | maintainer | request: `admin/requests/2026-12-22-private-check-png-chunks.md`. Not applied. |
| 4 | `.claude/skills/finish/SKILL.md`, the paragraph on broken versions: after "The build applies the broken versions by a script committed with the change." add "A script that compares with the old code reads the ref `base`, which every checker's clone has (step 2), never `main`." | `12` What was done: "The run needed a local ref `main` in my clone, which I made in my own clone as setup." `runs/AP-60/browser_run.py` lines 224 and 226 read `main:` and `rev-parse main`. The clone commands in step 2 create only `base` and remove `origin`. | fix | accepted: applied on a process branch after this merge, with its own checks. |

## What was done

- I read the ticket `board/in-review/001-AP-60.md`, the summaries of `01` to `13`, and then the Decisions, Findings and Workflow
  observations of `08` to `13`, plus the Evidence of `08` and `09`.
- `git log 8516277..HEAD` (the branch since its last merge base on `main`), with commit times. I also read the history of
  `infra/prod-server/test_board_lag.py` and the diff of each merge from `main`.
- `.claude/rules/RULES.md`, `.claude/skills/finish/SKILL.md` (first paragraph and steps 1 and 2), `.claude/agents/pm.md`, and
  `tools/check_private.py` (`Scan.found`, `Scan.content`). Also the `run:` lines of `.github/workflows/ci.yml`.
- The retros of the last three closed tickets: AP-63, AP-69 and AP-55.

## Evidence

- Tokens by record (`tokens_out`): 57265, 30043, 36120, 140479, 32641, 111407, 64648, 93345, 106786, 378586, 28415,
  47083 and 44979, which sum to 1171797.
- `git log --format='%h %ad %s'`:
  - `e116353 13:24 Merge ... origin/main`, then `968bd62 13:26 build blocked` and `bf5fcff 13:29 decider revisits`;
  - `7df1c6e 13:55 feat(AP-60)`, then `1b73677 13:56 Merge`, `de20963 14:10 fix(AP-60): board-lag tests`, and
    `de374a4 14:26 checks`.
- `git log -- infra/prod-server/test_board_lag.py`: `d40f885` (AP-63, 12:53), then `de20963`. `git diff --stat e116353^1
  e116353` lists `test_board_lag.py`, so the file was in the branch before the build.
- `infra/prod-server/test_board_lag.py` line 32: `INDEX = ROOT / "services" / "web" / "live" / "index.html"`.
- `tools/check_private.py` `Scan.content`: a file with a NUL byte is scanned as `re.findall(rb"[\x20-\x7e]{8,}", ...)`
  over the whole data, pixel chunks included.
- `.claude/skills/finish/SKILL.md` step 2 clone commands: `fetch ... refs/remotes/origin/main:refs/heads/base` and
  `remote remove origin`. There is no `main` ref.

## Decisions and open points

- The teardown race in `runs/AP-60/browser_run.py` (`12`, finding 1) is in a script of this ticket's alone, and no shared
  browser model has the same code (`grep "processes of the run left"` finds only this file), so there is no proposal.
- No deletion is proposed: no rule was read in this ticket's records that bought nothing.

## Workflow observations

- Planning ahead on the light line, against another ticket's approved plan, cost one round trip here (`08` and `09`,
  200131 tokens together). This is a known price of running plans in parallel. Proposal 2 makes it one decider pass instead
  of two agents.
