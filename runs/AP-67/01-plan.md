---
ticket: AP-67
stage: plan
role: developer
result: done
commit: 1f0eae6351fee820fd2a7306f11bc0216fe42a5e
model: opus
tokens_out: total 105526
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The address pattern accepts two colons as well as three to seven. A match with exactly two colons passes only when it is
an address no network gives to a host (the first eighth of the IPv6 space, which also holds every Python slice with a step);
every other two-colon address is refused, in every mode. The worker script then shows three general IPv6 ranges that the
maintainer's answer does not name, so **a new request must be answered before the build** (open point 1).

## What was done

Read: `.claude/rules/RULES.md`, `CLAUDE.md`, the ticket, `.claude/skills/finish/SKILL.md` (this plan is checked against its
first paragraph at the end), `tools/check_private.py`, `tools/tests/test_check_private.py`,
`tools/tests/seen_to_fail_private_exception.py`, `runs/AP-66/01-plan.md`, the answered request
`admin/requests/2026-12-18-worker-install-script-addresses.md`, the decision
`docs/decisions/2026-12-21-worker-script-address-exception.md`, line 183 to 200 of `infra/worker/install-worker.sh`, and the
other users of the pattern (`services/runner/agent/agent.py`, `tools/devstate.py`, `infra/monitor/monitor.py`,
`.claude/hooks/private_data.py`, the CI workflow). Nothing is built. Two throwaway scripts outside the repository gave the
results marked "seen" below.

Notation. This record is checked by the wider check too, so it never writes a refused address. `G` stands for one group of
one to four hex digits whose value is 2000 (hex) or more, such as the link-local group; `n` for a short decimal number.
Ranges are named in words or written in pieces with a space, as the check does with its own values.

## The rule

**What it must stop.** An IPv6 address written with exactly two colons that a host can have, in these forms (the DoD's list):

| Form | Shape |
|---|---|
| F1 alone | `G::G`, e.g. a link-local host |
| F2 network without host | `G::` |
| F3 with a prefix | `G::G/n` |
| F4 network with a prefix | `G::/n` |
| F5 in brackets with a port | `[G::G]:n`, also inside a URL |
| F6 with a zone | `G::G%name` |
| F7 brackets, URL-encoded zone and port | `[G::G%25name]:n` |
| F8 upper case | F1 in capitals |
| F9 decimal-looking global | `n::n` with the first number 2000 or more |
| F10 unique-local, multicast, global | F1 with a group from each of those ranges |
| F11 glued to punctuation | F1 after `=` or `(` and before `,` or `)` |

**What it allows, and why it is known to be good.** Exactly what passes today, plus one thing:

- loopback, unspecified, the IPv4 broadcast and the documentation ranges, as today (unchanged code);
- **new:** a match with exactly two colons whose address lies in the first eighth of the IPv6 space (prefix `::/3`). The
  registry of the address space marks all of it as reserved by the IETF; no network gives a host an address there. Every
  Python slice with a step (`[n::n]`, `[::n]`, `[n::]`) falls in it while its first number is below 2000, and so does a C++
  or Rust name of hex letters with a first part of three letters or fewer. The test is written as a constant network in the
  check, not as `is_reserved` of the library, whose list differs between Python versions.
- The allowance is bound to two colons. A match with three or more colons in that eighth is refused as today, so nothing
  that is refused today passes after the change.

Everything else that parses as an address is refused. A word that does not parse (a time of day, a MAC address) is not an
address and passes, as today.

**Not stopped, and what covers it instead.**

| Not stopped | Why | Covered by |
|---|---|---|
| `::G` and any two-colon form in the first eighth | no host has such an address; refusing it would refuse every slice | the reason above; the compliance agent reads for addresses in context |
| an IPv4 address after two colons | the IPv6 part is in the first eighth | the IPv4 pattern refuses the IPv4 part (row R12) |
| an address in pieces, split over lines, encoded, in a picture, in a file with a NUL byte | as before this ticket | the compliance agent |
| an address directly after a colon (a key and its value with no space), with two colons or more; added by condition 2 of `03-plan-decision.md` | a match may not start inside a longer row of colons | the compliance agent; the docstring and `tools/README.md` say so |
| a clone whose installed hooks are older | an old copy sees less: it fails **open**, unlike AP-66's change | CI runs `files` and `commits` on every pull request; the commit order below installs the new copy |

**Cost, not gap.** A slice that starts at 2000 or more, or a hex-letter name whose first part is four letters of value 2000
or more, is refused. None is in the repository (seen); such text is rewritten, never excepted.

## Every way the check runs

The pattern is used in one place, `Scan.found`, so every mode gets the change; each still needs its own test (DoD item 2).

| Mode | What reaches `found` | Note |
|---|---|---|
| `staged` (pre-commit, pre-merge-commit) | staged file contents, file names | |
| `commits` (CI, pre-push) | every file version a range adds, file names, commit messages, tag messages | |
| `files` (CI, records) | every file of the checkout, symlink targets | |
| `pre-push` | branch and tag names, then `commits` | Git refuses a colon in a ref name (`git check-ref-format` exit 1, seen), so the test feeds the hook's input line with such a name directly |
| `message` (commit-msg) | the message file | |
| `.claude/hooks/private_data.py` | the text of a `gh` command that sends text, and the files it names (condition 3 of `03-plan-decision.md`) | a seventh way, beyond the ticket's list |

**Other users of the pattern.** `services/runner/agent/agent.py` and the field check in `tools/devstate.py` use `IP6`
together with their own `COLONS` pattern, which already matches every text the wider pattern matches; they do not change.
`devstate`'s whole-file scan, the monitor, the CV page and `board-status` use `Scan`; they refuse the new forms from now on.
Their suites in CI must pass unchanged.

## What the repository holds today (seen at 1f0eae6)

A scan of the 862 tracked text files with the wider pattern and the rule found, as two-colon addresses that parse:

- four slices with a step: `runs/AP-63/seen_to_fail.py` 147, `runs/AP-69/seen_to_fail.py` 156, `services/runner/lab/lab.py` 205,
  and the check's own `fields[...]` slices; all fall in the first eighth and pass. Nothing to rewrite.
- `services/runner/test_show.py` line 485: a link-local example in the list of texts the page must withhold. Refused. It is
  rewritten as two joined pieces, like the IPv4 example beside it, so the test sees the same string.
- `infra/worker/install-worker.sh` line 192: three general ranges (unique-local with prefix 7, link-local with prefix 10,
  multicast with prefix 8). Refused. The loopback range on the same line passes.
- The tests and the check's own text: nothing refused. The worker exception's values are written in pieces and are not seen.

## The worker script

The DoD says the script passes with AP-66's eight values plus only the general IPv6 ranges that the wider check now sees.
Those are exactly the three above, each a whole word as the exception compares it.

**Does the maintainer's answer cover them? Not clearly.** The request described the refused lines as "the private and special
ranges ... and their IPv6 counterparts", but it named only lines 189, 190, 197 and 198, and the session asked to allow "only
those exact addresses". The decision of 2026-12-21 says "the values are eight" and "no ninth value ... without" the
maintainer. Adding three is a ninth, tenth and eleventh. So, as the DoD asks, **a request asks** before anything is loosened:

- File `admin/requests/2026-12-22-worker-script-ipv6-ranges.md` (kind: loosening a guard), naming the three ranges in words
  and in pieces, the line, and the options: (a) add exactly these three to the constant list for that one path; (b) the
  maintainer changes line 192; (c) leave AP-67 unbuilt. Recommended: (a), since the ranges pass today unseen and the answer
  keeps them as they are.
- Set `blocked_by` on AP-67 to that request. The build waits; the foreman takes another ticket.
- After a yes: the three go into `EXCEPTED` in pieces, the test copy `RANGES` gets them too, and a new dated decision
  supersedes the one of 2026-12-21 and links the answer.

Without the answer the build cannot merge: the script would be refused by `files` in CI.

## Cases and the broken version for each

Each row is one test, unless it names modes, then one test for each mode. Each has its own exact-text replacement in a new
committed script, `tools/tests/seen_to_fail_private_short_ipv6.py`, built like `seen_to_fail_private_exception.py`: it
asserts every replaced text occurs once, first requires the unchanged copy to pass, runs the tests with `python3 -B` and
`PYTHONDONTWRITEBYTECODE=1` in a copy, and requires the named test to fail for the named reason ("let through" or "a good
one refused"), not by a crash. **Every refusal row is also run against version 0: the `IP6` line of 1d985de** (the same
text is on `main` at 1f0eae6), which the DoD asks for.

### Must be refused (in `files`, `staged`, `commits` unless a row says otherwise)

| # | Case | Broken version that lets it through |
|---|---|---|
| R1 | F1 | the repetition is `{3,7}` (version 0 itself) |
| R2 | F2 | the last group is `{1,4}` |
| R3 | F3 | the look-ahead also refuses `/` |
| R4 | F4 | a match that ends in `::` (a network, not a host) passes |
| R5 | F5 | the look-behind also refuses `[` |
| R6 | F6 | the look-ahead also refuses `%` |
| R7 | F7 | the look-ahead also refuses `%` and `]` |
| R8 | F8 | `re.I` is left off `IP6` |
| R9 | F9 | the allowance is "both sides are decimal digits" in place of the first eighth |
| R10a | F10 unique-local | an address for which `is_private` is true passes |
| R10b | F10 multicast | a multicast address passes |
| R10c | F10 global | the allowance network is `::/2` |
| R11 | F11 | the look-behind also refuses `=` and `(` |
| R12 | an IPv4 address after two colons | the IPv4 look-behind also refuses `:` |
| R13 | a three-colon address in the first eighth (refused today) | the allowance ignores the number of colons |
| R14 | a three-colon form that `{3,7}` caught, e.g. the self-test's global example | the repetition is `{2,3}` |
| R15 | F1 in a file name (`files`, `staged`, `commits`) | `name()` skips the address kind |
| R16 | F1 in a commit message (`message`, `commits`) | `message` reads the file with the address kind off |
| R17 | F1 in a branch name, fed as the hook's input (`pre-push`) | `push` checks only the local ref |
| R18 | F1 in a tag message (`pre-push`) | the tag branch of `objects` is skipped |
| R19 | F1 in a `gh` command that sends text, in `--body` (R19a) and in a `--body-file` (R19b) (`private_data.py`) | as condition 3 of `03-plan-decision.md`: R19a without the two `scan.text("the command", ...)` calls, R19b without the `scan.content(...)` call |
| R20 | a fourth IPv6 range in the worker script | the exception compares by "starts with f" |

Rows R15 to R19 also fail with version 0 alone, which shows the mode uses the new pattern.

### Must still pass (each seen to fail by a version that refuses it)

| # | Case | Broken version that refuses it |
|---|---|---|
| P1 | loopback, alone and as `::1/128` | the loopback test is dropped |
| P2 | unspecified `::` | the unspecified test is dropped |
| P3 | a documentation address (three colons; no two-colon form exists in that range) | the IPv6 documentation range is dropped |
| P4 | a slice with a step `[1::2]` | the allowance is dropped |
| P5 | slices `[::2]`, `[::-1]`, `[10::]`, `[1999::3]` | the allowance network is `::/4`, which ends below 1999 |
| P6 | a time of day `12:30:45` (one case, the ticket's) | a match that does not parse counts as an address |
| P7 | a C++ or Rust name `std::vector` | the look-behind drops `\w` and the allowance is dropped (two replacements, each once) |
| P8 | a hex-letter name `dec::add` | the allowance is dropped |
| P9 | the worker script, in every mode and through the installed hooks (AP-66's passing tests) | one of the three new values is taken out of `EXCEPTED` |
| P10 | test 33: the script's findings are exactly the listed values, now eleven | a value is in the list but not in the script |
| P11 | `services/runner/test_show.py`: the page still withholds the link-local example | the rewrite drops the `::1` piece |
| P12 | the check's own file and the seen-to-fail scripts pass `files` | the allowance is dropped (the check's slices are refused) |

Tests 31a and 31b of AP-66 (the list has exactly its values, one path) change from eight to eleven values with the answer.

**Limits.** The ticket promises none. The pattern's cost was measured on the 862 tracked text files (5.8 MB) on this server
(2 processors, load 2.6, Python 3.14): 0.44 s and 0.47 s with today's pattern, 0.72 s and 0.59 s with the wider one; 5
matches before, 339 after, each then parsed once. The large-file test of AP-66 runs as before.

**Files the code reads.** No new file and no policy file. The allowance network is a constant in the check.

## Definition of Done

Every check runs in the tester's own clone with its own permissions; none needs a deploy, a live service or an outside
call (the request of 2026-12-22 on outside calls is not answered).

| Item | How it is met | Check | Seen to fail |
|---|---|---|---|
| 1. every two-colon form refused | wider pattern, allowance limited | `python3 -B tools/check_private.py --self-test`; R1 to R14 | version 0 and each row's own version, by the seen-to-fail script |
| 2. every way of running | the one `found` | R15 to R19 and R1 to R14 per mode | their rows |
| 3. what passes still passes | unchanged rules, the allowance | P1 to P8 | their rows |
| 4. no new exception; test data rewritten | only `test_show.py` 485 | `git diff 1f0eae6 -- tools/check_private.py` shows no new path or line rule; P11 | P11 |
| 5. worker script | eleven values, after the answer | P9, P10, R20; `sha256sum` of the script unchanged from AP-66's record | their rows; without the answer it is not built |
| 6. whole repository, CI | | `python3 tools/check_private.py files`; `commits` over `origin/main..HEAD`; every suite of `.github/workflows/` run by hand with the same commands | the scan above shows `files` refusing today's tree with the wider pattern and no rewrite |

The CI result itself is seen by the session that merges (rule 5: CI green); the tester runs the same commands.

## Commit order

Never `--no-verify`. All steps light. Before step 1: compliance clears this plan, the decider decides, the request is
answered yes, and `python3 tools/board.py move AP-67 in-progress` runs.

1. Rewrite `services/runner/test_show.py` line 485. Commit (old hooks pass it).
2. Change the check (pattern, allowance, three values in pieces, the docstring's "What it does not find"), its tests, the
   seen-to-fail script, the new decision, `tools/README.md`, `CHANGELOG.md`, `STATUS.md`. Commit.
3. `python3 tools/check_private.py install` in the ticket's clone, then `cmp` of the tool and the installed copy. This clone
   has its own hooks folder, so nothing else is touched. Then try to commit a scratch file holding F1: **it must be refused**
   (the live hook seen to fail), and is not committed.
4. Run the seen-to-fail script, `files`, `commits` over the branch, and write the build record.

**Touches another checkout, marked:** the main checkout's installed hooks stay the old, weaker copy until whoever owns it
runs `install` there after the merge. Until then CI is the guard. The close record names it.

## Evidence

- Prototype on sample texts (outside the repository): F1 to F11 not refused by today's pattern and refused by the planned
  rule; P1 to P8 and the worker exception's pieces pass.
- Wider scan of the tracked files: the findings listed above, by file and line; values not repeated here.
- `git show 1d985de:tools/check_private.py` and `main` hold the same `IP6` line.
- `git check-ref-format "refs/heads/a::b"` exits 1.
- `python3 tools/check_private.py files` on this record: to be run by the stage that records it; the plan writer did not run the
  check, which reads the private list.

## Check against the first paragraph of the finish skill

- What it must stop, what it does not stop and what covers that; allowed is a named good set, the rest denied: "The rule".
- One row and one broken version for each case, by a committed script, exact text asserted once, `-B`: "Cases". No step is
  faked or stopped, so no stop counter is needed.
- Limits and files read: after the cases; there is no policy file.
- A check per DoD item that the tester can run, nothing left to a deploy or another ticket: "Definition of Done". The figures
  are measured; no pass rests on an estimate.
- A step touching another checkout is marked: "Commit order".

## Decisions and open points

1. **The worker script's three IPv6 ranges need the maintainer.** Proposed: file the request above and block AP-67 on it.
   If the decider reads the answer of 2026-12-21 as covering "their IPv6 counterparts", it says so and why; this plan reads it
   as eight values only.
2. **The allowance is the first eighth, for two-colon matches only.** The other way is to allow only decimal digits on both
   sides; it refuses `dec::add`-like names and lets nothing more through for slices, but passes a decimal-looking global
   address (R9). Proposed: the first eighth.
3. **`::G` passes.** No host has it, and every `[::n]` slice is that form. A refusal would need a list of slice shapes.
4. The main checkout's hooks need `install` after the merge (marked above).

## Workflow observations

- The DoD could only name the forms in words because the wider check refuses them; this plan uses a placeholder notation for
  the same reason. A test file is the only place a real example can stand, joined at run time.
- The DoD's item on the worker script anticipated the question; the decision file's "no ninth value" answers it.
