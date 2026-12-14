---
ticket: AP-14
stage: retro
role: supervisor
result: done
model: claude-opus-5-5
tokens_in:
tokens_out: total 93721
started: 2026-12-14
ended: 2026-12-14
---

## Summary

The look at the plan was worth its price: it stopped a hole before any code existed. The rounds after the build cost
about 475000 tokens, and only the tester stopped anything. One way around the git hooks is still open: the last review
saw it, and called it a note against its own instructions.

| Stage | Assessment |
|---|---|
| Plan 1 and 2 | Clear and short. The first guarded the private list only against the file tools. |
| Compliance at the plan | The most useful new stage: one real block, settled in one round, for 71512 tokens. |
| Build 1 | Wide and well proven: each check was switched off and a test failed. It missed upper-case host names, paths made of variables, and the time limit that AP-17 had already taught. |
| Compliance at the change, 3 looks | All `clear`, 83072 tokens. Each said that the private list is missing, and nothing came of it. The first says `STATUS.md` names this; it does not. |
| Review, 3 rounds | All `merge`, 146815 tokens, no blocking finding. The first two passed code that the test failed. The third found the open way around and did not block. |
| Test, 3 rounds | 245840 tokens. The first two each found real holes; the third ran the failed case first and passed. It did not try a git alias. |
| Builds 2 and 3 | Small, with new cases seen to fail first. Build 3 fixed the cause: the hook gives up before its timeout and denies. |

| # | Proposal | Evidence | Kind | Outcome |
|---|---|---|---|---|
| 1 | `.claude/hooks/private_data.py`, `git_problem`: also deny any word that starts with `alias.` (case ignored), which covers `git -c alias.x=...` and `git config alias.x ...`. In the docstring, name what stays open: removing or changing the installed hook files, and git's low-level commands such as `commit-tree`. Add both alias forms to `tools/tests/test_check_private.py` and see them fail first. | Run for this retro: the hook allows `git -c alias.p="push --no-verify" p origin main` (exit 0), and in a throwaway repository that push got past a pre-push hook that refuses. `15-review.md`, note 1, saw the hook allow it and says the docstring does not name it. CI is no safety net here: it runs after the push, when the content is already public, and it never has the private list. | fix | applied |
| 2 | Write `admin/requests/<date>-private-list.md`: the maintainer runs `python3 tools/check_private.py install` and fills the list. Link it in the open items of `STATUS.md`. | `06`, `10` and `14-compliance.md` each ask the maintainer for this, but no request exists and `STATUS.md` does not mention the list. The scan still warns in this clone, so names and streets are checked nowhere. `RULES.md` §4 asks for a request. | maintainer | request written and linked in STATUS.md |
| 3 | `.claude/skills/finish/SKILL.md`, start of step 3: "First commit the records of step 2, read what `git commit` prints, and check that `git status --short` lists none of them; the clone holds only what is committed." | This retro's clone lacked records 14 to 16. The session reports that the scan had refused their commit and that it had sent the error output to `/dev/null`. The clone's commit, `8f20820`, has none of the three. | fix | applied |
| 4 | `.claude/agents/reviewer.md`, Verdict paragraph, after "unless the guard's own file names that limit", add: "; that a later check such as CI might catch it does not make it a note". | `15-review.md` lists ways around the git guard, "none named in its docstring", and makes them notes because "CI is the backstop". The sentence on ways around a guard came from the AP-15 retro for this very case. | fix | applied |
| 5 | `.claude/hooks/private_data.py`, `gh_problem`: add `except TimeoutError: raise` before `except OSError`, so that `main` gives the true reason. Extend the time-limit test to check the message. | `16-test.md`, first note: at the 30-second limit the denial says that a file cannot be read. `TimeoutError` is a kind of `OSError`. An agent would look for a broken file. Worth doing only together with 1, which changes the same file. | fix | applied |

## What was done

Read the ticket, its sixteen records, the test evidence of round 3, the log and file list of `base..HEAD`, the rules,
the `finish` skill, the three checking agents, both hooks, the scan, the settings, the open workflow tickets and the
retros of AP-13, AP-15 and AP-17. Records 14 to 16 were added to the clone while the retro ran.

## Evidence

The hook, fed as JSON; no GitHub command was run:

    2 git commit --no-verify -m x
    0 git -c alias.x="commit --no-verify" x -m y
    0 git -c alias.p="push --no-verify" p origin main
    0 git config alias.p "push --no-verify"
    0 rm .git/hooks/pre-push

A throwaway repository with a local remote and a pre-push hook that always refuses: the plain push ends with 1, the
push through the alias with 0.

- A search of `STATUS.md` for `list`, `scan` and `compliance`: no match. `admin/requests/` holds two requests, neither
  about the list.
- `check_private.py files` also reads files that are not committed yet: an address in a new file was refused.

## Decisions and open points

- Proposals 1, 3, 4 and 5 change code or agent files, so they cost one more round of all three checks, about 160000
  tokens by the rounds so far. Proposal 1 justifies it; the others should travel with it.
- The merge hook has no time limit of its own and is slow on very long commands (`16-test.md`, group 5). The
  private-data hook denies the same command, so nothing is proposed.
- No deletion is proposed: this ticket showed no rule to be useless.

## Workflow observations

- Known cost: 547239 tokens for eleven checks. Plans and builds are not counted. The three rounds after the build cost
  166328, 137525 and 171874, so a small fix costs as much to check as the whole change. Compliance kept to what had
  changed and stayed near 24000; review and test started over each time. Letting them do less in a later round would
  loosen a gate and is the maintainer's to decide; with one ticket of three rounds it is not proposed yet.
- Came back: a review that merges what the test fails (AP-13, AP-17), and a way around a guard explained as harmless
  (AP-15, AP-17).
- Other work still travels on the branch (`36c993b`, `e96440e`), now in commits of its own as the skill allows. Two
  reviews (`07`, `11`) noted the first and `15-review.md` the second.
- The scan proved itself on its own ticket: it refused a record that quoted a public address. The failure was in how
  the refusal was read, not in the check.
- Several agents were denied commands that only named the private folder or a GitHub command. The message names the
  way out, the file tools, and it worked.
