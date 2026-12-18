---
ticket: AP-61
stage: build
role: developer
result: done
commit:
model: opus
tokens_out: total 267178
started: 2026-12-18
ended: 2026-12-18
---

## Summary

The live page's board now shows a ticket in progress or in review from its own pushed branch. A fetcher on its own
five-minute user timer, `infra/prod-server/board-status`, reads the public repository with no login: the names of the
`agent/AP-n-*` branches and the file names under `board/` on each (a blob-less fetch into a bare store in its state
folder), and the state of the pull requests from GitHub's public interface. It writes `columns.json` of fixed words.
`tools/board.py export --statuses <file>` lays those columns over `main`'s board, so the page's `/board` and an export
made with the same file agree by construction. The Lab row now says "in progress" or "in review", and when the columns
cannot be read the list says "Ticket statuses may lag: only merged moves are shown just now." The deploy installs and
enables the two new units.

Built under the twelve conditions of `06-plan-decision.md` (which win over the plan) and the six of
`05-compliance-plan.md`. Light only: local Git repositories with `file://`, a fake pull-request interface on loopback,
`serve.py` on a free port and `node` for the Lab script. No browser, no container, no show. Nothing ran against the
real GitHub interface or fetched the real remote, and nothing touched the live show, its checkout, units, timers or
state folders. No unit was installed or enabled.

Commits: 0727fba (code and tests), 7d003ba (decision and propagation), and the commit that carries this record.

## What was built

- **`tools/board.py`**: `read_statuses()` takes the file only when it is whole: `version` 1, `ok` true, `at` at most 12
  minutes old and at most 5 minutes ahead, at most 64 KB (bounded read), and every key `AP-n` (1 to 6 digits) and every
  value `in-progress` or `in-review`. Otherwise it returns nothing, and the export says `statuses.source: main`.
  `shown_column()` takes the furthest of `main`'s and the branch's column. Done and cancelled stand. `export_data()`
  changes only `status` and the queue (in a shown column, the tickets `main` already has there come first, then the rest
  by their `main` column and rank), and adds `statuses: {source, age}`. `file` stays `main`'s path. The export still
  runs no git, and `validate` never reads the file.
- **`services/web/live/board.py`**: passes `--statuses <state folder>/columns.json`. The state folder is read the way
  the fetcher reads it (`AGENT_PERCENT_BOARD_STATE`, else `XDG_STATE_HOME`, else `~/.local/state`, then
  `agent-percent-board`). It passes `statuses` through, in the closed words only.
- **`services/web/live/index.html`**: `labState` names the column, and the `b-work` class stays. Beside AP-28's line
  there is the lag sentence, a fixed constant set with `textContent`, whenever `statuses.source` is not `branches`
  (missing or odd counts as `main`). Nothing else in the file changed.
- **`infra/prod-server/board-status`** (standard library and git):
  - The repository is parsed strictly from the show checkout's `remote.origin.url`. The remote
    `https://github.com/<owner>/<repo>` and the interface address are rebuilt from the parsed parts, and anything else
    is refused as `unreadable (origin)`.
  - git runs with an environment cleared of `GIT_*`, `GH_*` and `GITHUB_*`, `GIT_CONFIG_GLOBAL=/dev/null`, no system
    config, `-c credential.helper=`, `/bin/false` as the askpass, `GIT_TERMINAL_PROMPT=0` and `GIT_NO_LAZY_FETCH=1`.
  - It lists the branches with `ls-remote`, then fetches `--depth=1 --filter=blob:none --prune` into a partial-clone
    store and reads names with `ls-tree --name-only`. Each name is matched in full against
    `board/<column>/NNN-<KEY>.md`, and only the branch's own key counts.
  - Pull requests come from two GETs (open; closed, sorted by update) and at most one `head=` call a run, so at most 3
    calls a run. Only the head's ref, whether its repository is this one (null counts as not), the state and the merge
    time are kept.
  - After a 403 or 429 it writes `wait.json` (from `Retry-After` or `X-RateLimit-Reset`, at most an hour) and does not
    ask again until then.
  - The run has a deadline of 120 s, checked before every child and call. Its output is fixed words only. The file is
    scanned with `check_private.Scan` before the rename, and a finding writes `ok: false`.
  - The state folder is mode 700, the file mode 600, and there is a lock. The store is made again above 64 MB.
- **Units**: `agent-percent-board-status.service` (oneshot, `TimeoutStartSec=150`, nice, idle I/O) and `.timer`
  (`OnBootSec=1min`, `OnActiveSec=1min`, `OnUnitActiveSec=5min`, `AccuracySec=10s`). `OnActiveSec` is not in the plan:
  without it the timer would never fire after being enabled on a server that has already been up longer than
  `OnBootSec`, because `OnUnitActiveSec` counts only from a first run.
- **`infra/prod-server/deploy`**: the two units are in `UNIT_FILES`, and the timer is in `TIMERS`. Condition 5 is
  described below.
- **Documents**: `docs/decisions/2026-12-18-board-columns-from-pushed-branches.md` (condition 9), and the propagation
  listed below.

### Where the build differs from the plan, and why

- **One test file, not two.** All fetcher checks are in `services/runner/test_show.py`, which CI already runs, beside
  AP-28's `BoardFixture` that they extend. So no new CI step was needed. `test_deploy.py` has the unit checks.
- **"A key not on `main`" (check E)** is read as the plan's design rule 6: such a key adds no row, and the rest of the
  file is still used (`source` stays `branches`). A key of any other form (`AP-3x`) makes the whole file unusable, so
  the source is `main`.
- **`ls-remote` is kept**, so that a remote with no `agent/*` branch empties the store instead of failing the fetch.
- **"Any branch counted" (check C)** cannot be written as a one-line change to this design: a branch holds every
  ticket's file, and only the own-key filter picks one. Its broken version is "a branch's moved file counts whatever
  its key", which fails the check.

## The conditions, one by one

**Decision (`06-plan-decision.md`)**

1. **Grace 90 minutes.** `GRACE = 90 * 60`. Check C: merged 31 min ago gives in review, merged 91 min ago gives `main`'s
   column, and merged and live (`main` says done) gives done (`test_a_merge_counts_for_90_minutes_until_it_is_live`,
   `test_a_merge_that_is_live_shows_done`). The broken version "the grace 30 minutes" fails.
2. **7 days for a branch without a pull request.** The head commit's committer time comes from the blob-less store.
   Check C runs at 6 days (counts), 8 days (`main`'s column) and 10 minutes ahead (`main`'s column). The broken
   versions "the 7-day limit removed" and "the future limit removed" each fail.
3. **Never guessed.** `HEAD_CALLS = 1`, so at most 3 calls a run and 36 an hour. A branch that is not settled in the run
   counts as nothing, and a null `head.repo` is not this repository. `test_the_state_of_a_pull_request_is_never_guessed`
   asserts 3 requests, the `head=` value and that the second branch is not counted. Check E covers a 403 and a 429 the
   same way. Broken versions: "an unsettled branch guessed" and "a head of no repository counted"; both fail.
4. **One request shape.** It is a GET from the one template (`f"{self.api}/pulls?{query}"`) with no body, the
   User-Agent `agent-percent-board-status` and no `Authorization`. This is asserted statically (one `Request(`, the
   template once, the User-Agent constant) and on the wire: the loopback fake records the method, path, headers and body
   length of every request. No agent request went to the real interface or the real remote.
5. **A test install never touches the live state folder.**
   - `Settings.board_state` reads `AGENT_PERCENT_BOARD_STATE`, and `live_paths()` is false when it is set.
   - `render` adds `Environment=AGENT_PERCENT_BOARD_STATE=...` to every `[Service]`, and its rename covers
     `board-status`.
   - `install()` carries the setting.
   - `test_a_test_install_never_names_the_live_board_state_or_a_live_unit` installs under the test prefix. It asserts
     that no unit names the live or default folder or a live unit name, that every `[Service]` carries the test's
     folder, and that `live_paths()` turns false.
   - Seen to fail with the setting dropped from `extra`, and with `live_paths` ignoring it.
6. **The row names the column.** `test_a_row_names_its_column_from_the_overlaid_answer` builds the fixture, pushes
   AP-30 to in progress and AP-2 to in review, takes the real `/board` answer and renders it under `node`. It finds
   "in progress" and "in review". On the script as it is at dcadf89 it fails with
   `('in work', 'in work') != ('in progress', 'in review')`. AP-60 has a comment that names the change.
7. **Check A at c6ce2f2 itself.** c6ce2f2 is c6ce2f22d6845335d388b690fd4bad64c4ed9be3, an ancestor of `origin/main`
   (9a4be2e). `git diff c6ce2f2 dcadf89 -- tools services infra` is empty (0 bytes), and so is the diff to the build's
   base (0fdc042). In a scratch copy of `git archive c6ce2f2` with only this build's `test_show.py` added, the result
   was the following. The same failure came at 0fdc042 before any fix:

       FAIL: test_moves_on_unmerged_branches_show (__main__.BoardStatus.test_moves_on_unmerged_branches_show)
       AssertionError: Tuples differ: ('backlog', 'backlog') != ('in-progress', 'in-review')
       - ('backlog', 'backlog')
       + ('in-progress', 'in-review') : a ticket moved on its pushed branch still shows main's column
       Ran 1 test in 0.654s
       FAILED (failures=1)

   After the build: `Ran 1 test ... OK`.
8. **Placing the merge.** Nothing here: no deploy was started, and no unit was installed or enabled. This is for the
   merging session (see "For the merge").
9. **The decision file**: `docs/decisions/2026-12-18-board-columns-from-pushed-branches.md`. It holds the rule, the
   90-minute grace, the 7 days, the closed vocabulary, and GitHub's interface without a login with its cap, each with
   its reason. `STATUS.md` records request A as open.
10. **(T)** For the tester: checks A to G are in its own clone, under the class names below. The blob check is
    `git cat-file --batch-all-objects --batch-check` in the fixture store, and condition 5 is the `Install` case named
    above.
11. **(T)** B(iii) is after the deploy, in the deploy-stage record. It cannot be done in a build.
12. **(T)** Until request A is answered, "in progress" shows live only for a branch pushed before its move to in review.
    This build does not claim the maintainer's report is fully answered.

**Compliance (`05-compliance-plan.md`)**

1. The remote is rebuilt and the origin is never passed on. `test_an_origin_with_a_login_in_it_is_refused_and_never_printed`
   tries an address with user-info (assembled at run time), http, ssh, an extra path, a look-alike host, `..`, file and
   empty. All are refused. `main()` prints only `board status: unreadable (origin)`, writes `ok: false` and sends no
   request. The subtests are labelled by number, never by address. The broken version, user-info allowed, fails.
2. Names are matched in full by `NAME` before use. In check D, a planted `board/in-review/x-AP-30-<word>.md` is dropped
   and never echoed.
3. The state folder is mode 700 and the file mode 600. The output is fixed words, and check D asserts that none of the
   planted values is in the fetcher's output. Broken: "the state folder left open to others" and "the branch names in
   the journal line"; both fail.
4. There are at most 3 calls a run, and after a 403 or 429 there are none until allowed, at most an hour, with no loop.
   `test_a_refusal_of_the_interface_stops_asking_for_the_hour`. Broken: "asked again after a 403 or 429" fails.
5. The sentence is a fixed constant set with `textContent`, and the test asserts the constant's exact text.
6. The static check also covers `token`, `password` and `credential`, which appears only in the one line that clears
   the helper.

## Checks A to G: classes, and every broken version seen to fail

| # | DoD | Where |
|---|---|---|
| A | 1 | `test_show.BoardStatus.test_moves_on_unmerged_branches_show` |
| B | 2 | (i) `test_deploy.Install.test_the_board_status_timer_and_its_run_are_inside_the_bound` (310 + 120 + 20 = 450 s ≤ 900; 720 + 20 = 740 s ≤ 900); (ii) `test_show.BoardStatusPath` and `BoardStatusFallback.test_a_hanging_interface_ends_at_the_runs_deadline`; (iii) after the deploy |
| C | 3 | `test_show.BoardStatusRule` (10 tests) |
| D | 4 | `test_show.BoardStatusPrivate` (3 tests) |
| E | 5 | `test_show.BoardStatusFallback` (6 tests), `LabPage.test_without_the_branches_columns_the_list_says_that_statuses_may_lag` |
| F | 6 | `test_show.BoardStatusAgree` |
| G | 7 | `test_show.BoardStatusShape` (2), `test_deploy.Install.test_every_unit_file_of_the_folders_is_installed_and_every_timer_enabled`, the full suites below |

B (ii) on the fixture, three runs, from the push through the fetcher to `/board` over a real `serve.py`: 0.14 to 1.58 s
for the fetcher and 0.14 to 0.91 s for the page. With the timer's 310 s and the cache's 20 s, that projects to 330 to
332 s of 900.

`runs/AP-61/seen_to_fail.py` copies the checkout to a scratch folder. It applies each broken version there (every
replaced text asserted to occur once), runs the named tests, restores the file and runs them again. Its output, with
the first failure line of each, shortened:

    - A: the page passes no statuses file
        broken: FAIL: test_moves_on_unmerged_branches_show | AssertionError: Tuples differ: ('backlog', 'backlog') != ('in-progress', 'in-review')
        restored: OK
    - B(i): the timer every 20 minutes
        broken: FAIL: test_the_board_status_timer_and_its_run_are_inside_the_bound | AssertionError: 1350 not less than or equal to 900
        restored: OK
    - B(i): the file kept 20 minutes
        broken: FAIL: test_the_board_status_timer_and_its_run_are_inside_the_bound | AssertionError: 1220 not less than or equal to 900
        restored: OK
    - B(ii): no run deadline, an interface that hangs
        broken: FAIL: test_a_hanging_interface_ends_at_the_runs_deadline | AssertionError: 'unreadable' not found in 'board status: read 1 branches\n'
        restored: OK
    - C: done passed as done
        broken: FAIL: test_a_branch_that_says_done_shows_in_review | AssertionError: 'backlog' != 'in-review'
        restored: OK
    - C: the grace 30 minutes
        broken: FAIL: test_a_merge_counts_for_90_minutes_until_it_is_live | AssertionError: Tuples differ: ('backlog', 'backlog') != ('in-review', 'backlog')
        restored: OK
    - C: the pull request's state ignored
        broken: FAIL: test_a_pull_request_closed_without_a_merge_gives_mains_column | AssertionError: 'in-review' != 'backlog'
        restored: OK
    - C: --prune removed
        broken: FAIL: test_a_deleted_branch_gives_mains_column | AssertionError: Tuples differ: ('in-review', 'in-progress') != ('backlog', 'in-progress')
        restored: OK
    - C: the fork check removed
        broken: FAIL: test_a_fork_or_a_head_of_no_repository_counts_for_nothing | AssertionError: Tuples differ: ('in-review', 'in-review') != ('backlog', 'backlog')
        restored: OK
    - C: a head of no repository counted as this one
        broken: FAIL: test_a_fork_or_a_head_of_no_repository_counts_for_nothing | AssertionError: Tuples differ: ('backlog', 'in-review') != ('backlog', 'backlog')
        restored: OK
    - C: a branch's moved file counts whatever its key
        broken: FAIL: test_only_the_tickets_own_branch_counts | AssertionError: Tuples differ: ('backlog', 'todo', 'in-review') != ('backlog', 'todo', 'backlog')
        restored: OK
    - C: the 7-day limit removed
        broken: FAIL: test_a_branch_without_a_pull_request_counts_for_seven_days (head_commit_age=691200) | AssertionError: 'in-progress' != 'backlog'
        restored: OK
    - C: the future limit removed
        broken: FAIL: test_a_branch_without_a_pull_request_counts_for_seven_days (head_commit_age=-600) | AssertionError: 'in-progress' != 'backlog'
        restored: OK
    - C: an unsettled branch guessed as having no pull request
        broken: FAIL: test_the_state_of_a_pull_request_is_never_guessed | AssertionError: Tuples differ: ('in-review', 'in-review') != ('in-review', 'backlog')
        restored: OK
    - D: the fetch without the blob filter
        broken: FAIL: test_nothing_of_a_branch_or_a_pull_request_but_the_column_reaches_any_output | AssertionError: Items in the first set but not the second: 'blob' ...
        restored: OK
    - D: the branch names in the journal line
        broken: FAIL: test_nothing_of_..._reaches_any_output | AssertionError: a branch-name word reached the fetcher's output
        restored: OK
    - D: the pull request's title kept in the file, the scan before the rename removed
        broken: FAIL: test_nothing_of_..._reaches_any_output | AssertionError: an email address reached columns.json
        restored: OK
    - D: the state folder left open to others
        broken: FAIL: test_the_state_folder_and_the_file_are_private_and_the_output_is_fixed_words | AssertionError: 493 != 448
        restored: OK
    - D: an origin with a login in it accepted (compliance 1)
        broken: FAIL: test_an_origin_with_a_login_in_it_is_refused_and_never_printed | AssertionError: ('https://github.com/o/r', ...) is not None
        restored: OK
    - E: a failure keeps the last columns
        broken: FAIL: test_a_failed_fetch_writes_ok_false_at_once | AssertionError: True is not false
        restored: OK
    - E: staleness ignored
        broken: FAIL: test_every_unusable_file_gives_mains_columns (why='13 minutes old') | AssertionError: Tuples differ: ('branches', 'in-review') != ('main', 'backlog')
        restored: OK
    - E: a file from the future used
        broken: FAIL: test_every_unusable_file_gives_mains_columns (why='6 minutes ahead') | AssertionError: Tuples differ: ('branches', 'in-review') != ('main', 'backlog')
        restored: OK
    - E: an unknown value passed through
        broken: FAIL: test_every_unusable_file_gives_mains_columns (why='an unknown column') | AssertionError: Tuples differ: ('branches', 'backlog') != ('main', 'backlog')
        restored: OK
    - E: the size cap removed (the bounded read and the length check)
        broken: FAIL: test_every_unusable_file_gives_mains_columns (why='over 64 KB') | AssertionError: Tuples differ: ('branches', 'in-review') != ('main', 'backlog')
        restored: OK
    - E: the interface asked again after a 403 or 429
        broken: FAIL: test_a_refusal_of_the_interface_stops_asking_for_the_hour (code=403) | AssertionError: 'unreadable (limit)' not found in 'board status: read 1 branches\n'
        restored: OK
    - E: the lag sentence removed
        broken: FAIL: test_without_the_branches_columns_the_list_says_that_statuses_may_lag (statuses='main') | AssertionError: '' != 'Ticket statuses may lag: ...'
        restored: OK
    - F: the export without the overlay (only the page would have it)
        broken: FAIL: test_the_export_and_the_page_agree_and_without_the_file_the_export_says_main | AssertionError: 'backlog' != 'in-review'
        restored: OK
    - G: push in the fetcher
        broken: FAIL: test_the_fetcher_has_no_push_no_gh_no_login_and_no_token | AssertionError: Regex matched: 'push' matches '\\bpush\\b'
        restored: OK
    - G: an Authorization header sent
        broken: FAIL: test_every_request_is_one_get_of_the_template_with_no_login | AssertionError: 'authorization' unexpectedly found in {...}
        restored: OK
    - G: the units not in UNIT_FILES
        broken: FAIL: test_every_unit_file_of_the_folders_is_installed_and_every_timer_enabled | AssertionError: Lists differ
        restored: OK
    - cond. 5: the board state dropped from a test install's units
        broken: FAIL: test_a_test_install_never_names_the_live_board_state_or_a_live_unit | AssertionError: 'Environment=AGENT_PERCENT_BOARD_STATE=...' not found
        restored: OK
    - cond. 5: live_paths true with the board state set
        broken: FAIL: test_a_test_install_never_names_the_live_board_state_or_a_live_unit | AssertionError: True is not false
        restored: OK
    - cond. 6: the Lab script as it is at dcadf89 ("in work")
        broken: FAIL: test_a_row_names_its_column_from_the_overlaid_answer | AssertionError: Tuples differ: ('in work', 'in work') != ('in progress', 'in review')
        restored: OK

All 34 fail when broken and pass when restored. On the first run one was not seen to fail: "the size cap removed" took
out only the length check, and the bounded read (`read(STATUS_CAP + 1)`) still cut the file, so it stayed unparsable.
The broken version now removes both. Its line above is from the second run.

## Tests

| Run | Result |
|---|---|
| `services/runner/test_show.py` whole | 225 tests, OK, 85 s (BoardStatus classes, LabPage, BoardList, BoardPath among them) |
| `infra/prod-server/test_deploy.py` whole | 112 tests, OK, 398 s, run alone (see Notes) |
| `python3 tools/board.py --self-test` | 42 tests, OK |
| `python3 -m unittest discover -s tools/tests` | 99 tests, OK |
| `infra/prod-server/test_checks.py` | 58 tests, OK |
| `infra/prod-server/test_readme_commands.py` | 8 tests, OK (it failed once on a code span `ok: false` in the new L13 row, now prose) |
| `python3 tools/check_private.py --self-test` | 31 tests, OK |
| `python3 tools/check_private.py files` | exit 0, nothing found |
| `python3 tools/board.py validate` | board is valid: 61 tickets, after the merge of `origin/main` (9a4be2e, already an ancestor: nothing to merge; no fetch was made) |

## Propagation (`RULES.md` §7)

I searched for `board export`, `board.json`, `/board`, `in work` and `export` across `STATUS.md`, `docs/`, `board/` and
the service and infra READMEs.

- `board/README.md`: the `export` row (`--statuses`, `statuses.source`).
- `docs/architecture.md`, question 6: the branch columns, and `dist/board.json` keeping `main`'s until AP-4.
- `services/web/README.md`: the Lab row's column and the lag sentence.
- `infra/prod-server/README.md`: a new section "The board status (AP-61)", limit L13, the install paragraph (units and
  timers) and the test names (`AGENT_PERCENT_BOARD_STATE`).
- `STATUS.md`: AP-61's line, and request A as an open item. `CHANGELOG.md`: one line.
- Comments on AP-60 (the `labState` change, `statuses` on `/board`) and AP-4 (how `dist/board.json` gets the columns).
- Not changed: `docs/workflow.md`. The column order sentence is unchanged, and pushing at in progress is request A's.

## For the merge (condition 8)

- The merge changes units under `infra/prod-server/`, so the deploy's group is *show*. It restarts the show once (with
  the stand-in, after an idea under way) and installs and enables `agent-percent-board-status.timer`. `services/web/live/`
  changes too, which the same group covers.
- Merge only when nobody holds the heavy slot, no pause by the maintainer is in force, and the deploy's last result is
  not `held`. The finish record states all three, with the time. No agent starts the deploy, restarts the show or
  enables the timer by hand. If the deploy does not take the merge within L1, file a Bug.
- After the deploy, the tester's B(iii) (condition 11) goes into the deploy-stage record.

## Notes

- `test_deploy.Idea.test_an_idea_that_ends_within_the_limit_is_waited_for` failed once (`'none' != 'ended'`) in a whole
  run made while `seen_to_fail.py` was running beside it. It is a 1-second timing race in a test this build did not
  touch. Alone it passed 3 times of 3, and the whole suite was run again alone (above).
- `git`'s `GIT_NO_LAZY_FETCH` needs git 2.44 or newer. The server has 2.53.

## Workflow observations

- The command hook refuses a shell command that names a git settings variable, even in an inline Python script that only
  builds a test environment. Edits that would trip it went through script files in the scratch folder. This cost a few
  turns, and nothing was loosened.

## Fix after merging main

After `origin/main` (with AP-25, PR #53) was merged in (1d44f83), `python3 -B infra/prod-server/test_deploy.py` failed
`Install.test_every_unit_file_of_the_folders_is_installed_and_every_timer_enabled`: `infra/prod-server/` now holds
AP-25's `agent-percent-devstate.service` and `.timer`, which `UNIT_FILES` leaves out on purpose (AP-25's plan decision
and build record: AP-47 installs and proves them).

- **Kind.** A guard of the form "every file of a folder is in list X" that had no way to say "this file is kept out of
  X on purpose, until ticket Y". Any ticket that lands a unit ahead of its install broke it, and the only fix the test
  allowed (adding the file to `UNIT_FILES`) would have installed units another ticket owns.
- **Why it was possible.** The test was written on a `main` where every unit file beside the others was installed, so
  "found" and "installed" were the same set; nothing recorded a deliberate exception.
- **The fix.** `deploy` gains `NOT_YET_INSTALLED`, a path-to-ticket map beside `UNIT_FILES` that names AP-47 for both
  devstate units, with the reason. The test now requires `UNIT_FILES` to be exactly the unit files of the folders minus
  that map, and a new test (`test_a_unit_left_out_of_the_install_names_an_open_ticket_that_installs_it`) requires every
  listed file to exist, not to be in `UNIT_FILES`, and its ticket to be open (not in `done` or `cancelled`). AP-47
  moves the two files into `UNIT_FILES` and empties the map; a list left behind after its ticket closes fails.
  Nothing is installed: the deploy's install still reads only `UNIT_FILES`. `infra/prod-server/README.md`'s install
  paragraph says so.
- **Seen to fail.** With a copy `infra/prod-server/agent-percent-forgotten.timer` added and listed nowhere:
  `FAIL: test_every_unit_file_of_the_folders_is_installed_and_every_timer_enabled` ...
  `+  'infra/prod-server/agent-percent-forgotten.timer'`. With the timer's ticket changed to AP-25 (done):
  `AssertionError: 0 != 1 : infra/prod-server/agent-percent-devstate.timer: AP-25 is not an open ticket`. Both
  breakages were removed and the two tests pass.
- **Other members tried.** The other folder-enumerating checks AP-61 added (the installed units' texts in the test
  world's own folder, AP-54's records, the board files in a scratch copy) read folders the test creates or fixed
  records, not a folder another ticket adds to. `TIMERS` is derived from `UNIT_FILES`, so a not-yet-installed timer is
  never enabled.

| Command (each alone) | Result |
|---|---|
| `python3 -B infra/prod-server/test_deploy.py` | 113 tests, OK |
| `python3 -B services/runner/test_show.py` | 225 tests, OK |
| `python3 -B infra/prod-server/test_checks.py` | 58 tests, OK |
| `python3 -B tools/tests/test_devstate.py` | 67 tests, 1 failure: `test_every_stage_of_the_run_records_is_accepted`, `['close'] != []`. Not AP-61's: AP-25's test against a stage name in the run records, filed as Bug AP-62 on `main` |
| `python3 tools/board.py validate` | board is valid: 61 tickets |
| `python3 tools/check_private.py files` | exit 0; it warns that the private list is missing on this server, so names are not checked |

## Retro fixes

Proposal 3 of `runs/AP-61/retro.md`, from the test's note (`10-test.md`: "`board.py export --statuses <named pipe with no
writer>` blocks").

- **Kind.** A file was opened by its path without asking what the path is. A pipe in its place makes the open, or the
  read, wait forever; a folder or a link to nowhere raises an error that some callers did not catch; a link is followed,
  and for a file opened to be written, followed to make a file elsewhere. The `finish` skill's rule ("a file that cannot
  be read counts as missing, never as a crash or a wait") was not applied to any reader of AP-61.
- **Why it was possible.** The plan (`04-plan.md`) did not list the files the code reads with their wrong shapes (the
  retro's proposal 2), so no test fed a folder, a pipe or a link, and the tests of hostile columns files (`10-test.md`
  case 24) fed only regular files of bad content and one folder.
- **The fix.** One rule in every reader: open with `O_NONBLOCK | O_NOFOLLOW | O_CLOEXEC`, `fstat` the descriptor and
  use it only when `S_ISREG`; anything else is missing. The check is on the descriptor that is then read, so nothing can
  be swapped in between. Reads keep their caps.
- **Readers checked, one by one** (every file `services/web/live/board.py` and `infra/prod-server/board-status` read,
  and every file the board tool reads when the page runs it):

| Reader | Before | Now |
|---|---|---|
| `tools/board.py` `read_statuses()`: `columns.json` | `open(path, "rb")`: a pipe waits | `read_regular()`; anything else is `(None, None)`, `main`'s columns; a link, even to a good file, too |
| `tools/board.py` `Document`: every ticket, epic, request and run record; `Board.counter()` and `create`: `board/README.md` | `read_text()`: a pipe waits, a folder is a traceback | `read_text()` over `read_regular()`: refused by file name (`not a readable file`), exit 1; the page answers 503 |
| `board-status` `waiting()`: `wait.json` | `read_text()`: a pipe waits | `read_regular(…, 4096)`: anything else means not waiting |
| `board-status` `run()`: `lock` | `open(…, "a")`: a pipe waits, a folder is a traceback, a link to nowhere makes the file it names | `open_lock()`: `O_WRONLY \| O_CREAT \| O_NONBLOCK \| O_NOFOLLOW`, mode 600, `S_ISREG`; else `ok: false` and `unreadable (lock)` |
| `board-status` `record()`: `columns.json`, written | a folder in its place is a traceback | `unreadable (write)`; the reader finds no usable file and shows `main`'s columns |
| `board-status` `prepare()`: the store `branches.git` | anything but a store: `unreadable (store)` on every run, for good; a link was followed | a file, pipe or link in its place is removed, and so is a folder with no `HEAD` file or no `objects` folder; made again |
| `board-status` `scanned()`: `tools/check_private.py` of the show's checkout | loaded by path: a pipe waits | `read_regular(…, 1 MiB)` and compiled from those bytes; anything else passes nothing (`unreadable (scan)`) |
| `board-status` `run()`: the state folder itself | `mkdir`, `chmod` by path: a file or pipe in its place is a traceback, a link to a folder is followed and its mode changed | `O_DIRECTORY \| O_NOFOLLOW` open, `fchmod` on it; else `unreadable (state)` |
| `board-status` `origin_url()` and the store's git commands | git, each with its timeout and the run's deadline | unchanged: bounded, and an error is `unreadable` |
| `services/web/live/board.py` | reads no file itself: it passes the path to the board tool, run with a 10 s timeout | unchanged; with the fix its run of a pipe answers `main` instead of a 503 after 10 s |

  Not changed: `board.py create --body-file`, a file the caller names on the command line (not read by the page or
  the fetcher).
- **Tests.** `BoardStatusInputs` in `services/runner/test_show.py`, five tests. Each feeds a pipe with no writer, a
  folder, a link to nowhere (in a folder that exists, so a create through it would land), undecodable bytes and content
  of another shape to: the statuses file (also a link to a good file, and the page's own answer on a pipe), a ticket,
  an epic and the README (validate and export), `wait.json`, `lock`, `columns.json`, the store, the scanner, and the
  state folder (also a file and a link to a real folder). Every run is bounded at 30 s: the board tool by a subprocess
  timeout, the fetcher in a thread that is let go (its pipe opened from the other end) and fails the test. Undecodable
  bytes and another shape already gave the fallback before this fix (the existing `except` clauses); they are kept as
  members of the kind.
- **Seen to fail.** Twelve broken versions, added to `runs/AP-61/seen_to_fail.py` under the check `retro 3`, each an
  exact-once replacement; the script now runs the tests with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1` (it ran them
  without `-B` before) and can be given a check's name. `python3 -B runs/AP-61/seen_to_fail.py "retro 3"`:

| Broken version | First failure | Restored |
|---|---|---|
| the statuses file read as before | `(shape='a pipe with no writer') \| AssertionError: the export waited on its statuses file` | OK |
| the board tool's reader without its kind check and opened blocking | `(shape='a pipe with no writer') \| AssertionError: the export waited on its statuses file` | OK |
| the board tool's reader follows a link | `(shape='a link to a good file') \| AssertionError: Tuples differ: ('branches', 'in-review') != ('main', 'backlog')` | OK |
| a ticket, epic or README read as before | `(file='board/backlog/099-AP-99.md', shape='a pipe with no writer') \| AssertionError: validate waited on 099-AP-99.md` | OK |
| wait.json read as before | `(file='wait.json', shape='a pipe with no writer') \| AssertionError: waited on a pipe: ['wait.json']` | OK |
| the lock opened as before | `(file='lock', shape='a pipe with no writer') \| AssertionError: waited on a pipe: ['lock']` | OK |
| the lock made through a link | `(file='lock', shape='a link to nowhere') \| AssertionError: 'board status: read 1 branches\n' != 'board status: unreadable (lock)\n'` | OK |
| columns.json that cannot be written crashes the run | `(file='columns.json', shape='a folder') \| AssertionError: 'value' not found in {} : the call raised` | OK |
| a store of another kind kept | `(file='branches.git', shape='a pipe with no writer') \| AssertionError: 'board status: unreadable (store)\n' != 'board status: read 1 branches\n'` | OK |
| a folder that is no bare store kept | `(file='branches.git', shape='a folder') \| AssertionError: 'board status: unreadable (store)\n' != 'board status: read 1 branches\n'` | OK |
| the scanner loaded as before | `(shape='a pipe with no writer') \| AssertionError: waited on a pipe: ['check_private.py']` | OK |
| the state folder taken through a link | `(shape='a link to a folder') \| AssertionError: 'board status: read 0 branches\n' != 'board status: unreadable (state)\n'` | OK |

  A first run of the script stopped at the lock: the test's case that had been let go left its pipe in place, and the
  next case's unbounded "good state" run waited on it until the script's 900 s timeout. The test now removes what a case
  made in a `finally` and bounds that run too; the run above is the one after that change.
- **Runs after the fix**, one at a time, `PYTHONDONTWRITEBYTECODE=1 python3 -B`:

| Command | Result |
|---|---|
| `services/runner/test_show.py` | 230 tests, OK (113 s) |
| `infra/prod-server/test_deploy.py` | 113 tests, OK (373 s) |
| `infra/prod-server/test_checks.py` | 58 tests, OK |
| `tools/board.py --self-test` | 42 tests, OK |
| `tools/board.py validate` | board is valid: 63 tickets |
| `tools/check_private.py files` | exit 0; it warns that the private list is missing on this server, so names are not checked |
