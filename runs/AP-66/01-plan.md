---
ticket: AP-66
stage: plan
role: developer
result: done
commit: 8384572f987986f946d9e155273cf28e6de340b7
model: opus
tokens_out: total 143251
started: 2026-12-21
ended: 2026-12-21
---

## Summary

The privacy check gets one constant path and one constant set of eight exact values; a value passes only as a whole word,
in a regular file, at that path. The set is inside the check itself, so the installed copy carries it. The commit modes
must first learn every path of a file version: today they see one name for each, and a copy of the script would pass.

## What was done

Read: `.claude/skills/finish/SKILL.md` (this plan is checked against its first paragraph below), the ticket, the answered
request, `docs/workflow.md`, `tools/check_private.py`, its tests, every caller of it, and the whole script. Nothing is
built. A prototype in a scratch clone gave the results marked "seen" below; it is not in the repository.

## The rule

**What must pass.** Eight values, exactly those the check finds in the script today: six IPv4 network ranges with their
prefix lengths (lines 189 and 190: the three home and office ranges, link-local, the VPN's shared range, multicast) and
the VPN's two DNS addresses, one IPv4 and one IPv6, without a prefix (lines 197 and 198). The loopback range on line 190
passes already. The IPv6 ranges on line 192 are not found by the check today (see "Not stopped"), so they are not listed.

**What must still be stopped.** Everything else, everywhere: a listed value in any other place, any other address in the
covered file, and every other kind of finding in the covered file. The rule names what is good and refuses the rest:

1. The name is exactly `infra/worker/install-worker.sh` from the top of the repository. No pattern, no folder, no ending.
2. The entry is a regular file (Git mode 100644 or 100755), read as UTF-8. Not a symlink, not UTF-16, not binary.
3. The whole word around the finding, up to white space or a comma on both sides, equals a listed value as a string,
   prefix length included. No comparison of networks: a host inside a listed range is refused.
4. Only the finding "an IP address" is dropped. The other five kinds never see the list.

The default is "no exception": `found`, `text` and `content` get an optional argument that is empty unless `staged`,
`commits` or `files` passes it. Other callers cannot get it by accident.

**Not stopped, and what covers it instead.**

| Not stopped | Covered by |
|---|---|
| Words in the covered file that make a listed range telling ("my office uses ..."), a host or person name that is not on the private list | the compliance agent reads the script whole (Definition of Done) |
| Somebody edits the list or the path in the check | a test pins both, so the change shows twice in the pull request; compliance and review; `RULES.md` section 4: only the admin dialogue loosens a guard |
| An address written in pieces, in any file (as before this ticket) | the compliance agent |
| A short IPv6 form with only two colons, in any file (as before this ticket; the pattern wants three) | the compliance agent; a tightening ticket is proposed below, not built here |
| A clone without the hooks | CI runs `files` and `commits` on every pull request |

## How a path reaches the finding code

| Mode | Today | Planned |
|---|---|---|
| `staged` (pre-commit, pre-merge-commit) | raw `git diff --cached` without renames: mode, hash and full name of each change | the same, through a shared helper `changes()`, with `--no-relative` |
| `files` | the name from `git ls-files` at the top folder, the bytes from the disk; a symlink gives its target | the same; the exception is passed only on the regular-file branch |
| `commits` | `git rev-list --objects`: **one** name for each hash, cut at a line break; other names are checked as names only | `git log --raw -z --no-renames --no-abbrev --no-relative --root --diff-merges=separate`: every (hash, name, mode) the range adds. `rev-list` stays for hashes the log does not name, and those never get the exception |
| `pre-push` | calls `commits` for what the remote lacks | the same; branch and tag names go through `name()`, which has no exception |
| `message` | text without a path | unchanged, no exception |

`objects()` removes duplicates by hash and name. That is right once the names are complete: the same hash under two names
is two entries, and the second is refused. The fault is in its input. Seen, with the exception added but the names still from
`rev-list`: seven cases passed that must not. They are a copy in the same commit, a copy in a later commit (`rev-list`
lists nothing), a copy added and removed in the range, a rename away, a copy added by a merge commit, a name with a line
break after the covered path, and a symlink. With the planned listing all seven are refused.

- **Rename away:** with renames off it is a deletion and an addition; the new name is refused. **Rename to** the path is
  an addition there and passes; the old name was refused in its own commit if that is in the range.
- **Deleted and added again:** the deletion's name is checked, there is no content; the addition passes at the path (seen).
- **Same version under two names:** the covered name passes, the other is refused, whatever their order (seen).
- **Symlink at the path:** its content is the target text, checked without the exception. A symlink elsewhere that points
  to the script holds only a path, and is checked as today.
- **Tag straight to the file version:** the log names nothing, so it is refused (seen).
- **Merges:** `--diff-merges=separate` is explicit because `-m` follows the user's `log.diffMerges`; `--no-relative`
  because `diff.relative` cuts names. Both let a case through when left out (seen).
- A list of changes from Git that has an unexpected shape is `Refused`, never skipped. Submodules are skipped as today.

Everything a range adds is now read under each of its names. The findings on this repository's whole history are the same
seven before and after. That reading took 12.4 s before and 12.5 s after; a range of eight first-parent commits took 1.4 s
before and 4.5 s after (both on this server, load 3 on two processors). In CI the same step took under one second.

## How the values are held

As a constant tuple in `tools/check_private.py`, each value with a space after every separator, joined when the module
loads. The check does not see an address in that form, as its tests already do with their examples. A reader still sees
which range is meant. The check is not weakened for its own file: the path rule names only the script, so an address
written plainly in `tools/check_private.py` is refused like anywhere else (test 30).

- Not a file of its own in `tools/`: the installed copy stands alone beside the hooks and would not find it, and there
  would be a policy file that can be missing or misread. A constant has no such state.
- Not a hash of each value: a reviewer could not read what is allowed.
- Not a hash of the whole script: narrower, but every later edit of the script would need a change of the guard.

**The covered file cannot widen its exception.** Its content is only ever compared; nothing in it is read as a rule. Path
and values are constants in another file, which is not covered. Three tests hold this (28, 29, 31).

## The installed copy

`install` copies the check into the hooks folder. All worktrees of a clone share that folder, so one `install` serves all.
The copy needs nothing else, since the list is inside. Nothing updates a copy by itself. An **old copy fails closed**: it
refuses to commit the script, to merge a `main` that has it, and to push it to a remote that lacks it (all three seen).
The cure is `python3 tools/check_private.py install`, which `tools/README.md` will say. An old copy never lets more through.

## Commit order

Never `--no-verify`. Every step is light. Before step 1: compliance clears this plan, the decider decides, and
`python3 tools/board.py move AP-66 in-progress` runs.

1. Commit the check, its tests except the script's own (33 to 35), the script of broken versions, the decision file and
   the documents. The old installed copy checks this commit and passes it (seen with the prototype).
2. Copy the script with `cp -p` from the maintainer's inbox folder, check with `cmp`, `git add` that path and try to
   commit. **It must be refused** for lines 189, 190, 197 and 198: the live hook seen to fail.
3. `python3 tools/check_private.py install` in the ticket's worktree, then `cmp` of the tool and the installed copy.
   **Touches more than this ticket:** the hooks folder is shared with the other worktrees of this clone. The effect there
   is only this rule. To undo: run `install` from the checkout of `main`.
4. Commit the script with its tests (33 to 35) and the guide's links. The hook passes it.
5. Run the broken versions, then `files` and `commits` over the branch, and write the build record. After any later change
   to the check, repeat step 3.

Files: `tools/check_private.py`, `tools/tests/test_check_private.py`, `tools/tests/seen_to_fail_private_exception.py`
(new), `infra/worker/install-worker.sh` (new), `infra/worker/README.md` (the two script names become links; no other
word changes), `tools/README.md`, `CHANGELOG.md`, `STATUS.md` (the open item),
`docs/decisions/2026-12-21-worker-script-address-exception.md` (new, linking the answer). The notes in AP-64 and AP-65
that say the script waits are the `pm`'s to fold.

The check's description will say: nothing can be marked as allowed inside a file; one exception exists, for eight general
network values in the worker install script; it is a constant here, and only the maintainer widens it.

## Other users of the check

- **`infra/prod-server/board-status` on `agent/AP-61-board-status`: still works.** It compiles the file's bytes and uses
  `Scan()` and `text(place, text)`. Seen with the prototype: clean text passes and a listed range is refused, since it
  passes no exception. The file is 17 kB against that tool's cap of 1 MiB. The build must keep the check free of a second
  file and of anything that needs the module registered under its name (a dataclass, for example).
- `.claude/hooks/private_data.py` calls `content` with a bare file name, so sending the script with `gh` stays refused.
- `tools/devstate.py`, the monitor, the page's CV code, the agent and the deploy tests use `Scan`, `found`, `text`, `IP4`
  and `IP6` with today's arguments, which keep their meaning. `test_devstate.py` passes with the prototype (74 tests).

## Cases and the broken version for each

Each row is one test, with one exact-text replacement in the script of broken versions. That script asserts that the
text occurs once, runs the tests with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1` in a copy, and first requires that the
unchanged copy passes. Unless a row says otherwise, a case runs in `files`, `staged` and `commits`.

| # | Must be refused | Broken version that lets it through |
|---|---|---|
| 1 | the script's content in another file | the path test is always true |
| 2 | the same path below another folder | the path test is "ends with" |
| 3 | the path in other letter case | the path test ignores case |
| 4 | a copy in the same commit (`commits`) | names come from `rev-list` only |
| 5 | a copy in a later commit (`commits`) | the log's list is left out when `rev-list` is empty |
| 6 | a rename away (`staged`, `commits`) | names that add no object are checked as names only |
| 7 | a copy added and removed in the range (`commits`) | the first name of each hash wins |
| 8 | a copy added by a merge commit, `log.diffMerges` off (`commits`) | `-m` in place of `--diff-merges=separate` |
| 9 | the path followed by a line break and more | the name is cut at the line break |
| 10 | a tag straight to the file version (`pre-push`) | a hash without a name counts as the covered file |
| 11 | a symlink at the path with a listed value as target (`staged`, `commits`) | the mode is not looked at |
| 12 | the same symlink (`files`) | the symlink branch passes the exception |
| 13 | row 2 run from that folder with `diff.relative` on (`staged`, `commits`) | `--no-relative` is left out |
| 14 | an unlisted address in the script | any address passes at the path |
| 15 | a host inside a listed range | compared as "is in the network" |
| 16 | a listed range with another prefix length | the prefix length is cut before comparing |
| 17 | a listed range with one more digit on the prefix | the word only has to start with a listed value |
| 18 | a listed range without its prefix | a listed value only has to start with the word |
| 19 | the IPv4 DNS address with its last digit changed | the last character is not compared |
| 20 | the IPv6 DNS address with its last digit changed | IPv6 is not compared |
| 21 | the IPv4 DNS address with a prefix length | the prefix is cut for values listed without one |
| 22 | a listed value glued to text before it | the side before is not looked at |
| 23 | a listed value glued to text after it | the word ends where the address pattern ends |
| 24 | the script in UTF-16 | the UTF-16 branch passes the exception |
| 25a | an email address in the script | that kind is skipped at the path |
| 25b | a credential in the script | that kind is skipped at the path |
| 25c | a home path in the script | that kind is skipped at the path |
| 25d | a phone number in the script | that kind is skipped at the path |
| 25e | a value of the private list in the script | that kind is skipped at the path |
| 25f | a listed value that is also on the private list | an excepted place is dropped for all kinds |
| 26a | a listed value in a commit message that names the path (`message`, `commits`) | `text` has the list as its default |
| 26b | a listed value in a branch name (`pre-push`) | `name` passes the list |
| 26c | a listed value in the message of a tag (`pre-push`) | the tag branch passes the list |
| 27 | the script sent with `gh` as a body file | `content` has the exception on by default and compares the last part of the name |
| 28 | the script with a line that asks to allow another address | the check reads such lines from the file |
| 29 | the script holding a longer copy of the list in the check's own form | the list is read from the content |
| 30 | a listed value written plainly in `tools/check_private.py` | that path is covered too |
| 31a | a ninth value in the list | the list has one more value |
| 31b | a second path | the path is a set of two |
| 32 | a list of changes with a field missing (Git's answer faked; the test counts the fake's calls) | the shape is not checked |

What must pass is tested as well, against a version without the exception: the script in `files`, `staged`, `commits`, a
real push and a real commit through the hooks; the script deleted and added again; a merge that brings it in. The hooks in
these tests are installed with `install` in a throwaway repository that has no `tools/`. The broken version for that reads
the list from a file in `tools/`: the installed copy then fails.

Three tests belong to the script and go in with it:

| # | Check | Broken version |
|---|---|---|
| 33 | the addresses the check finds in the script are exactly the listed values, none left over | a listed value is taken out of the script |
| 34 | the script is executable in Git | the mode is 100644 |
| 35 | every local link of the guide exists, and both scripts are linked | the script is absent |

**Limits.** The ticket promises no size, rate or time. Listing every name can grow with the range; the figure above is for
the whole history. The word around a finding is cut at 60 characters, so a long line costs no more; the existing test with
a large file full of findings also runs at the covered path.

**Files the code reads.** No new file. The checked file at the covered path is fed: bytes that do not decode (still checked;
such a byte beside a listed value makes it another word, so it is refused), a folder (its files have other names, so they
are refused), a link to nowhere (its target text is checked), no read permission (refused, no traceback), and a pipe. A
pipe is passed over without waiting, as today: Git cannot commit one, and `commits` checks the version Git holds. All
of these were seen. Reading the private list is not changed.

## Definition of Done

The tester can run every check in its own clone with its own permissions. No item needs a deploy or a live service.

| Item | How it is met | Check | Seen to fail |
|---|---|---|---|
| 1. Byte for byte, executable | `cp -p`; Git stores it without conversion | `sha256sum infra/worker/install-worker.sh` gives `4cd498c2637b47b2dd0b13d2fc96a8dd8191dcd9be1b65b583b6aef46ba65ea6`, measured on the original on 2026-12-21; `git ls-files -s` shows 100755 | the sum of a copy with one byte changed differs; 34 |
| 2. Only the listed values, only that path | the rule | tests 1 to 24 | named in the ticket: another file 1, another address 14, a changed digit 16, 19 and 20, a copy under another name 4 to 6 |
| 3. Every other kind still refused | the list reaches only the address kind | tests 25a to 25f | each its own row |
| 4. Every way of running, the installed copy, no exception for branch or message | `changes()`, constant in the check | the passing cases, 4 to 13, 26a to 26c | their rows; step 2 of the commit order for the live hook |
| 5. The file cannot widen the list; the description says it | constants elsewhere, only compared | tests 28 to 31b; `python3 tools/check_private.py --help` names the exception | their rows |
| 6. The compliance record's statement | the compliance agent reads the script whole; this plan does not say it in its place | the record holds the sentence; the reviewer looks for it | not a test: compliance may answer `block` |
| 7. Links work, CI is green | links in the guide | test 35; the CI run on the checked commit | 35 fails on today's tree, where the script is absent |

CI: the job with these tests took 136 s of its 300 s limit on the last run of `main`, 20 s of it for this self-test (31
tests; 53 s on this server). The new tests are estimated, not measured, at less than 60 s in CI. No pass rests on that;
the build measures it. The script of broken versions runs by hand, like the other one, so it needs no line in CI.

## Evidence

- The check on the script today: four lines, one kind (189, 190, 197, 198); no other kind. The private list is missing or
  empty on this server, so that kind was not checked on it. This matters for item 6: compliance has to read for names.
- The prototype passes the tool's 31 tests. It gave the expected answer in 14 kinds of file, each in three modes, and in
  the rename, copy, link, tag, merge and re-add cases. With the names from `rev-list` only, seven of those passed wrongly.
- Order of commits with the prototype: script refused by the old copy, check accepted by it, script accepted by the new
  copy. The stored script has the checksum above and mode 100755.

## Check against the first paragraph of the finish skill

- What it must stop, what it does not stop, what covers that; known good allowed, the rest denied: "The rule".
- One row and one broken version for each case, by a committed script, exact text asserted once, no stale byte code:
  "Cases". A faked step counts its calls: row 32.
- Limits, files read and bad input: after the cases. A guard's policy file that is missing: there is none.
- A check for each Definition-of-Done item that the tester can run, no refused command, nothing left to a deploy or to
  another ticket: "Definition of Done". Figures are measured; the one estimate is marked and no pass rests on it.
- The step that touches something other than the ticket's checkout is marked: step 3 of the commit order.

## Decisions and open points

For the decider:

1. **The values also appear in the check, in pieces.** The maintainer's answer allows them in the script; option (b) in the
   request also speaks of an allow-list kept in `tools/`. Proposed: readable pieces. The other way is hashes, which
   nobody can review by reading.
2. **The shared hooks get the new check before the merge** (step 3). Proposed: yes, since the rule is one path and CI on
   other branches still uses their own check. The other way is to build in a separate clone with hooks of its own and
   install in the shared folder after the merge; it is cleaner and costs one more hand-over.
3. **Every name in a range is read, not only names of the covered version.** Proposed: yes. It is the simpler rule and
   closes the same gap for every file; the cost is the time given above.

Not part of this ticket, for the `pm`: a tightening ticket for IPv6 addresses written with only two colons.

## Workflow observations

- The ticket's "a copy of the file under another name" is what brought the gap in `commits` to light. A test in `files` and
  `staged` alone would have passed.
- `docs/workflow.md` names the `developer` for the plan stage and also lists a `planner`; the task asked for `developer`.
