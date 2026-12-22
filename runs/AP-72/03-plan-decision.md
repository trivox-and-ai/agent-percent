---
ticket: AP-72
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 4f404d38d02491aab98fffa31819ca7c6dd4a037
model: opus
tokens_out: total 117545
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Approved, with seven conditions. The rule is right: a colon that ends a key that cannot be a group of an address lets a
match start after it, and everything else is judged as today. **The build waits for the `pm`** to move item 5 into a
follow-up ticket and to put the pool's redaction into AP-65 (conditions 1 and 2). The plan's claim that "the one form
still not found" is the hex key is not quite true: a key followed by **two** colons and then an address is not found
either, and the plan must name it (condition 3).

## What was done

Read `.claude/rules/RULES.md`, `CLAUDE.md`, `docs/workflow.md` (stage 6, "The decider"), `.claude/skills/finish/SKILL.md`
whole (its first paragraph, and its rule for a change that makes `tools/check_private.py` refuse more: `commits
base..HEAD` with the new check at the plan, and a rebuild on `base` when a merge of `main` in the range brings a version
the new check refuses), the ticket, `runs/AP-72/01-plan.md`, `02-compliance-plan.md`, AP-67's `03-plan-decision.md`,
`04-build.md`, `07-test.md` row 20 and `08-close.md`, `tools/check_private.py` (docstring, patterns, `unsafe_ip`,
`address_at`, `whole_word`, `Scan.found`, `install`), `tools/README.md`, `infra/worker/pool.py` (`Redact`), AP-65's
ticket, `.claude/agents/tester.md` and the four hooks of `.claude/hooks/`. I did not read the private list. Nothing was
built or committed; one light process at a time.

Notation as in the plan: `G` a hex group of value 2000 or more, **A2** a host address with exactly two colons, **A3**
with three or more, **A8** with all eight groups. No address is written here, plainly or in pieces.

## The plan's claims, checked

| Claim | Found |
|---|---|
| `IP6` refuses a colon before a match, so `key:A2` and `key:A3` pass today | true (prototype: old 0) |
| `KEY` + `BODY` refuse K1, K2, K13, and a key after `=`, `,`, `;` and with no space after a YAML key | true (new 1 each) |
| `IP6.pattern` equals the look-behind plus `BODY.pattern` | true (asserted in the prototype) |
| A hex key before A2 or A3 is refused today, because key and address parse together; only a hex key before A8 passes | true (hex key A2, A3: old 1; A8: old 0, new 0) |
| A slice, a time, `std::vector`, a row of nine hex groups, a MAC after `mac:` still pass | true (0 and 0) |
| "That is the one form still not found" | **not true.** A key, **two** colons and an address (A2, A3 or A8) is old 0, new 0: `(?!:(?!:))` skips a colon followed by a lone colon, and the second colon is preceded by a colon. Condition 3 |
| An address followed directly by a colon **and a word** is named as not found | **not named anywhere.** AP-67's build record says it is in the docstring; it is not (`grep` of "a word" and "followed" in the check and `tools/README.md`: only the colon-alone form). A pre-existing gap, condition 3 |
| The timings are measured on this server, with the load named | true; under load 1.7 to 6.8, T1 at 1.60 and 1.85 (condition 4) |
| `install` in a worktree writes the main checkout's hooks | true (the skill says so; the plan runs it in a throwaway clone) |

## Rulings on the open points

1. **Item 5 leaves this ticket before the build.** The skill is plain: an item that only a run on the server after the
   merge can prove moves word for word into the Definition of Done of a follow-up ticket whose own work runs that check,
   and the plan is not approved while it holds one. AP-67's route (a condition, then a deploy record,
   `runs/AP-67/09-deploy.md`) predates that sentence in practice and is not taken. No open ticket is about installing the
   check (`grep` of `check_private.py install` over the open columns: only AP-72), so the `pm` files a new Task.
   Condition 1.
2. **A quote, a bracket, white space or the start of the text before the colon counts as a key** (K5, K9). The narrower
   rule passes `"ip":A2` and `]:A2`, which are what serialised data and log prefixes look like; a guard of a public
   repository allows the known-good and refuses the rest. The cost is two test lines whose joined value does not change,
   seen by the plan. Accepted; compliance's second look reads both rewritten lines whole (its note 4).
3. **The pool's redaction goes into AP-65, not into this ticket and not into a ticket of its own.** It is an existing
   gap, not made worse. AP-65 is the first ticket that prints a real worker's output through `Redact` and already changes
   `infra/worker/pool.py` and `test_pool.py`; this ticket changes neither, and `test_pool.py` fails at random until AP-71
   lands. A ticket of its own would be a second branch in the same file. The fix can reuse this ticket's `after_keys`,
   which the pool can load by name as it loads `IP6`. Condition 2.
4. **The form still not found.** The hex key before A8 is named honestly and its reason holds (a run of one to four hex
   digits cannot be told from a group). Two more forms are not found and must be named, with their reasons:
   a key, two colons and an address (refusing it would refuse a namespace path of hex-letter names, P6 and P7), and an
   address followed directly by a colon and a word (a match may not end before a colon that a word follows; pre-existing,
   with or without a key). Neither is closed here: closing the first loosens nothing but refuses C++ and Rust names, which
   needs its own plan; the second is outside the ticket's form. Condition 3.

**Options weighed.** Keys only (point 2, rejected). Folding the redaction into AP-72 (rejected: a second file, a flaky
suite, and the ticket's items do not name it). Closing `key::A` by letting a key end in two colons (rejected: P6's
broken version is exactly that, and it refuses ordinary names). Keeping item 5 as a condition of the close (rejected:
the skill forbids it).

## Conditions (P = the `pm` before the build, B = the builder shows it in the build record, R = the reviewer, T = the tester)

1. **(P, before `move in-progress`) Item 5 moves.** The `pm` files a Task, light, `blocked_by: AP-72`, whose Definition of
   Done is item 5 word for word ("After the merge, the main checkout installs the new check (`python3
   tools/check_private.py install`), and the record shows the installed copy equal to the committed one"), and replaces
   item 5 of AP-72 by a line naming that ticket. Its work touches the main checkout, which it marks.
   `python3 tools/board.py move AP-72 in-progress` does not run before this is committed.
2. **(P, in the same run) The pool's redaction joins AP-65** as one Definition-of-Done item: a printed line with a key, a
   colon and an address directly after it (two colons and three or more) is redacted by `Redact`, with a test in
   `infra/worker/test_pool.py` seen to fail before the change. AP-72 does not wait for AP-65.
3. **(B, R) What is not found is named, all of it.** The plan's "Not stopped" table, the docstring's "What it does not
   find" and `tools/README.md` name: the hex key before an address when the two do not parse together; a key followed by
   two colons and an address; an address followed directly by a colon and a word. Each with the reason given in ruling 4.
   Item 3's `grep` for the old sentence still must find nothing. The reviewer reads both texts against this list.
4. **(B, T) The time bound is judged this way.** T1 to T6 exactly as the plan fixes them, `base`'s check and the new one
   interleaved, **at least three pairs per input**, one process at a time, the load (`uptime`) written beside each pair.
   An input passes when the median of its ratios is 2.0 or less. The plan's other reading, "measured on an idle machine",
   is not taken: this server is shared and its idleness can be neither arranged nor shown. The plan's fallback (a
   look-ahead `(?=[\w.-])` before the key's first look-behind) may go in from the start: it changes no result, since the
   first alternative needs one of those characters anyway; if it goes in, the broken versions and the drift test quote
   the final text. If any median is above 2.0 after the fallback, the build stops and the plan comes back to me; "the plan
   says why" is not written after the fact. The N inputs are recorded, not judged. A run longer than the command timeout
   runs detached and writes its exit code to a file.
5. **(B) The live hook, marked.** Step 3 runs as planned in a throwaway `git clone`. **Marked as touching a folder other
   than the ticket's:** `install` also creates the private list's folder and an empty list with its help text when they
   are missing, or sets the list's mode; it reads nothing. This is the builder's extra evidence, not the item's proof.
6. **(B) The merge of `main` before the push.** Before it, and again after it, `python3 tools/check_private.py commits
   base..HEAD` with the new check; if the merge brings a version the new check refuses, the branch is rebuilt on `base`
   under a new name, never force-pushed (the skill). `infra/worker/test_pool.py` is run alone as step 4 lists; a failure
   there keeps its name and message in the build record, as the skill asks, whatever its cause.
7. **(T) The tester, by its own hand, in copies of its own clone:**
   - version 0 (`git show base:tools/check_private.py` into a copy) against K1, K2, K5a, K9a and K13: each passes there,
     and is refused by the built check;
   - three broken versions applied by hand: the key's second alternative removed (K5a let through); the key's
     `(?![0-9a-f]{1,4}:)` removed (the row of nine hex groups refused); `(?!:(?!:))` becomes `(?!:)` (K13 let through);
   - every mode without installed hooks: a scratch file holding K1 added and `python3 tools/check_private.py staged`; a
     message file and `python3 tools/check_private.py message <file>`; a scratch commit and `python3
     tools/check_private.py commits HEAD~1..HEAD`; the push mode fed a line from a file; the privacy hook fed a `gh`
     command that sends text from a file (`python3 .claude/hooks/private_data.py < <file>`), each refused;
   - P1 to P8 against the built check;
   - the timings of condition 4, with its own three pairs.
   Every input is written by the Write tool or by a script that joins pieces; no address stands in a command line. No
   command names the private list or the tests' extra-list variable (the privacy hook denies both). No `install`: it
   writes outside the clone, which the tester's rules forbid.

## Every item has a check before the merge

| Item | Check | Seen to fail on |
|---|---|---|
| 1 refused in every mode | K1 to K19 by the committed script; condition 7's modes by the tester | version 0 and each row's broken version |
| 2 what passes still passes | P1 to P11; `files`; `commits base..HEAD`; `commits` over each open branch | each P row's version; `files` over `main` without the step-1 rewrite (seen at the plan) |
| 3 docstring and README | `grep` for the old sentence; the reviewer reads both against condition 3 | the sentence is on `main` |
| 4 times | condition 4, by builder and tester | the plan's own figures under load |
| 5 install after the merge | moved to the follow-up ticket (condition 1) | that ticket's own check |

No item needs a deploy, an outside call or the heavy slot.

## Checked against the finish skill's first paragraph

- What it stops, what it does not and what covers it; a known-good set allowed, the rest refused: yes, once condition 3
  names the two unnamed forms.
- One row and one broken version per case, exact text asserted once, a committed script reading `base`, `python3 -B` and
  `PYTHONDONTWRITEBYTECODE=1`: yes.
- No step is stopped or faked; no stop counter needed. No new file is read; no policy file.
- The one promised limit (time) lists what grows and feeds it; its figures are measured here, under named load, and
  judged by condition 4. No figure is an estimate.
- A check per item that the tester can run in its own clone; the item that only a run after the merge can prove leaves
  first (condition 1).
- The steps that touch another checkout or folder are marked: the follow-up's `install` (condition 1) and the private
  list's folder (condition 5).
- `commits` with the wider check was run at the plan over this branch and the two open branches; no rebuild is needed.

## Evidence

A throwaway script outside the repository (deleted afterwards; it printed counts only) imported the patterns and
functions of this clone's check without building a `Scan`, so the private list was not read. Counts of findings, old then
planned:

    K1, K2, K13                                    0 then 1 each
    a key after =, after a comma, after ;          0 then 1 each
    a YAML key with no space                       0 then 1
    a key, two colons, then A2, A3 or A8           0 then 0      (condition 3)
    a hex key before A2, before A3                 1 then 1
    a hex key before A8                            0 then 0      (named by the plan)
    a key, A2, a colon and a word                  0 then 0      (condition 3)
    std::vector, a slice, a time, nine hex groups,
    a MAC after mac:                               0 then 0

Every command set in conditions 1 and 4 to 7 (the board move, `files`, `commits base..HEAD`, `commits` over an open
branch, both seen-to-fail scripts, `--self-test`, the test files, `test_pool.py`, `git rev-parse` twice, `git clone`,
`install`, `cmp`, `git add`, `git commit`, `git show base:...`, the `grep`, the `staged`, `message`, `pre-push` and
`commits HEAD~1..HEAD` modes, the privacy hook fed from a file, a timing script) was fed to `private_data.py` and
`merge_email.py` as a Bash call: exit 0 from both, every one. The harness was seen to deny: a commit with the hooks
switched off was denied by `private_data.py` and a merge without an author address by `merge_email.py` (exit 2 each).
`show_checkout.py` sees only file edits, `usage_guard.py` only usage.

`python3 tools/check_private.py files` with this record in the tree: exit 0 (it warns that the private list is missing
or empty here, as known). The record writes no address in any form.

## Decisions and open points

The rulings above. Nothing goes to the maintainer: no rule is loosened, nothing costs money.

## What would make me revisit

- The builder's or tester's median ratio for any of T1 to T6 is above 2.0 after the fallback (condition 4).
- A hex-letter name, a time or a slice in the repository or an open branch is refused by the new line: the key rule is
  then wider than ordinary text allows.
- An address in the `key::A` form or followed by a colon and a word is found published: each becomes a ticket of its own.
- The `pm` finds AP-65 the wrong home for the redaction (for example AP-65 is cancelled or split): the item then needs a
  ticket of its own before AP-65's work would have reached it.
- `install` stops creating the private list, or starts reading it: condition 5's mark changes.

## Heavy slot

None. Every step is light (no browser, container or show). The timings are long single processes (T3 near a minute each
under load) and run one at a time beside whatever holds the heavy slot.

## Workflow observations

- AP-67's build record says the form "followed directly by a colon and a word" is named in the docstring; it is not. A
  claim that a text says something is cheap to check with `grep`, and the reviewer of AP-67 did not.
- The plan measured under load 1.7 to 6.8 with two pairs; a median of three pairs is the least that makes a ratio near
  the bound mean anything on a shared server.
