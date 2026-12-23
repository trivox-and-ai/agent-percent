---
name: finish
description: Finish a built ticket - compliance, review and test by three separate agents, a retro by a fourth, then close and merge it without asking. Use as soon as a ticket's build is committed, without being asked.
---

# Finish a built ticket

Before the build there is a plan, `runs/<KEY>/NN-plan.md`, and the `compliance` agent has cleared it in
`NN-compliance-plan.md`, in a clone of its own as in step 2. Before the first build commit, run
`python3 tools/board.py move <KEY> in-progress`; the tool refuses it without that clearance, and a build of a ticket
still in `backlog` or `todo` is the skip this check exists for.
The plan of a guard or gate says what it must stop, what it does not stop and what covers that instead. It allows what
is known to be good and denies the rest; a list of what is bad is never complete and needs a reason.
For each case it must stop, the plan names, one row per case and never one row for a group, the broken version that lets that case
through. A refusal check
that passes on today's code shows nothing until that version makes it fail.
The build applies the broken versions by a script committed with the change. A script that compares with the old code
reads the ref `base`, which every checker's clone has (step 2), never `main`. The script runs the tests with `python3 -B`
and `PYTHONDONTWRITEBYTECODE=1`: a stale `.pyc` can let a broken version pass. Each version is an exact-text replacement
that the script asserts occurs once. The record lists each version with the test that failed.
A Definition-of-Done item proven by a measured time or size is measured by a script committed with the change (or put
in `runs/<KEY>/`). The script builds its inputs from pieces, runs `base` and the new code alternately and prints the
median ratio. The checkers rerun that script and do not write their own.
A test that stops, breaks or fakes a step counts how often its stop fired and asserts that it did: seeing it fail on the
old code does not show that it still fires on the new. A kill or crash is simulated so that the code's own clean-up does
not run, not by an error the code catches.
For each limit the ticket promises (a size cap, one message or request per condition, one run at a time), the plan
lists everything that can grow or run against it, including input the code did not write itself (a file of the wrong
shape, a clock step, two runs at once, a default of a library or a timer the code relies on, such as systemd's
`AccuracySec`), and its check feeds each one. The plan lists every file the code reads, including those it wrote itself, and its tests feed each one bytes that do not decode, content of another shape, and a path that is a folder, a pipe or a link to nowhere. A file that cannot be read counts as missing, never as a crash or a wait; for a guard's own policy file, missing means deny.
The plan runs step 1's search (`git grep -l -F -e <base name> -- '*test_*.py'`) for each file it will change, names
every test file found and reads those that check a file's text. A plan that moves where a file is written or read lists
every caller of the function that does it, commands included.
The plan names, for each Definition-of-Done item, the check that proves it before the merge, and the check is one the tester can run in its own clone with its own permissions; a command that a hook of `.claude/hooks/` refuses is not one, and the decider checks each command it sets as a condition against them and against the rules of the agent it gives the command to (`.claude/agents/<role>.md`), and that each command exists on the decision's commit; a step ordered before the build names a command that exists then, or says that a throwaway script is allowed and how the reviewer checks it. A proof that only the builder can make (a resource the checkers may not touch, such as the live user manager) counts as one that cannot be made here. An item that only a deploy
or a run on the server after the merge can prove is moved word for word into the Definition of Done of a follow-up
ticket whose own work runs that check, before the build; the same holds for any proof the plan leaves to another
ticket; and
the plan is not approved while it holds such an item. Every figure the plan's pass rests on (a threshold, a time, a
rate) is given with its present value, measured on the machine where the item is judged. A figure not measured is
marked as an estimate, and the decider does not approve a plan whose pass rests on one. A plan that changes a running
server is written for the agent's shell: every command stands alone, with values written as literals and nothing
carried in variables; a step that can outlast the command timeout runs detached and writes its exit code to a file;
processes are found by their pid file, never by `pgrep -f` or `pkill -f`; and each step that touches a checkout,
service or folder other than the ticket's own is marked, so that whoever owns it can refuse before the decision;
`python3 tools/check_private.py install` writes to the hooks folder that `git rev-parse --git-path hooks` names, which
in a worktree is the main checkout's, so a step that installs the hooks runs in a throwaway `git clone`.

Runs after the build of `<KEY>` is committed on its branch with a build record. The session that built the ticket
runs these steps but never writes a verdict, a test result, a compliance result or the retro itself.

Every commit on the branch holds only this ticket's work and records. Other tickets and decisions that travel along
get a commit of their own. The branch starts from `main`. Work on another unmerged branch, the ticket's own text
included, reaches `main` through its own pull request first; never merge such a branch into a ticket branch. When the change makes `tools/check_private.py` refuse more, the plan
runs `python3 tools/check_private.py commits base..HEAD` with the new check, as it runs `files`. If a merge of `main`
in the range brings a version the new check refuses, the branch is rebuilt on `base` under a new name, with its own
commits in order and without the merge. It is never force-pushed.

1. **In review.** `python3 tools/board.py move <KEY> in-review`. Before every push, merge `origin/main` into the
   branch and run `python3 tools/board.py validate`. Then run every tracked `test_*.py` that names a file the branch
   changed: for each path in `git diff --name-only base...HEAD`, search for its base name, not its whole path, since a
   test may join the path from parts (`git grep -l -F -e "$(basename <path>)" -- '*test_*.py'`; exit 1 means no test
   names it, not a failure), and run every test file found, not only the tests the plan names. Run them one file at a
   time, at `nice -n 10`, and only while no other agent runs a test suite on this server: the coordinator starts at
   most one test-running agent beside the live show's thinking. The build record names the load (`uptime`) at the
   start of each file. A failure is the build's
   to fix before the push, even one that passes on a second run. Keep each failed test's name and message in the build
   record, not only the summary line. A failure in a test of code the branch does not change holds the push unless the same
   test also fails on `base` under the same load, or an open Bug already names it. Then the record names that Bug, the Bug
   is filed or raised to `priority: P1`, and the push goes on (`docs/decisions/2026-12-23-push-with-failures-in-untouched-code.md`). A `rank` on `main` renames the ticket's file while the branch moves it, which
   leaves the key in two files. Keep the branch's file and `git rm` the other. Commit, push, open the pull request.
   Wait for CI on that commit with `gh pr checks <number> --watch`. Its exit code is the gate. The prompt of each of
   the three agents in step 2 names the CI run and its conclusion, and each record quotes them under Evidence. A red CI
   is a failed build: fix the kind of fault as in step 2 and push again. No check starts on a commit CI has not
   passed.
2. **Compliance, review and test**, at the same time, on the same commit. Record paths are
   `runs/<KEY>/NN-compliance.md`, `NN-review.md` and `NN-test.md`, `NN` being the next free two-digit numbers. Do not
   describe the change to any of them. Tell each of the three whether it holds the heavy slot
   (`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`). Give it to one at a time: the tester first. When the build
   held the heavy slot, or its record lists a run in a browser, a page server or a container, the reviewer starts only
   after the test record is in and holds the slot then; its prompt names the test record's path. A review started
   before that record is in does not count and is not run again with a new agent of the same kind; start it once, after
   the test; compliance may run beside the tester. When an item can be proven only by a running service,
   and the slot is free, tell the tester it may run one test show of its own (`LAB_NAME=agent-percent-lab-<suffix>` and
   a port of its own), never the live one.
   When an item is proven by files the tester puts in `runs/<KEY>/` (screenshots, recordings), the tester runs alone
   first; its record and those files are committed, and compliance and review then start on that commit.

   Each agent gets a clone of its own in the scratch directory and never learns the path of the real checkout:

       git fetch -q origin && git clone -q --no-hardlinks . <dir>
       git -C <dir> fetch -q origin refs/remotes/origin/main:refs/heads/base
       git -C <dir> switch -q --detach <hash> && git -C <dir> remote remove origin

   Give `compliance`, `reviewer` and `tester` the key, their clone, the commit and a record path inside the clone, and
   tell `compliance` that this is the look at the change. Mark each of the four agents of this skill on the page
   (AP-25): before it starts, `python3 tools/devstate.py begin <KEY> <stage> <role>` (stages `compliance`, `review`,
   `test` and `retro`; roles `compliance`, `reviewer`, `tester` and `supervisor`), and once its record is in,
   `python3 tools/devstate.py end <KEY> <stage>`. A refused or failing `begin` or `end` is noted in the record and the
   stage goes on. The base of the change is the branch `base`. Afterwards copy only the record back. A check whose record is missing does not count,
   whatever the agent reported.

   They agree when compliance says `clear`, the review `merge` and the test `pass`. Otherwise:
   - `block`, `change` or `fail`: fix the kind of fault, not only the case they found. Say in the build record what kind it
     is, why it was possible and which other members of it you tried. Commit, and repeat this step with **new** agents.
     A second failure of the same kind means the design is wrong: change the design, do not add another case.
     After the third round without agreement do not ask and do not go on as before: say in the build record what all
     failures have in common, then change the design, or move what cannot be met here into the ticket it belongs to.
     After the sixth, write a request in `admin/requests/`, block the ticket on it and take the next one. Loosening a
     check is never the way out without the maintainer.
   - `park`: stop and bring the ticket to the maintainer.

   Tick the Definition-of-Done items that both records show as proven, and no others.
3. **Retro.** Commit the records first, read what `git commit` prints and check that `git status` is clean: the scan
   may have refused one, and a clone holds only what is committed. Then start the `supervisor` agent with the key, a
   clone made as in step 2 and the record path inside it.
4. **Settle every proposal** and fill in its Outcome in `retro.md`:
   - `fix`: apply it, or drop it with a reason. If it would loosen a gate, it is not a `fix`.
   - `ticket`: the last resort. First see whether it is small enough to fix now after all. Otherwise look through the
     open tickets and add it to the Definition of Done of one that is really about the same thing. Only when there is
     none, create one with `tools/board.py new`.
   - `maintainer`: write `admin/requests/<date>-<slug>.md`. Never apply it.

   Make all changes to anything but records together, commit them and repeat step 2 once, not the retro. The board
   tool checks this: each of the three counts only for the code it saw.
5. **Close.** Mark it on the page with `python3 tools/devstate.py begin <KEY> close coordinator`; a refused or failing
   mark is noted in the record and the close goes on. Tick the items that only the retro and its settled proposals could
   prove. Then `python3 tools/board.py move <KEY> done`, and `python3 tools/devstate.py end <KEY> close`. Validate the
   board, commit, push, wait for CI to be green.
6. **Merge without asking**, when `python3 tools/board.py ready <KEY>` agrees, the pushed commit is the one it names
   and CI is green on it: `gh pr merge <number> --merge --delete-branch --match-head-commit <hash>
   --author-email <the address from git config user.email>`; without the address GitHub publishes the account's own.
   Never use `--admin`. A change that needs the maintainer (`RULES.md` §4) is brought to them instead. An update of the
   branch from `main` needs no new round when only files equal to `main` changed; `ready` decides, and any other change
   needs a new round. The merge hands the change over to the deploy (stage 12, `infra/prod-server/README.md`): the
   server's timer takes the new `main` within ten minutes, checks its health and rolls back by itself; a rollback is an
   alarm at the next admin session's start, which reopens the ticket.
7. **Report** what was merged, what the review and the test found, and what became of each proposal.
8. **Next ticket.** Before picking one, start the `pm` agent on a clone of `main` to re-prioritise the board
   (`docs/workflow.md`, "Choosing the next ticket"); give it a record path outside the clone and copy the record to `runs/<KEY>/NN-pm.md` of the ticket it names. Take
   that ticket, or the next unblocked one in its rank. When nothing changed since the pm's last record (`docs/workflow.md`),
   its order stands and the pm is not run again.

When an agent returns, put the token count its task reports into `tokens_out` of its record as
`total <n>`, and the model it ran on into `model`, until the run-log tool (AP-3) does it. `board.py ready` and
`move done` refuse a latest compliance, review or test record whose `model:` or `tokens_out:` is empty.

If the named agent type is not available in the session, start a general-purpose agent with the model named in
the agent's file and tell it to follow `.claude/agents/<name>.md`.
