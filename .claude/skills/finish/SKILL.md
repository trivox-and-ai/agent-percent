---
name: finish
description: Finish a built ticket - review and test by two separate agents, a retro by a third, then close and merge it without asking. Use as soon as a ticket's build is committed, without being asked.
---

# Finish a built ticket

Runs after the build of `<KEY>` is committed on its branch with a build record. The session that built the ticket
runs these steps but never writes a verdict, a test result or the retro itself.

Every commit on the branch holds only this ticket's work and records. Other tickets and decisions that travel along
get a commit of their own.

1. **In review.** `python3 tools/board.py move <KEY> in-review`. Commit, push, open the pull request.
2. **Review and test**, at the same time, on the same commit. Record paths are `runs/<KEY>/NN-review.md` and
   `runs/<KEY>/NN-test.md`, `NN` being the next free two-digit numbers. Do not describe the change to either agent.

   Each agent gets a clone of its own in the scratch directory and never learns the path of the real checkout:

       git fetch -q origin && git clone -q --no-hardlinks . <dir>
       git -C <dir> fetch -q origin refs/remotes/origin/main:refs/heads/base
       git -C <dir> switch -q --detach <hash> && git -C <dir> remote remove origin

   Give `reviewer` and `tester` the key, their clone, the commit and a record path inside the clone. The base of the
   change is the branch `base`. Afterwards copy only the record back. A check whose record is missing does not count,
   whatever the agent reported.

   They agree when the review says `merge` and the test says `pass`. Otherwise:
   - `change` or `fail`: fix what they found, add a build record, commit, and repeat this step with **new** agents.
     After the third round without agreement, stop and bring the ticket to the maintainer.
   - `park`: stop and bring the ticket to the maintainer.

   Tick the Definition-of-Done items that both records show as proven, and no others.
3. **Retro.** Start the `supervisor` agent with the key, a clone made as in step 2 and the record path inside it.
4. **Settle every proposal** and fill in its Outcome in `retro.md`:
   - `fix`: apply it, or drop it with a reason. If it would loosen a gate, it is not a `fix`.
   - `ticket`: the last resort. First see whether it is small enough to fix now after all. Otherwise look through the
     open tickets and add it to the Definition of Done of one that is really about the same thing. Only when there is
     none, create one with `tools/board.py new`.
   - `maintainer`: write `admin/requests/<date>-<slug>.md`. Never apply it.

   Make all changes to anything but records together, commit them and repeat step 2 once, not the retro. The board
   tool checks this: a review and a test count only for the code they saw.
5. **Close.** Tick the items that only the retro and its settled proposals could prove. Then
   `python3 tools/board.py move <KEY> done`. Validate the board, commit, push, wait for CI to be green.
6. **Merge without asking**, when `python3 tools/board.py ready <KEY>` agrees, the pushed commit is the one it names
   and CI is green on it: `gh pr merge <number> --merge --delete-branch --match-head-commit <hash>
   --author-email <the address from git config user.email>`; without the address GitHub publishes the account's own.
   Never use `--admin`. A change that needs the maintainer (`RULES.md` §4) is brought to them instead.
7. **Report** what was merged, what the review and the test found, and what became of each proposal.

When an agent returns, put the token count its task reports into `tokens_out` of its record as
`total <n>` until the run-log tool (AP-3) does it.

If the named agent type is not available in the session, start a general-purpose agent with the model named in
the agent's file and tell it to follow `.claude/agents/<name>.md`.
