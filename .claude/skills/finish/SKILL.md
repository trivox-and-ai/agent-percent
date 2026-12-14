---
name: finish
description: Finish a built ticket with an automatic review by one agent and a retro by another, then close it in its pull request. Use as soon as a ticket's build is committed, without being asked.
---

# Finish a built ticket

Runs after the build of `<KEY>` is committed on its branch with a build record. The session that built the ticket
runs these steps but never writes the verdict or the retro itself.

1. **In review.** `python3 tools/board.py move <KEY> in-review`. Commit, push, open the pull request.
2. **Review.** Start the `reviewer` agent with only the key, the branch and the record path
   `runs/<KEY>/NN-review.md` (`NN` is the next free two-digit number). Do not describe the change to it.
   - `change`: fix the blocking findings, add what was done to a new build record, commit, and review again with a
     **new** reviewer agent. After the third `change`, stop and bring the ticket to the maintainer.
   - `park`: stop and bring the ticket to the maintainer.
   - `merge`: tick the Definition-of-Done items that the review lists as proven, and no others. Fix a note now
     only if the fix is trivial; otherwise name it in the pull request. Anything beyond a trivial fix needs a new
     review.
3. **Retro.** Start the `supervisor` agent with only the key.
4. **Settle every proposal** and fill in its Outcome in `retro.md`:
   - `fix`: apply it, or drop it with a reason. If it would loosen a gate, it is not a `fix`.
     If a fix changes code (a tool, a test, a hook or CI), commit it and run a new review (step 2) before closing;
     do not repeat the retro.
   - `ticket`: create it with `tools/board.py new`.
   - `maintainer`: write `admin/requests/<date>-<slug>.md`. Never apply it.
5. **Close.** Tick the items that only the retro and its settled proposals could prove. Then
   `python3 tools/board.py move <KEY> done`; it refuses while a review, the retro or an Outcome is missing.
   Validate the board, commit, push and wait for CI to be green.
6. **Hand over.** Ask the maintainer to merge. Report the verdict, the findings and what became of each proposal.

When an agent returns, put the token count its task reports into `tokens_out` of its record as
`total <n>` until the run-log tool (AP-3) does it.

If the named agent type is not available in the session, start a general-purpose agent with the model named in
the agent's file and tell it to follow `.claude/agents/<name>.md`.
