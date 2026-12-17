---
ticket: AP-33
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 887f2d1598722e5ed30a63455fd5e015968200a5
model: opus
tokens_out: total 94489
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Approved, with twelve conditions. The design does what the ticket and the three CV decisions of 2026-12-15 ask. It
keeps every value outside the repository, and every check but the screenshots can be run by a tester in a clone of its
own. Before the first build commit, the `pm` writes the follow-up ticket that takes the two deploy-only items word for
word. One flaw in the plan has to be fixed in the build. The plan's own example file would be refused: the "7 or more
digits" rule drops spaces and dashes, so `"when": "2021 - 2026"` becomes eight digits. Every CV has dates like that,
and the strict file would then hide the whole real CV. Condition 3 fixes the rule with cases that must pass and cases
that must be refused.

The four questions:

1. **Who fills the folder: a session the maintainer allowed, in the follow-up ticket, not the maintainer by hand.** On
   2026-12-15 the maintainer gave the specification for this server and said sessions may use it locally, "only avoid
   putting them in git" (`docs/decisions/2026-12-15-cv-content-stays-local.md`, condition 2). The maintainer has
   called the CV a showstopper, so waiting for them to type a JSON file costs the most and protects nothing more. The
   session works under condition 10. The maintainer's look in a browser is welcome but does not gate the ticket.
2. **One unknown key, or any broken rule, hides the whole CV. The file stays strict.** An allow-list that drops what
   it does not know would publish a file nobody has fully checked. A strict one fails visibly, and the checker
   (`cv.py check`) names the place of the fault without its value. A strict reader is also safer against a slip in the
   file, such as a field holding the phone. The cost is a placeholder after a typo. The checker and the follow-up's
   `cv.py check` step catch that before a visitor does. This holds only if the rules accept ordinary CV text, which is
   why condition 3 is needed.
3. **The build may run as light work beside the heavy slot.** The new module, the two paths, the markup and script,
   and every test in `test_show.py` start no container and no browser
   (`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`). Only the screenshots and the tester's look at 1366
   and 390 px need the heavy slot. Light does not mean "at any time". AP-21 changes the same two files (`index.html`,
   `test_show.py`), so the build starts only from a `main` that already has AP-21 (condition 1). AP-46, the next heavy
   job, touches `infra/`, not these files, so the light build may run while AP-46 holds the slot.
4. **Links in the CV text stay plain text.** Each link is an outside address that no review has seen. It would also
   need a scheme allow-list (no `javascript:`) and the CSP and fake-DOM tests would grow. The two contact links are
   enough for now. A field for project links can come later with its own allow-list and decision.

## What was done

Read `CLAUDE.md`, `RULES.md`, `docs/workflow.md`, the first part of `.claude/skills/finish/SKILL.md`, the ticket,
`runs/AP-33/01-plan.md`, `runs/AP-33/02-compliance-plan.md`, the three CV decisions of 2026-12-15 and
`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`. Read these in ranges: `services/web/live/serve.py`
(`do_GET`, `answer`, how `board.py` is loaded), `services/web/live/check.py` (`KNOWN_PATHS`, its prints),
`services/web/live/index.html` (the CV section, the script blocks, `show()`), the patterns at the top of
`tools/check_private.py` and the class list of `services/runner/test_show.py`. Also read the CI workflow, AP-46's
Definition of Done, `STATUS.md` line 47, and how the branch relates to `main`. Nothing was run but `git` and `grep`.
The private folder and `credentials/` were not opened.

## Evidence

- The plan's references hold. `serve.py` loads `board.py` by its path and answers through `answer()`, which sends
  `no-store`, `nosniff` and a CSP whose `default-src` is `'self'` (`img-src` therefore too). `check.py` has
  `KNOWN_PATHS` and `OTHER_PATHS`. `check_private.py` has `ADDRESS`, `PHONE`, `INVISIBLE` and `HARMLESS`, and
  importing it does nothing but look up a path. `test_show.py` has `Server`, `Parts` and `Screens` and a node
  fake DOM (class `LabPage`). CI runs `test_show.py` on `ubuntu-latest`, which has `node`. `STATUS.md` line 47 names
  the private list as open.
- **The digit rule is wrong.** `PHONE` in `check_private.py` only matches numbers that start with `+`, which is why
  the plan adds a 7-digit rule. That rule, as written, refuses `2021 - 2026`, `2010-2014`, `2026-12-15` and
  `03.2021 - 05.2026`. The first is in the plan's own example.
- **The branch is not on `main` yet.** The plan sits on `f712902`. That commit and two `pm` commits before it
  (`8098534`, `f1261cc`) are on `agent/pm-cv-lab-first`, which is not merged into `main` (`5a8b0cb`). Those commits
  include the AP-33 ticket text that made it P1.
- **The history scan.** Row 2 scans `main..HEAD`. A tester's clone calls `main` `base`, and CI checks out shallow, so
  a range scan inside `test_show.py` would break in one place or the other.
- **The FIFO case.** Broken version 1d(ii) makes the reading thread block for good. If nothing frees it, the test
  suite hangs instead of failing.
- **Order of AP-21, AP-46 and AP-25.** On this branch AP-21, AP-25 and AP-46 are in `backlog`, AP-27 is done, and
  AP-46's items are about `infra/` and the deploy timers. `STATUS.md` line 19 (from the `pm`) gives the heavy order
  AP-21, AP-46, AP-25, AP-33, with AP-33 "before AP-25 if its plan is approved first". That condition is met now.

## Decisions and open points

**Options considered.** For question 1: the maintainer fills the folder (the plan's default), or an allowed session
does. For question 2: strict, or drop what is unknown. For question 3: wait for the heavy slot, or build light now. For
question 4: plain text, or links with an allow-list. The choices and reasons are in the summary.

**The follow-up ticket.** The `pm` writes it before the first build commit (condition 2). It is a Task, P1,
EPIC-05, `ui: yes`, `blocked_by: AP-33, AP-46`. Its Definition of Done is exactly these three items:

- [ ] The CV screen shows the content of the maintainer's private specification, as text, with the LinkedIn link, the
      GitHub link and the email address as contact; no phone number and no pictures
      (`docs/decisions/2026-12-15-cv-no-phone-no-images.md`) (moved word for word from AP-33)
- [ ] The live page reads the CV from the server's private folder: on the server, `/cv/text` answers `ready` and
      `cv.py check` says both files are good; the record states counts (sections, entries) only, never content. (moved
      word for word from AP-33's plan)
- [ ] No content of the CV, no contact value and not the private folder's name is in the repository, a run record, a
      commit message or a terminal on the stream, and the record says how this was checked
      (`docs/decisions/2026-12-15-cv-content-stays-local.md`)

The third item is added by this decision, because filling the folder is where content could leak. Its work runs under
condition 10.

**Conditions** (T = for the tester; the reviewer checks the others):

1. **Order.** First `agent/pm-cv-lab-first` reaches `main` through its own pull request. Then AP-21 is merged. Only
   then does the AP-33 build branch start, from that `main`. Bring the plan, compliance and decision records across by
   cherry-pick or rebase, never by merging another unmerged branch. Re-read `index.html`, `test_show.py` and
   `check.py` against `f712902` and leave AP-21's header as it is. If AP-21 is still in its checks, the build waits.
2. **The follow-up comes first.** The `pm` creates the ticket above before `board.py move AP-33 in-progress`. AP-33's
   third DoD item stays in its text, marked "moved to AP-n". The reviewer finds that key on the board.
3. **(T) The digit rule.** Every string that passes `cv.json`'s rules must reach the page whole. Build the rule so
   that `2021 - 2026`, `2021-2026`, `1998 - 2003, 2019 - 2026`, `03.2021 - 05.2026`, `03/2021`, `2026-12-15` and
   `Python 3.12` are accepted. It must refuse `123 45 67`, `(030) 123-4567`, `030.123.4567`, `0301234567` and
   `8 800 555 35 35`. Each is its own sub-test, and the plan's own example file passes `cv.py check`. Each of the five
   refusals gets its own broken version in `seen_to_fail.py`, in addition to (vi).
4. **(T) Every email form is refused.** `cv.py` refuses any `ADDRESS` match in a CV string, and `HARMLESS` is not
   applied there: an `example.com` address is refused too. Add a sub-test with one, and a broken version that applies
   `HARMLESS`.
5. **(T) Made-up values.** Join them at run time. The email uses a top-level domain that is not delegated (for
   example `.zz`), so it is nobody's address, and `HARMLESS` does not match it. The phone uses a range set aside for
   fiction. The same values go into the screenshots.
6. **(T) No hang.** The FIFO case and its broken version run the reader in a daemon thread with a client timeout. The
   test's clean-up opens the FIFO for writing so a blocked reader is freed. The broken version fails the suite within
   the limit; it does not hang it. The build record gives the measured time of the FIFO answer and of the good path on
   this server. If the 2 s limit is less than ten times the slower of the two, the record raises it and says why.
7. **(T) The history scan is a command, not a unit test.** Item 2's history scan is run by the builder and the tester
   as `python3 tools/check_private.py commits base..HEAD`, with the made-up values in `AGENT_PERCENT_PRIVATE_MORE`.
   Its output goes into the record. Item 7's commit refusal stays a unit test in a temporary repository of its own.
   The unreadable-folder case asserts that it is not running as root, and fails if it is.
8. **(T) Screenshots.** In the heavy slot, after AP-46 and before AP-25, the tester runs alone first, as the finish
   skill says for files in `runs/AP-33/`. It starts a page server of its own on its own port, with `AGENT_PERCENT_CV`
   naming a scratch folder of made-up content outside every clone. It takes `cv-1366.png` and `cv-390.png`, runs the
   390 px checks of row 12 and the broken `min-width` rule, and commits its record and the files. Compliance and
   review then start on that commit. It never uses the live page.
9. **Fault lines.** The server's and the checker's fault lines are built only from fixed words and field places.
   Never format an exception into them: an `OSError` text carries the path. Row 9's capture feeds the unreadable folder
   and the dangling link as well.
10. **Rules for the session that fills the folder** (follow-up ticket; binding on that ticket's plan):
    - It writes `cv.json` and `email.txt` straight into the folder. Nothing goes into a clone, a scratch folder inside
      a repository, or a commit.
    - Its terminal shows no content. It never `cat`s the files and never puts a value on a command line. `cv.py check`
      is the only output it reads.
    - It takes only the text that the specification marks for the CV, in the maintainer's words, and adds nothing.
      Leave out the phone, pictures, a home address, a date of birth, family, and anything the specification does not
      put on the CV. If the specification asks to show such a fact, the session files an admin request and does not
      decide it.
    - Its run record gives counts only.
    - Setting `AGENT_PERCENT_CV` in the page's settings file and restarting the page touch the live service. They are
      marked steps, written for the agent's shell, that never print the file. If the session may not change that file,
      the ticket files a request and waits for it.
11. **Glyph table.** The glyphs are written fresh or come from a source whose licence allows reuse, and the build
    record says which (compliance note 1).
12. **(T) The tester also checks compliance note 4:** no contact value in `seen_to_fail.py` or in the screenshots'
    record, and `STATUS.md` still naming the private list as open (DoD item 10).

**What would make this decision be revisited:** a real CV that `cv.py check` refuses for a rule that ordinary CV text
breaks, which would show the allow-list is too tight; or AP-21 not merging. In the second case the build re-plans
against `main` as it is.

## Workflow observations

The plan's test table made this decision quick to check. The one flaw it had was in a rule's wording, not its intent.
Putting the plan's own example through its rules would have caught it. A plan with a strict input format could run
that check before it is proposed.
