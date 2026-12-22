---
ticket: AP-67
stage: plan-decision
role: decider
result: approved-with-conditions
commit: e071736177a0431a352995af5bd06a324b6a79dc
model: opus
tokens_out: total 111054
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Approved, with eight conditions. The rule is right: two colons, refused unless the address lies in the first eighth of the
IPv6 space, which no network gives to a host. **The build waits for the maintainer**: the wider check sees three general
IPv6 ranges in the worker script that the answer of 2026-12-21 does not cover (condition 1). Two things the plan misses:
an address followed by a colon slips through, with three colons as well as two (condition 2), and two of its broken
versions are not texts that exist in the code (condition 3).

**What the maintainer must do:** answer the request of condition 1.

## The proposal

`runs/AP-67/01-plan.md`, cleared by `runs/AP-67/02-compliance-plan.md` with four conditions. I read it with the ticket,
`.claude/rules/RULES.md`, `CLAUDE.md`, the first paragraph of `.claude/skills/finish/SKILL.md`, `tools/check_private.py`
whole, the answered request `admin/requests/2026-12-18-worker-install-script-addresses.md`, the decision
`docs/decisions/2026-12-21-worker-script-address-exception.md`, line 186 to 200 of `infra/worker/install-worker.sh`
(addresses masked on screen), the four hooks of `.claude/hooks/` and `.claude/agents/tester.md` and `reviewer.md`. I did
not read the private list and did not run the check, which reads it.

## The plan's claims, checked

| Claim | Found |
|---|---|
| The pattern is used in one place, `Scan.found`, so every mode gets the change | true |
| Today's pattern refuses none of the forms F1 to F11; the planned rule refuses each | true, by my own prototype (Evidence) |
| Slices with a step, a time of day, a C++ name and a short hex-letter name pass | true, same prototype |
| The tree holds exactly two places the wider check refuses: the test-data line of `services/runner/test_show.py` and three ranges on line 192 of the worker script | true: 864 tracked text files, four findings, those two lines |
| A documentation address always has three colons or more | true: the range's first two groups are fixed |
| `install` affects only the clone it runs in | **only for a full clone.** It writes to `git rev-parse --git-path hooks`; in a worktree that is the main checkout's folder (condition 4) |
| `private_data.py` checks "a shell command's text" | **only of a `gh` command that sends text**, and the files it names. Other shell commands are not scanned for addresses (condition 3) |
| R16's and R19's broken versions ("the address kind off", "the hook passes `binary=True`") | **not texts in the code.** `Scan.text` has no such argument, and the hook never passes one (condition 3) |
| Nothing refused today passes afterwards | true: the allowance is bound to two colons, and three-colon matches are judged as today |

**A gap the plan does not name.** A match that ends in a colon does not parse, so it passes. An address followed by a
colon in prose ("the gateway was ... : up", without the space) is let through, today with three colons and after the change
with two. The same holds for an address directly after a colon (a key and its value with no space), because the look-behind
refuses a colon before a match. Both are seen in the prototype. The first is cheap to close and is a form the DoD names
("glued to punctuation"); the second is not cheap, because a match may not start inside a longer row of colons.

## Rulings on the open points

1. **The worker script's three IPv6 ranges need a request.** The request of 2026-12-18 did mention "their IPv6
   counterparts", and the maintainer's words ("be sure it does not reveal any personal details") suggest a yes. But the
   session asked the maintainer about "only those exact addresses", the four lines named did not include line 192, and the
   decision of 2026-12-21 says the values are eight and no ninth without the maintainer. Reading intent into an answer to
   widen a guard is exactly what rule 4 keeps for a person. The plan and compliance read it the same way.

   **What the request asks, in words:** the wider check will now see three general ranges on the IPv6 line of the worker
   script's egress rule: the unique-local range with prefix length 7, the link-local range with prefix length 10 and the
   multicast range with prefix length 8. They are the IPv6 counterparts the request of 2026-12-18 described, but they were
   not among the refused lines then, so the answer's eight values leave them out. They are ranges every network uses and
   no address of any machine. Options: (a) add exactly these three, each as a whole word, to the exception for that one
   file, which makes eleven values; (b) the maintainer changes that line of the script; (c) AP-67 stays unbuilt.
   Recommended: (a). Until the answer nothing changes: the three ranges pass today because the check does not see them.
   The request names the ranges in words only, never in pieces or plainly: after this ticket the check would refuse the
   request file itself.

2. **The first eighth, not the digits rule.** The first eighth is a set the address registry defines: no host can have an
   address there, so allowing it allows only what is known to be good, as the `finish` skill asks. The digits rule judges
   by how the text looks: it passes a decimal-looking global address (R9), which is a real host address, and refuses
   ordinary names of hex letters. The allowance is a constant network in the check, not the library's `is_reserved`, as
   the plan says.

3. **The form with nothing before the two colons passes.** Accepted. It is never a host address, and every slice that
   starts empty has that form. An IPv4 address after the two colons is refused by the IPv4 pattern (R12).

4. **The main checkout's hooks stay the old copy until `install` runs there.** Accepted, marked as the plan marks it. The
   old copy fails open, so CI is the guard in between; condition 7 says who closes it.

**Compliance's conditions** stand, with one narrowed: condition 2 allowed the rewrite of the test data to go ahead alone.
It does not: one rewritten line has no value on `main` by itself, and a half-built branch waiting for an answer is a
branch to keep in step for nothing. The whole build waits.

**Options weighed:** the digits rule (ruling 2); refusing every two-colon match and rewriting the slices (four places today,
and every future slice with a step refused; a list of slice shapes would be a list of what is bad); allowing networks with a
prefix everywhere (option (a) of 2026-12-18, which the maintainer did not choose). The plan's way is the narrowest.

## Conditions (B = the builder shows it in the build record, R = the reviewer checks, T = the tester checks)

1. **(before the build) The request is filed and answered first.** The session that carries this decision files
   `admin/requests/2026-12-22-worker-script-ipv6-ranges.md` from `docs/templates/human-request.md` (kind: loosening a
   guard), as ruling 1 words it, and sets `blocked_by: request/2026-12-22-worker-script-ipv6-ranges` on AP-67. Nothing is
   built, not even step 1, and `python3 tools/board.py move AP-67 in-progress` does not run, before the answer.
   - Answer (a): the plan runs as written, with eleven values and a new dated decision that supersedes the one of
     2026-12-21 and links the answer.
   - Answer (b): the maintainer's changed line is read whole by compliance; the values stay eight, R20 and P9 run against
     eight, no new decision is written.
   - Answer (c) or no: the `pm` decides what becomes of the ticket. No decider widens the exception.
2. **(B, R, T) An address followed directly by a colon is refused.** When a match ends in a colon and does not parse, the
   check judges it again without that colon, with every rule that applies to a match (the allowance, the exception). This
   only adds findings. New rows: R21, a two-colon address followed by a colon and a space; R22, the same with a
   three-colon address. Broken version for both: the second judgement removed. A slice followed by a colon still passes
   (P-row). An address **directly after** a colon stays not stopped: it goes into the plan's "Not stopped" table, the
   check's docstring under "What it does not find" and `tools/README.md`, covered by the compliance agent's reading; the
   build record asks the `pm` whether it wants a ticket for it.
3. **(B, R) Every broken version is a text that exists in the code**, replaced exactly and asserted once. R16 names the
   line of the `message` branch it changes. R19 becomes two rows, both with a `gh` command that sends text, in the form
   of the hook's tests that exist: R19a, the address in `--body`, broken by removing the two `scan.text("the command", ...)`
   calls of the hook (one version, two replacements, each asserted once); R19b, the address in a `--body-file`, broken by
   removing the `scan.content(...)` call. The plan's table and the build record say "a `gh` command that sends text", not
   "a shell command".
4. **(B) The live hook is tried in a clone of its own.** The ticket's clone is a full clone: `git rev-parse --git-dir` and
   `git rev-parse --git-common-dir` print the same folder, and the record shows both. Step 3 of the commit order runs in a
   throwaway `git clone` of the ticket's clone: `python3 tools/check_private.py install` there, `cmp` of the tool and the
   installed copy, a scratch file holding F1 written by the file tools or by a script that joins pieces (never with the
   address in a command line, which the stream shows), then `git add` and `git commit`, each alone. The commit must be
   refused; the throwaway clone is deleted either way, so a wrong pass never reaches the branch. `install` also sets the
   mode of the private list, as it does for AP-66; nothing reads it.
5. **(R) Compliance's second look reads the diff of `EXCEPTED` and every rewritten test text whole**: every new value in
   pieces, the rewritten example joined only at run time, nothing plain in any file, commit message or record.
6. **(T) The tester, by its own hand and in its own clone:** runs version 0 (the `IP6` line of 1d985de) against F1 to F11
   and R21; applies the broken versions for the repetition back to three, the allowance network widened to the first
   quarter, the allowance ignoring the number of colons, and the second judgement of condition 2 removed; runs P4 to P8
   against the built code; and repeats condition 4's live-hook case in a throwaway clone of its own. Hook cases are fed to
   `python3 .claude/hooks/private_data.py` from a file written with the file tools. No outside service is called. No command
   names the private list or the variable that adds a list for the tests: the privacy hook denies such a command, so the
   suites are run by their file, as CI runs them.
7. **(R) The close record names the main checkout's hooks.** After the merge, the session that owns the main checkout
   runs `python3 tools/check_private.py install` there and records the `cmp` of the tool and the installed copy. Until
   then the docstring and `tools/README.md` say that an older installed copy fails open for this change.
8. **(R, T) Every other user of the pattern keeps passing unchanged**: the suites of `tools/devstate.py`,
   `services/runner/test_show.py` and `infra/monitor/`, each run alone, and the whole-repository `files` and the
   `commits` over the branch, as the plan lists.

## Every item has a check before the merge

| Item | Check | Seen to fail on |
|---|---|---|
| 1 every two-colon form | R1 to R14, R21, R22 | version 0 and each row's broken version |
| 2 every way of running | R15 to R19b, per mode | version 0 alone, and each row's broken version (condition 3) |
| 3 what passes still passes | P1 to P8, the slice before a colon | each row's broken version |
| 4 no new exception | the diff shows no new path or line rule; P11 | P11's broken version |
| 5 worker script | P9, P10, R20 against the answer's values (condition 1) | their rows; without an answer, not built |
| 6 whole repository, CI | `files`, `commits` over the branch, every CI suite by hand | today's tree under the wider pattern (four findings, seen) |

All run in the tester's own clone with no network, no deploy and no heavy slot. The CI run itself is seen by the session
that merges, before it merges.

## Checked against the finish skill's first paragraph

- What it stops, what it does not and what covers that; a known good set allowed and the rest denied: yes, with
  condition 2 adding the colon cases to both sides.
- One row and one broken version per case, exact text asserted once, `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`, in a
  committed script: yes, once condition 3 replaces the two versions that are not texts in the code.
- No stop or fake step, so no stop counter; no limit promised; the pattern's cost is measured, not estimated.
- No new file read; no policy file.
- Proofs by the builder only: none. The live hook is tried again by the tester (condition 6).
- Steps that touch another checkout are marked: the main checkout's `install` (condition 7). Condition 4 keeps the
  build's own `install` away from it.
- Every command set here was given to each hook script of `.claude/hooks/` as a tool call and none refused it, and each
  fits the rules of the agent it is given to: the tester's commands make no outside call and write only in its clones.

## Evidence

A throwaway script outside the repository, with the old pattern, the planned one and the planned allowance; addresses
built from pieces and never printed. Counts of findings, old then new:

    F1 F2 F3 F5 F6 F7 F8 F9 F11              0 then 1 each
    after = and a quote                      0 then 1
    two colons, then a colon and a space     0 then 0     (condition 2)
    three colons, then a colon and a space   0 then 0     (condition 2)
    directly after a colon, two or three     0 then 0     (not stopped)
    slices, time of day, C++ names, loopback 0 then 0
    a four-letter hex name of value >= 2000  0 then 1     (the plan's named cost)

The same script over the 864 tracked text files at e071736 printed only file and line: three findings on line 192 of
`infra/worker/install-worker.sh` and one on line 485 of `services/runner/test_show.py`.

The thirteen commands of conditions 1, 4, 6 and 7 (`git rev-parse` twice, `git clone`, `install`, `cmp`, `git add`,
`git commit`, the seen-to-fail script, `--self-test`, `files`, `commits`, the hook fed from a file, the board move) were
each fed to `private_data.py` and `merge_email.py` as a Bash call: none denied. `show_checkout.py` sees only file edits,
`usage_guard.py` only the usage. One of my own commands was denied by the privacy hook because it named the variable for
the tests' extra list; condition 6 says so for the tester.

`python3 tools/check_private.py files` on this record was not run here, because it reads the private list. The record
writes no address, in pieces or plainly; the session that commits it runs the check.

## What would make me revisit

- The maintainer answers (b), (c) or no: condition 1 says what follows, and the decision of 2026-12-21 stands.
- The address registry gives any part of the first eighth to hosts.
- The check refuses ordinary text more than once for the named cost (a slice from 2000 up, a four-letter hex name), or
  a rewrite to avoid it shows up in a review.
- An address directly after a colon is found published: the not-stopped case then becomes a ticket of its own.
- The privacy hook starts scanning shell commands that do not call `gh`: R19's rows must then cover them.

## Workflow observations

- The plan's broken versions were mostly exact; two were described by their effect. A plan table that quotes the line it
  changes would catch that before the decider.
- `install` writing to the common hooks folder of a worktree is a trap for every ticket that tries the live hook; the
  retro may want it in the `finish` skill.
