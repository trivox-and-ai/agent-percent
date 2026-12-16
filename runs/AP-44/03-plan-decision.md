---
ticket: AP-44
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 95f854020bcdbe93fa03085934a702b421bc3085
model: opus
tokens_out: total 67196
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Approved with five conditions. The rule fits the maintainer's decision, but two parts of the design trust too much.
Falling back to the local `main` trusts a ref that no pull request checked. Hashing files on disk misses mode changes,
symlinks and files the branch has deleted. One mutation stub cannot show that the deletion cases are refused.

## What was done

Read the ticket (`board/backlog/033-AP-44.md`), the decision and the admin session of 2026-12-16, `runs/AP-44/01-plan.md`
and `02-compliance-plan.md`, the first paragraph of `.claude/skills/finish/SKILL.md`, and in `tools/board.py` the
functions `changed_since`, `promised`, `ready`, `check_records` and `RECORDS`. Also read the test helpers in
`tools/tests/test_board.py`.

**Scope against the decision.** The decision ignores a changed file "when its content at the ticket's head is the same
as on `main` (the commit of `main` the branch last merged)" and keeps every other change and the Definition-of-Done
check. Taking that commit as `git merge-base HEAD <main>` is correct. If the ref is stale, the merge-base is older, so
fewer files qualify and the check refuses more, never less. The plan leaves `promised` untouched. It refuses a path
that is absent on both sides, which is stricter than the decision and so allowed. It adds no allow-list. The scope is
exactly the decision, with two exceptions found below.

**Where the design ignores more than the decision.**

1. *Local `main` as a fallback.* The decision means the `main` that receives work only through checked pull requests.
   A local `main` can hold commits that never went through one: a local commit, or a ticket branch merged into it by
   hand. A branch that merges such a `main` makes its own unchecked change "equal to main". This is the case that the
   decision's revisit clause names. The plan's own mutation, "main_commit returns HEAD", is what a local `main` moved
   to the branch tip produces. `origin/main` changes only on a fetch from the remote, so it is the only ref that stands
   for what was checked.
2. *Equality by `git hash-object <working file>`.* This compares content only:
   - `hash-object` follows a symlink and hashes its target, so a path that became a symlink to identical content looks
     equal.
   - An executable-bit change with identical content looks equal. The plan says modes are compared via `ls-tree`, but
     that reads only M's mode, not the working tree's.
   - A file removed from the index (`git rm --cached`) whose gitignored working copy equals M looks equal, although
     HEAD, which is what gets merged, deletes it. `ready`'s porcelain check does not show gitignored files.
   - A submodule path makes `hash-object` fail, and the plan does not say what a per-path failure does.

   Git's own comparison handles all of these the same way `changed_since` already does: run
   `git diff --name-only --no-renames -z M --` against the same tree, and take untracked files from `ls-files`. It is
   also the simpler design, because it is one more call of the kind that already exists, not one call per path.
   Renames are already split into a deletion and an addition by `--no-renames`, and each side is judged on its own,
   which is correct.

**Definition of Done, check by check.**

- Item 1: test 1 merges a real change from `main` after the checks and is to be run on today's code first. That check
  can fail. Sufficient.
- Item 2: the plan proposes one mutation, `main_commit` stubbed to return HEAD. Under that stub, subtests (c), a file
  deleted on the branch but present on `main`, and (d), a file absent on both sides, are "absent in M and in the tree".
  The plan's own rule still refuses those, so their tests pass on the broken version and show nothing. The plan says
  (a) to (d) all fail under the stub, which is wrong for (c) and (d). Each subtest needs its own mutation, one that
  ignores exactly that case. The plan also names no subtest for the mode, symlink and index cases it claims to refuse.
- Item 3: test 3 covers a repository with no ref and one with no common commit, each seen to fail on a version that
  falls back to HEAD. Sufficient once the ref is `origin/main` (condition 1).
- Item 4: the plan names no check. A documentation item needs a named check that can fail.

No figure or threshold is involved: the pass rests on git's equality of tree entries. The plan holds no item that only
a deploy can prove.

## Evidence

- `tools/board.py` line 177: `changed_since` already uses `git diff --name-only --no-renames -z <commit> --` against
  the working tree, plus `ls-files --others --exclude-standard`. The condition-2 design is the same call with M in
  place of the checked commit.
- `tools/board.py` line 22: `RECORDS` covers `board/**.md`, so a ticket file that comes from `main` is already outside
  `changed_since`. The Definition-of-Done check (`promised`, line 184) is separate, and the plan does not touch it.
- `tools/board.py` line 194: `ready` refuses `git status --porcelain` output, which does not list gitignored files.
  That is why the index case in condition 2 is reachable at `ready`.
- `runs/AP-44/01-plan.md`, "Which main", step 1: the local `main` fallback. "When a path is ignored": the
  `hash-object` comparison. Tests, item 2: the single HEAD stub.

## Decisions and open points

**Decision: approved with conditions.** Each condition below is checkable in the build record, the code or the tests.

1. **Only `origin/main`.** M is `git merge-base HEAD refs/remotes/origin/main` and nothing else. There is no fallback
   to a local `main`, no fetch and no network. Without that ref, or without a common commit, every change counts as
   today. Test 4 is replaced by a test in which a local `main` holds a commit that is not on `origin/main` and is merged
   into the branch: `ready` refuses. The test is seen to fail on a version that reads the local `main`.
2. **Git's comparison, not hashing files on disk.** A path that `changed_since` lists is dropped only when all three
   hold:
   - it does not appear in `git diff --name-only --no-renames -z M --` (M against the same working tree that
     `changed_since` compares);
   - it is not untracked;
   - it exists in M (the plan's rule for a path absent on both sides, kept).

   There is no `hash-object` and no per-path content read. Any git error while M or that diff is computed drops
   nothing.
3. **Tests for the cases the design claims.** Add three subtests to `test_ready_still_refuses_what_main_does_not_hold`.
   In each, a real merge from `main` happens after the checks, and `ready` refuses:
   - (f) after the merge, the ticket changes only the executable bit of a file whose content still equals M;
   - (g) the ticket replaces a file with a symlink to a file whose content equals M's blob;
   - (h) the ticket removes a file from the index with `git rm --cached`, adds it to `.gitignore`, and keeps a working
     copy equal to M.
4. **One mutation per refusal.** For each subtest, (a) to (h), the build record names a broken version that ignores
   exactly that case and shows the subtest failing on it, with the command and the output. The HEAD stub may serve
   only the subtests it actually breaks. Examples: (c) and (d) need a version without the "exists in M" condition; (e)
   needs one that skips `promised` when M is found; (f) to (h) need a version that compares content hashes. A
   mutation is applied by hand and reverted, and nothing of it is committed.
5. **A named check for item 4, and the residual written down.**
   - `board/README.md` states that `ready` compares the checked commit with the working tree. It states that paths
     equal to the merge-base with `origin/main` are not counted, including mode, deletion and symlinks.
   - The README also states what the rule does not stop: a ticket that, after its checks, resets one of its own files
     to `main`'s version, and any content that `main` itself carries unchecked. For both it names the decision's
     revisit clause.
   - `.claude/skills/finish/SKILL.md` step 6 carries the sentence the ticket asks for.
   - The reviewer checks these three statements by quoting them. A missing one is a `change`.

Not conditions, for the builder's judgement: `git merge-base` without `--all` is acceptable, because any merge-base it
returns is a commit on `origin/main`. Paths must reach git after `--` or inside `rev:path`, as compliance noted.

## Workflow observations

- The plan reports `origin/main` and a local `main` in the developer's tree. The decider's clone has neither remote
  nor `main` (only `base`), so tests must build their own bare `origin`. The plan already does this in test 4.
- The plan says a test fails on a mutation without having tried it, and for (c) and (d) that is wrong. A plan that
  says a test is seen to fail should name a mutation per case. This is a candidate for the finish skill's paragraph on
  plans.
