---
ticket: AP-62
stage: plan-decision
role: decider
result: approved-with-conditions
commit: dd5843828d9de34115daa0b48d1ee77169d7f518
model: opus
tokens_out: total 121140
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Approved, with thirteen conditions. The plan's two rules are the right ones: one closed vocabulary of stages and roles
that tests compare, and a CI step that finds every committed `test_*.py` on an allow-list. Four things in the plan are
wrong or missing, and the conditions change them:

- **The close stage is put in the wrong place.** The plan has deploy, then close "once it is live", then retro. The
  real order is test, retro, close, merge, deploy (`docs/workflow.md` below the path table, `finish` steps 3 to 6). Also,
  `board.py move done` refuses a ticket that has no finished retro. Condition 1 fixes the order.
- **The allow-list matches substrings.** A line such as `python3 tools/tests/test_devstate.py || true`, an `echo`, a
  trailing comment, or a step with `continue-on-error: true` would count as "run" while a red test leaves CI green.
  That is the fault this ticket exists for. Conditions 4 and 5 fix this.
- **The guard has no rows of broken versions.** The `finish` skill asks for one row per case, each with its broken
  version, applied by a committed script. The plan lets "the tester pick which". Condition 7 adds the rows.
- **The clean-environment check is refused.** The plan's command sets `HOME=`, and `.claude/hooks/private_data.py`
  denies any command that does. Condition 10 gives a command that the hook lets through, measured here.

Nothing needs the maintainer.

## The proposal

`runs/AP-62/04-plan.md` (planner, at 0a5e255, committed as f92dc79), cleared by `runs/AP-62/05-compliance-plan.md`
at f92dc79, whose three notes bind beside these conditions. I read the proposal with these:

- the ticket `board/backlog/003-AP-62.md` and `runs/AP-62/01` to `03`;
- `CLAUDE.md`, `RULES.md`, `docs/workflow.md` (the path, the Roles table, the decider) and the first paragraphs of the
  `finish` skill;
- `runs/AP-61/06-plan-decision.md`, for its shape. It is not on `main` yet; I read it at f963780 on AP-61's branch.

I checked the plan's claims against the code at dd58438:

- in `tools/devstate.py`: `STAGES`, `ROLES`, `WORKFLOW`, `DECIDED`, `STEPS`, `ROLE_WORDS`, `ALWAYS`, `markers`, `begin`
  and `state`;
- in `tools/tests/test_devstate.py`: the stage test, the table test, the `World` harness and its Git identity;
- `.github/workflows/ci.yml`, `docs/templates/run-record.md`, the `--self-test` code of `board.py` and
  `check_private.py`, the four hooks, and `board.py`'s close check.

## What I checked myself

| Claim | Found at dd58438 |
|---|---|
| `test_devstate.py` is red on `close` | Yes: 67 tests, 1 failure, `['close'] != []`, in 23.5 s under `env -i PATH=/usr/bin:/bin`. The same in a `--depth 1` clone, which is what `actions/checkout` makes. No other test needs `HOME`, a Git identity or full history. |
| Stage and role values in record frontmatter | Stages: the 14 of `STAGES`, plus `close` (1). Roles: `compliance`, `reviewer`, `developer`, `tester`, `pm`, `supervisor`, `decider`, `planner`, plus `coordinator` (1). The pairs include `(plan, decider)` 2, `(plan, pm)` 1 and `(deploy, developer)` 4. One file has frontmatter but no `stage:` or `role:`: `runs/AP-18/reference-episode.md`, which is evidence, not a record. |
| Committed `test_*.py` files | **13**, the same as the ticket. The plan's "18 on 0a5e255" is wrong. Its own list of how each file is run has the 13 right. |
| Test code under other names | None that uses `unittest`. But 7 committed `seen_to_fail*.py` scripts exist, and CI runs none of them: `infra/monitor/`, `infra/prod-server/` (2), `services/runner/` (2), `runs/AP-28/` and `runs/AP-33/`. |
| Self-tests | `board.py --self-test` runs `discover -p test_board.py`. `check_private.py --self-test` runs `-p test_check_private.py`. Both pairings are true today. |
| The board job's time | 1 min 59 s in CI run 50264802808 (0a5e255, `main`). Adding about 25 s, or twice that on a slower runner, keeps it well inside 5 minutes. |
| Python | 3.14.4 here. `ubuntu-latest` ships an older Python 3. `test_devstate.py` has never run under it. |
| `coordinator` and the Lab | `ROLE_WORDS` has no line for it, so the page would say "Runs a stage of the workflow." The Roles table in `docs/workflow.md` lacks `coordinator`, and also `planner`, which `ROLES` already has. |
| The plan's commands under the hooks | I ran each through `private_data.py`, `merge_email.py` and `usage_guard.py`. `env -i PATH=… HOME=… python3 …` is **denied**: `private_data.py`'s `GIT_SETTINGS` matches `HOME=`. Without `HOME=` it passes. These pass: `python3 tools/check_ci_tests.py [--table]`, `git ls-files -z`, `git add` and `git rm --cached` of a scratch file, `git checkout -- .github/workflows/ci.yml`, `PYTHONDONTWRITEBYTECODE=1 python3 -B …` and `python3 -B tools/tests/test_check_ci_tests.py`. |

## Rulings

1. **`coordinator` is accepted as a role. This is not a loosening (RULES §4).** `ROLES` is a closed list of words the
   page may show. Adding one fixed word that a reviewer reads in code makes nothing refused today and unsafe accepted.
   The alternatives were worse:
   - **Rewriting AP-54's record** would change a committed record, which is never done.
   - **Calling the close session `developer`** would be untrue. The coordinating session closes, and it spawns the
     builder.

   The word must be propagated like any other decision (RULES §7): condition 2.
2. **Stage order on the Lab follows what really happens, not the table's numbering.** Close (13) comes before the
   merge, and the deploy (12) comes after it. `STEPS` must match the `finish` skill and `board.py`. If it does not, the
   Lab tells viewers the wrong next step, and on a stream that is the visible kind of wrong.
3. **An allow-list accepts exact forms and denies the rest** (the `finish` skill: "a list of what is bad is never
   complete"). Matching substrings is a deny-list in disguise: everything that contains the path passes. The plan
   accepts that a pull request reviewer would see sabotage. That is true, but the cases above are not sabotage. They are
   ordinary edits (`|| true` while debugging, `continue-on-error` on a slow step) that turn the step into the silent red
   this ticket is about.
4. **Adding an entry to `.github/ci-not-run.txt` later is loosening a gate** (RULES §4): it takes a test out of CI. The
   list file says so in its header comment. A ticket that wants to add an entry files a request in `admin/requests/`.
   This applies the existing rule. It is not a new one.
5. **The `seen_to_fail*.py` scripts belong to the same kind, but not to this ticket.** They prove that tests can fail,
   they rot when the code moves, and CI never runs them. Some need a browser, so running them in CI is a heavy decision
   with a cost, and it belongs with AP-36 (the regression suite). Here they are only named (condition 12), and the pm
   gets a note.

## Conditions (numbered; T = for the tester)

1. **`STEPS` follows the real order.** The chain is: test (`pass`) → retro (`written`) → close (`merged`) → deploy.
   From deploy, `live and healthy` → done and `rolled back` → build. The expected step from each is the first of those.
   - The close line reads: "moves the ticket to done once compliance, review, test and the retro agree; the merge
     follows".
   - `test` keeps `fail` → build.
   - A new test follows `expected` from `test` and asserts `["test", "retro", "close", "deploy", "done"]`.
   - That test is seen to fail on the plan's version (deploy → close → retro) and on the code at dd58438.
   - This replaces the `STEPS` text of the plan's DoD 1.
2. **`coordinator` is propagated.**
   - `ROLE_WORDS["coordinator"]` gets a fixed sentence: "Runs the finish skill's close and merge; never writes a
     verdict."
   - `docs/workflow.md`'s Roles table gets a `coordinator` row and a `planner` row.
   - A new test asserts that `set(devstate.ROLES)` equals the roles named in that table. It is seen to fail at dd58438.
   - Step 5 (Close) of the `finish` skill gains the mark: `python3 tools/devstate.py begin <KEY> close coordinator`
     before the move, and `end <KEY> close` after it, under the same "a refused mark does not stop the stage" rule.
   - `last_updated` is bumped where the frontmatter has it.
3. **The record tests miss no record.** The stage and role tests read only the frontmatter, as planned. Every
   `runs/*/*.md` whose first line is `---` must have both a `stage:` and a `role:`, except the files on a named list in
   the test. At dd58438 that list has one file: `runs/AP-18/reference-episode.md`.
   - Broken version: a scratch record whose frontmatter has no `role:` must make the test fail.
   - The test prints values only as the plan says: a plain word, else `(not a plain word)`.
4. **A run proof is a whole line in an exact form.** Strip the leading `- `, the leading `run:`, a `|` and spaces.
   The line that is left counts only if it is exactly one of these:
   - `python3 <path>` or `python3 -B <path>`, where `<path>` equals a tracked path;
   - `python3 -m unittest discover -s <dir> -p <name>`, where `<dir>` is the file's parent folder, `<name>` is the file
     name, and neither has a glob character;
   - one of the commands in the self-test table, exactly.

   Anything else on the line disqualifies it: `echo`, `|| true`, `;`, `&`, a trailing `#`, or a path that only
   contains the test's path (`…/test_a.py.bak`, `x/tools/…`). Comment and `name:` lines never count. All 13 present run
   lines already have these forms.
5. **The checker refuses what hides a red step.** It exits 1 with a fixed sentence when `ci.yml` has any of these keys,
   in any job or step:
   - `continue-on-error:`, which lets a red step leave the job green;
   - `if:`, which can skip a step;
   - `shell:`, which can drop `bash -e`, so that the first line of a multi-line `run:` block fails unseen.

   None occurs today. The match is on a YAML key, so the shell `if` inside the `private` job's script does not count.
6. **Each self-test pairing is proven from the tool's own source.** The table entry for `tools/tests/test_board.py`
   holds only if `tools/board.py` contains `"-p", "test_board.py"`. The same holds for `check_private.py` and
   `"test_check_private.py"`. Broken version: renaming that string in a scratch copy makes the checker fail.
7. **The guard's rows, per the `finish` skill.** The build record has one row per case the checker must stop, never one
   row for a group, each with the broken version that lets the case through. The cases are:
   - an unrun test file;
   - a listed file that does not exist, or is not tracked;
   - a listed file that the workflow also runs;
   - an entry with no reason, or a reason under 20 characters;
   - a list entry with a glob character, or a folder;
   - a self-test command missing from the workflow (6);
   - a glob `-p` pattern;
   - a path only in a comment line, or only in a `name:` line;
   - each disqualifier of condition 4;
   - each key of condition 5.

   The devstate vocabulary gets rows too:
   - `close` taken out of `STAGES`;
   - `coordinator` taken out of `ROLES`;
   - `close` taken out of the template;
   - the plan's `STEPS` order (1);
   - a table row dropped (2);
   - the role-less record (3).

   A script committed with the change applies each version as an exact-text replacement that it asserts occurs once. It
   runs the tests with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`. The build record lists each version with the test
   that failed.
8. **Every file the checker reads is fed bad input.** The files are `ci.yml`, `.github/ci-not-run.txt` and the output
   of `git ls-files`. `test_check_ci_tests.py` feeds each of the two files:
   - bytes that do not decode;
   - content of another shape (a list line without `: `, a workflow that is not text lines);
   - a folder;
   - a named pipe;
   - a link to nowhere.

   Each one gives exit 1 and a fixed sentence, never a wait and never a traceback. A missing list means deny: it is the
   guard's own policy file. Git failing (the folder is not a repository) gives exit 1 too. The fixture repository needs
   only `git init` and `git add`. If it commits, it sets the `GIT_AUTHOR_*` and `GIT_COMMITTER_*` variables as
   `test_devstate.py`'s `World` does, so that it passes on a runner with no Git identity.
9. **The not-run list is exact and says what adding to it means.**
   - Each entry is one tracked file's exact path.
   - The header comment states ruling 4 in one sentence.
   - The one entry is `infra/prod-server/test_deploy_live.py`, with the plan's reason.
10. **(T) The clean-environment run uses a command the hooks allow.** From a fresh clone of the branch, the tester runs
    each of these alone:
    - `env -i PATH=/usr/bin:/bin python3 -B tools/tests/test_devstate.py`
    - `env -i PATH=/usr/bin:/bin python3 -B tools/tests/test_check_ci_tests.py`
    - `env -i PATH=/usr/bin:/bin python3 tools/check_ci_tests.py`

    It does this in a `--depth 1` clone as well. `HOME=` is never written in a command: `private_data.py` denies it.
    The record states that the first command fails at dd58438 with `['close'] != []` (I saw this, 23.5 s) and passes
    on the branch.
11. **(T) CI is read, not assumed.** The tester's record quotes these from the pull request's CI run:
    - that the devstate step and the checker step pass;
    - the checker's one line;
    - the board job's duration, against the 1 min 59 s of run 50264802808 and the 5-minute limit;
    - the Python version the runner used, against 3.14.4 here.

    A failure that appears only under CI's Python is fixed in code that runs on both. It is never skipped, never
    pinned to a version with a new action, and never moved to the not-run list.
12. **The table and the counts are right.** At dd58438 there are 13 `test_*.py` files (not 18), so the branch has 14.
    - `check_ci_tests.py --table` prints 14 rows, and a test asserts that the rows are exactly the `test_*.py` files of
      `git ls-files`.
    - The checker's docstring and the build record name the 7 `seen_to_fail*.py` scripts as outside its scope, with
      ruling 5.
    - The build record's "For the pm" section asks for a ticket, or a comment on AP-36, about them.
13. **(T) The tester fools the allow-list itself.** This is separate from the committed script. On scratch copies of
    `ci.yml` in its own clone, the tester tries each of these, and each must give exit 1 and name
    `tools/tests/test_devstate.py` or a fixed sentence:
    - `run: echo python3 tools/tests/test_devstate.py`;
    - the devstate line with ` || true` appended;
    - `continue-on-error: true` on the devstate step;
    - the devstate step rewritten as `discover -s tools/tests -p "test_*.py"`.

    It also does the plan's tester checks 1 and 2 of DoD 5:
    - it removes the step, then puts it back with `git checkout -- .github/workflows/ci.yml`;
    - it runs `git add` on an empty `tools/tests/test_zzz_new.py` and sees exit 1, lists the file in the not-run list
      and sees exit 0, then removes it with `git rm --cached` and deletes the file. Nothing is committed or pushed.

## Requests for the maintainer

None. Ruling 1 is not a loosening. Ruling 4 applies RULES §4 as written. No money, account, licence or public content
is involved.

## What would make me revisit

- **AP-61, or any other branch, merges first and adds a `test_*.py`.** That is the checker's first real case. The test
  file must then be added to `ci.yml` on whichever branch merges second. It is not added to the not-run list.
- **A step genuinely needs `if:` or `shell:`.** Then condition 5 is narrowed to that step by a recorded decision. It is
  not dropped.
- **The board job goes above 4 minutes in CI.** Then the devstate step moves to a job of its own. It is not shortened
  by skipping tests.
- **The coordinating session stops being the one that closes** (the foreman, AP-8). Then the close row's role is
  decided again. `coordinator` stays accepted, because records name it.

## Workflow observations

- The planner checked its commands by reading, not by running them through the hooks. The `HOME=` denial was only
  found by feeding the command to `private_data.py`. A plan's check commands could be run through the hooks at the plan
  stage, by the planner, with a small script. This record's scratch probe took one call.
- The result values in the template (`decider: … sent-back`) and in `STEPS` (`rejected`) are a third vocabulary kept in
  two places. It is out of this ticket's Definition of Done. It is noted for the retro.
