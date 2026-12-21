---
ticket: AP-69
stage: build
role: developer
result: done
commit: 5daa0789a016a5fac07b6cd6062c391c0a555f2a
model: opus
tokens_in: not visible to the builder
tokens_out: not visible to the builder
started: 2026-12-21
ended: 2026-12-21
---

## Summary

The job reads each list 30 pull requests at a time, under a limit of 1 MiB for each, and remembers each branch's pull
request in `known.json`. The one run by hand on the real repository ended with `read 11 branches`, exit code 0; the closed list
was 517,984 bytes. All 258 tests of `test_show.py` pass, and 52 of 52 broken versions were caught. The live board is not repaired
by this record; that is AP-63's to show.

## What was done

- `infra/prod-server/board-status`: `PAGE`, `PULL_BYTES`, `API_BYTES`; all three queries sorted by update; the answer read with
  `read1` in a loop that looks at the deadline; the word `large`; `ls-remote` without `--heads`; the reach of a list; the memory
  (`memory`, `sound`, `remember`); `settle` and the order of the one question. The rule for a column and its numbers are unchanged.
- `services/runner/test_show.py`: classes `BoardStatusSize` (9 tests) and `BoardStatusMemory` (19 tests). The fake interface now
  sorts by update, cuts to `per_page` and notes what it gave and how large it was.
- `runs/AP-69/seen_to_fail.py`: 52 broken versions. It can run in two halves (`1/2`, `2/2`).
- `infra/prod-server/README.md` (L13 and the section), the decision
  `docs/decisions/2026-12-21-board-status-remembers-branches.md`, `CHANGELOG.md`, `STATUS.md`. `docs/architecture.md` stays right as it is.

**Existing tests that changed what they assert:** only `test_the_state_of_a_pull_request_is_never_guessed`. It asserted the order by
name, which is the fault. It now asserts the newest head first, still three requests, and that a second run settles the
other branch. `test_a_state_file_of_another_kind_neither_stops_nor_hangs_the_fetcher` has `known.json` added to its files, with the
same shapes; nothing was taken out.

**One line the plan did not spell out:** `http.client.HTTPException` is caught with the other errors of the call. A chunked answer that is
cut off raises it, and the log said `error`. The plan says that `api` stays for a broken answer; it has a test and a broken version.

## Evidence

### Conditions for the builder (B)

**Condition 3 (B, T), each size check fails for its own reason.** On the script of 2455557 each of the three tests fails with
`'board status: unreadable (api)' != 'board status: read 1 branches'`, after these assertions on the fake's request log held:

| List | What 2455557 had asked when it stopped | The query it refused |
|---|---|---|
| open | request 1, an answer above 12,000,000 bytes | `state=open` |
| closed | 2 requests, the last above 12,000,000 bytes | `state=closed` |
| one branch | 3 requests; the closed page was full and below 1,000,000 bytes; the last answer above 12,000,000 | `state=all` with `head` of that branch |

The closed page given to the old script holds 100 entries of forks, so it is full for a page of 100 as well.

**Condition 7 (B), the run by hand.** Once, on the commit above with a clean tree, at 21:43 UTC, with a new empty state folder. The
script ran unchanged under a small scratch wrapper that counts the bytes `read1` returns, so the sizes come from this same run:

    board status: read 11 branches
    exit code 0

    state=open, 30 a page                       52,026 bytes
    state=closed, 30 a page                    517,984 bytes
    state=all of one branch (AP-24's)           17,098 bytes

`columns.json`:

    {"at": "2026-12-21T21:43:08Z", "columns": {"AP-46": "in-review", "AP-55": "in-review", "AP-57": "in-review"}, "ok": true, "version": 1}

`known.json`:

    {"version": 1, "branches": {"agent/AP-55-judge-measure": ["open", null, 1797889388],
     "agent/AP-57-disk-room": ["open", null, 1797889388], "agent/AP-46-first-live-deploy": ["open", null, 1797889388],
     "agent/AP-24-deploy": ["closed", 1797507326.0, 1797889388]}}

The folder (mode 700) holds `columns.json` (136 bytes), `known.json` (259 bytes) and `lock`, each mode 600, and `branches.git`; no
`wait.json`. The run took 2.3 s and made 3 requests; its one question went to the old branch with the newest head.

Two starts before it failed in the wrapper: in the first the script got an argument and printed its usage line, in the second the
wrapper stopped before the script. Neither sent a request or wrote a file. No other request went to GitHub's interface, and none had
been made before the build was paused for a clean-up of the disk.

### Conditions for the reviewer and the tester, where to look

- **1:** `ask`; `test_an_answer_that_trickles_ends_at_the_runs_deadline` sends one byte every 0.1 s for 8 s with `DEADLINE` at 3 and
  asserts under 4.5 s first, then the word `deadline`. One single `read` took 8.2 s and `read(65536)` in the loop 8.3 s.
- **2:** `branches`; `test_references_of_pull_requests_are_no_branches`. Counted as branches, they end in `unreadable (fetch)`.
- **4:** every description is one character repeated, or `b`; no real answer is in the repository.
- **5:** see "Existing tests" above. **6:** the last section of the decision, and L13.

### Tests

- `python3 -B services/runner/test_show.py`: `Ran 258 tests in 145.047s`, `OK`, exit code 0, on the built commit.
- `python3 -B runs/AP-69/seen_to_fail.py`: `unchanged copy: 30 tests, OK`, `52 broken versions, 0 not caught`, 3 min 53 s, on the
  built commit.
- `python3 -B infra/prod-server/test_readme_commands.py`: 8 tests, `OK`. `tools/check_ci_tests.py` and `tools/board.py validate`: good.

### The broken versions

The number is the ticket's item; "file" is the memory's file. A version counts as caught only when the named test fails by an assertion.

| Broken version | The test that failed |
|---|---|
| 1 the script of 2455557, open list | `test_a_full_open_list_of_the_longest_descriptions_is_read` |
| 1 the script of 2455557, closed list | `test_a_full_closed_list_of_the_longest_descriptions_is_read` |
| 1 the script of 2455557, list of one branch | `test_a_full_list_of_one_branch_of_the_longest_descriptions_is_read` |
| 1 `PULL_BYTES` at 512 KiB | `test_a_full_closed_list_with_every_character_escaped_twice_is_read` |
| 1 the open query left at 100 | `test_every_query_asks_for_the_same_page_the_newest_first` |
| 1 the closed query left at 100 | the same |
| 1 the query of one branch left at 100 | the same |
| 2 the limit's comparison removed | `test_an_answer_at_the_limit_is_read_and_one_byte_more_is_refused` |
| 2 reading without a cap | `test_an_answer_without_end_is_dropped_just_above_the_limit` |
| 2 one single read of the whole answer | `test_an_answer_that_trickles_ends_at_the_runs_deadline` |
| 2 `read(65536)` in the loop | the same |
| 3 a branch missing from the page taken as having no pull request | `test_a_branch_whose_closed_pull_request_is_outside_the_page_shows_mains_column` |
| 3 the order by name | `test_a_new_branch_is_asked_about_before_old_ones` |
| 3 the order without the newest head | `test_the_state_of_a_pull_request_is_never_guessed` |
| 3 the order without the references | `test_a_new_branch_with_an_older_head_commit_is_still_asked_about_first` |
| 3 `ls-remote` with `--heads` | the same |
| 3 the references counted as branches | `test_references_of_pull_requests_are_no_branches` |
| 3 the memory never written | `test_two_new_branches_are_settled_in_two_runs_and_stay` |
| 3 the memory never read | `test_old_branches_are_asked_about_once` |
| 3 the memory looked at before the open list | `test_a_remembered_closed_branch_that_is_reopened_counts_whatever_the_clocks_say` |
| 3 the memory looked at before the closed list | `test_a_remembered_branch_whose_pull_request_is_on_the_closed_page_is_judged_by_the_page` |
| 3 the reach not compared | `test_a_memory_older_than_the_page_reaches_is_asked_again` |
| 3 an entry of no usable time passed over | `test_a_full_page_with_an_entry_of_no_usable_time_reaches_nothing` |
| 3 a full open list taken as whole | `test_with_a_full_open_list_a_branch_missing_from_it_is_asked_about` |
| 3 an update after T ignored | `test_with_a_full_open_list_a_remembered_open_branch_that_was_closed_ends` |
| 3 no margin for clocks that differ | the same |
| 3 the verdict kept instead of the merge time | `test_a_remembered_merge_ends_after_90_minutes` |
| 3 a remembered branch without a pull request never ends | `test_a_remembered_branch_without_a_pull_request_ends_after_seven_days` |
| 3 the reference taken as the answer | `test_a_forks_pull_request_with_the_same_commit_does_not_hide_a_branch` |
| 3 only kept entries counted | `test_an_entry_that_is_dropped_still_fills_the_page` |
| 4 the word `api` for both | `test_too_large_has_a_word_of_its_own_and_no_or_a_broken_answer_stays_api` |
| 4 a cut-off chunk not caught | the same |
| 5 the limit on questions removed (42 requests in a run) | `test_no_run_asks_more_than_three_times` |
| file: a plain open | `test_a_state_file_of_another_kind_neither_stops_nor_hangs_the_fetcher` |
| file: a failed write not let go | the same |
| file: the size not checked | `test_what_is_not_sound_in_the_memory_is_asked_again` |
| file: endless nesting not caught | the same |
| file: the version not checked | the same |
| file: another shape | the same |
| file: branches of another shape | the same |
| file: an entry's type not checked | the same |
| file: an entry's length not checked | the same |
| file: the state's word not checked | the same |
| file: the merge time not checked | the same |
| file: a time's type not checked | the same |
| file: true taken as a time | the same |
| file: a time below zero | the same |
| file: the check for the future removed | the same |
| file: every branch kept | `test_the_memory_is_small_private_and_loses_branches_that_are_gone` |
| file: the oldest branches kept | the same |
| file: more kept than can be read again | the same |
| file: branches that are gone stay | the same |

A first round missed one version, "an entry's type not checked": no case held an entry that is a number. The case was added. The
version "a branch missing from the page" was at first caught for a wrong reason, a second question; it was rewritten and now shows
the wrong column.

## Decisions and open points

- **The deadline is looked at before each wait, not during it.** A wait that begins just before the deadline can still last up to
  `API_SECONDS`, so a run can end up to about 9 s late. It was so before too; the unit stops the job at 150 s.
- **One branch with more than 30 pull requests of its own** is judged by the 30 updated last, as it was by 100 before.
- **After the merge** each old branch outside the page takes one run, new branches first; meanwhile they show `main`'s column, which
  is right for them.
- **For the `pm`, from the plan:** a Task for the monitor to warn when the job keeps failing.
- The tester's own run (condition 8), the live state (9), the versions by hand (10) and the merge's place (11) are open.

## Workflow observations

- The two memory rows about "looked at before the lists" cannot fail when all clocks agree, because the one rule already sees the
  update. The tests set GitHub's clock back by more than 5 minutes, which is the case where the order matters.
- The wrapper for the hand run was tried on a loopback server first, but with a stand-in that did not look at its arguments as the real
  script does. That cost two empty starts.
- The new tests add about 35 s to `test_show.py`.
