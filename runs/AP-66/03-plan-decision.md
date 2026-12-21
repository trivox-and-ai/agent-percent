---
ticket: AP-66
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 0b3d4171c05247033aa07a4b15443f6c0f22a920
model: opus
tokens_out: total 110397
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Approved, with ten conditions. The rule (one path, eight exact whole words, one kind of finding, off by default) is what
the maintainer approved and no wider. One step of the plan is changed: **the new check is not installed in the shared
hooks folder before the merge.** The ticket is built in a separate clone with hooks of its own (ruling 2). Two cases are
missing from the table and are added: a finding on the *same line* as a listed value (condition 2).

**What the maintainer must do:** nothing.

## The proposal

`runs/AP-66/01-plan.md`, read with the ticket, `02-compliance-plan.md`, the answered request, `docs/workflow.md` (stages
and the decider), `RULES.md`, all of `tools/check_private.py`, the CI workflow, parts of its tests and of
`.claude/hooks/private_data.py`, and the install script itself.

`.claude/skills/finish/SKILL.md` was read, and the plan checked against its first paragraph. It says what is stopped, what
is not and what covers that; it allows the known good only; it has one row and one broken version for each case, but for
the two added here; every Definition-of-Done item has a check a tester can run in its own clone; the one estimate (CI
time) carries no pass. The step outside the ticket's checkout is marked, and is refused here.

## What I verified myself

| Claim of the plan | Result |
|---|---|
| The check finds eight addresses in the script, on lines 189, 190, 197 and 198, and no other kind | true; each stands as a whole word between white space or commas |
| The values with a space after each separator are not found by the check | true for all eight |
| `commits` sees one name for each file version, and a copy in a later commit is not listed at all | true, in a scratch repository: `rev-list` gave the new commit and folder but not the copied file |
| The planned `git log --raw` lists every name; `-m` lists nothing with `log.diffMerges` off; `diff.relative` cuts names | true, all three |
| Reading every name adds no finding in this repository's history | true: the same findings before and after, but I count **six**, not seven (condition 9) |
| It costs little | true: the whole history 9.5 s before and 10.2 s after; the last eight first-parent steps 0.7 s and 1.3 s |
| The checksum of the original, and that it is executable | true |
| The worktrees share one hooks folder | true: six worktrees; the installed copy equals today's tool |

I did not build the exception, so the plan's "seen" results on it rest on its prototype until the build shows them.

I also read the script whole, because the private list is missing or empty on this server and that kind is therefore not
checked. I found no name, contact, host name, key or machine address. This does not replace compliance's statement.

## Rulings

### 1. The values held in readable pieces inside the check

**Accepted.** The request's option (b) names an allow-list of path and exact ranges kept in `tools/`, so the values in
the check are inside what was approved. A constant travels with the installed copy and has no missing-file state. Hashes
cannot be reviewed by reading. Covering the check's own path, so that the values could be written plainly there, would be
a second path and a real widening: refused.

### 2. Installing the new check in the shared hooks before the merge

**Refused. Build in a separate clone; install in the shared folder after the merge.** Reasons:

- The hook is the only check that runs *before* a push makes something public. CI runs after it. "CI on other branches
  still uses their own check" is therefore not an answer to a fault in the new copy.
- The plan rewrites how `commits` lists files, which is more than the one rule. A fault there would weaken the guard for
  every other branch while nobody but its author has checked it. No agent approves its own work (`RULES.md`, section 3).
- The other way costs one clone and one command after the merge. Compliance accepted the plan's step; this is stricter
  and conflicts with nothing in its record.

The ticket loses no proof: "the copy that is installed beside the git hooks" is proven by the clone's own hooks and by the
tests' throwaway repositories. Until the shared folder is updated, its old copy refuses and never lets more through.

### 3. Reading every file under each of its names

**Accepted; it is necessary, not extra.** Without it a copy of the script under another name passes in `commits` and
`pre-push`, which the ticket forbids by name. It only tightens, it is a simpler rule than one for the covered version
alone, and the measured cost is small.

### 4. Does anything go beyond what the maintainer approved?

**No, as planned.** The six ranges and two DNS addresses are those the request describes. The exception holds anywhere in
the file, not on four fixed lines; the request offers "path and the exact ranges", and line numbers would break with the
first edit. The untouched IPv6 gap (two colons only) stays out of this ticket and goes to the `pm`.

One thing outlives the ticket: the maintainer's condition, no personal details, covers later versions of the script too.
The check cannot see a telling word beside an allowed range, so condition 8 binds it.

## Conditions (T = also for the tester)

1. **The rule stays as written.** One path compared for equality, exactly eight values compared as whole strings, regular
   files in UTF-8 only, only the finding "an IP address", and an exception that is empty unless `staged`, `commits` or
   `files` passes it. No ninth value, no second path, no option, variable or file that sets either. **(T)**
2. **Two rows are added**, each in all three modes and with its own broken version. **(T)**
   - 14b: an unlisted address on the same line as a listed value is refused. Broken version: a line that holds a listed
     value is skipped for addresses.
   - 25g: an email address on the same line as a listed value is refused. Broken version: a line that holds a listed value
     is skipped for every kind.
3. **Built in a separate clone** (ruling 2), with its own hooks folder, not in a worktree of the shared repository.
   Set the no-reply address in that clone, since it is not set globally here. All five steps of the commit order, the push
   and the `finish` steps run there. Step 2, the live hook refusing the script, is kept, with its output in the build
   record. The shared hooks folder is unchanged until the merge: its copy still has the checksum of `main`'s tool, which
   the build record gives. **(T: compares the two)**
4. **After the merge** the coordinator updates the main checkout and runs `python3 tools/check_private.py install` there,
   then compares the tool and the installed copy with `cmp`, and records both in the finish record. The build record says
   that this is still to do, and how to undo it: `install` from a checkout of the earlier commit. No Definition-of-Done
   item rests on it.
5. **A finding never shows a value.** A test asserts that refusals at the covered path (an unlisted address, a near miss,
   an email address) name the place and the kind and hold no part of the value. **(T)**
6. **The broken versions are committed as a script and stay runnable.** Each version runs only the tests named for it; the
   unchanged copy runs all of them once first. It runs detached if it can outlast the command limit. The build record
   lists each version with the test that failed. The tester runs at least 1, 4, 5, 6, 8, 10, 14b, 15, 17, 20, 25a to
   25g, 26a, 28 and 31a itself. **(T)**
7. **CI time is measured, not estimated.** The build record gives the time of the job that holds the self-test. Above 240 s
   of its 300 s, the new tests are made cheaper; the limit is not raised and no case is dropped. **(T: reads the CI run)**
8. **The decision file** `docs/decisions/2026-12-21-worker-script-address-exception.md` links the request and states: the
   path, what the eight values are in words, that only the maintainer widens it, and that **every later change of the
   script is read whole by the compliance agent for personal details** before it is merged. The check's description,
   `tools/README.md` and a comment at the constant say the same in short, and the comment says why the values are
   written in pieces.
9. **The figures are corrected.** The build record repeats the before and after comparison over the whole history, with the
   exact revision and the list of places. It must be the same list; the count here is six.
10. **Nothing else changes.** The file list is the plan's. Other callers of the check keep their code; their tests
    (`test_devstate.py`, the monitor's, the deploy's, `test_cv_live.py`) pass. The script is not edited, not even a comment:
    its checksum is the plan's. Compliance's second look states again that it read the whole script.

I checked the commands set here against `.claude/hooks/`: none is refused. They are run one at a time, never chained.

## Options considered

- **Send back:** not needed. The change to step 3 and the two rows are exact enough to build from.
- **Approve with the shared install:** refused in ruling 2.
- **Only drop the exception when a version has more than one name:** smaller in code, but a second special case, and it
  would still need the full list of names.

## What would make me revisit

- The build finds that a listed value has to be compared in another way, or that a ninth value or a second path is
  needed. That is the maintainer's decision, not a build detail.
- The before and after lists of condition 9 differ, or the check of an ordinary pull request takes more than 60 s in CI.
- The maintainer changes the script before the merge. It is then read whole again and its checksum replaced.
