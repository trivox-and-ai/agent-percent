---
ticket: AP-66
stage: build
role: developer
result: done
commit:
model: opus
tokens_out: total 178406
started: 2026-12-21
ended: 2026-12-21
---

## Summary

The check lets the eight listed values pass in `infra/worker/install-worker.sh` only, and the script is in byte for byte.
50 broken versions, none missed. Open: the CI time (nothing is pushed yet) and the shared hooks folder after the merge.
The guide was not edited, on the coordinator's instruction, so it names the scripts and does not link them.

## What was done

Built in a separate clone with its own hooks folder and the no-reply address set in it. Commits, in the plan's order:

1. `671e616`: the check, its tests, the script of broken versions, the decision file, `tools/README.md`. The old
   installed copy checked this commit and passed it.
2. The script was copied and staged, and the old installed copy **refused** the commit (output below).
3. `python3 tools/check_private.py install` in this clone; tool and installed copy are equal (`cmp`).
4. `e34598b`: the script, its three tests with their broken versions, `STATUS.md`, `CHANGELOG.md`. The new hook passed it.
5. This record.

In the check: a constant path and a constant list; `exception()` says when the list applies; `whole_word()` compares;
`found`, `text` and `content` take an argument that is empty by default; `changes()` reads Git's raw list of changes
and refuses a shape it does not know. `commits` reads every version under each name the log gives.

Different from the plan:

- **The guide has no links** (plan: the two script names become links). Test 35 checks that the guide names exactly the
  two scripts, that each stands beside it, and that any local link in it exists.
- `STATUS.md` and `CHANGELOG.md` went in with the script, not with the check, because they say that the script is in.
- Four broken versions more than the rows ask for: what a finding shows (condition 5), a byte that does not decode, a word
  that is not cut, and an installed copy that needs a second file.

## Evidence

Step 2, the live hook of this clone, from before the change:

```
refused: something private would be published
infra/worker/install-worker.sh, line 189: an IP address
infra/worker/install-worker.sh, line 190: an IP address
infra/worker/install-worker.sh, line 197: an IP address
infra/worker/install-worker.sh, line 198: an IP address
```

### Conditions of the decision

| # | State | Evidence |
|---|---|---|
| 1 | met | tests 1 to 31b; path and list are constants, pinned a second time in the tests |
| 2 | met | tests 14b and 25g; each broken version is let through in all three modes |
| 3 | met | separate clone; checksums below: the shared hooks copy still equals `main`'s tool |
| 4 | **open, after the merge** | the coordinator updates the main checkout, runs `python3 tools/check_private.py install` there and compares with `cmp`. To undo: `install` from a checkout of the earlier commit |
| 5 | met | `test_a_refusal_at_the_path_shows_place_and_kind_only`; most other tests compare the whole output |
| 6 | met | `tools/tests/seen_to_fail_private_exception.py [row ...]`, table below; 1 min 48 s here |
| 7 | **open, needs the push** | the job's time can only be read from the CI run. Here the self-test took 99 s (84 tests); the plan gives 53 s for the old 31 |
| 8 | met | the decision file, the check's description, the comment at the constant, `tools/README.md` |
| 9 | met | the comparison below: the same six places |
| 10 | met, but for the guide (above) | the script's checksum is the plan's; the callers' tests pass (below) |

Checksums (sha256) for condition 3:

| File | Starts with |
|---|---|
| `tools/check_private.py` on `origin/main` | `bf506501b901` |
| the installed copy in the shared hooks folder, read at the end of the build | `bf506501b901` |
| `tools/check_private.py` on this branch, and this clone's installed copy | `0cea75aba2d5` |

Condition 9, `commits` over the whole history of `e34598b96d500f1191b0a50638bc6b7cfb2eae88` (613 commits), old tool and new.
Both name these six, all "an email address": `runs/AP-15/03-test.md` lines 40, 41, 59 and 87, `runs/AP-15/06-test.md` line 26,
`runs/AP-15/09-test.md` line 26. The old tool also names the four lines of the script. The plan's seven was wrong. Time: 13.7 s old,
13.0 s new; for the last eight first-parent steps (37 commits) 1.1 s and 1.2 s.

### Definition of Done

| Item | Evidence |
|---|---|
| 1 | `sha256sum infra/worker/install-worker.sh` is `4cd498c2637b47b2dd0b13d2fc96a8dd8191dcd9be1b65b583b6aef46ba65ea6`, as in the plan; `cmp` with the original is silent; Git mode 100755; a copy with changed letters has another sum; tests 33, 34 |
| 2 | tests 1 to 24, 14b and their broken versions |
| 3 | tests 25a to 25g |
| 4 | the passing cases in three modes, a real commit, merge and push through installed hooks in a repository without `tools/`; tests 4 to 13, 26a to 26c, 27 |
| 5 | tests 28 to 31b; `python3 tools/check_private.py --help` names the exception |
| 6 | open: the compliance record of the change |
| 7 | test 35 for the names in the guide; CI is open until the push |

### Broken versions

`python3 -B tools/tests/seen_to_fail_private_exception.py`: the unchanged copy passes all tests named, then each version
fails its own test, for the expected reason (a crash does not count). The last column holds the modes in which the case
was let through; "-" is a test that is not split by mode.

| Row | Broken version | Test that failed | Modes |
|---|---|---|---|
| pass-1 | no exception at all | `test_the_script_passes_in_every_mode` | files, staged, commits |
| pass-1 | no exception at all | `test_the_script_deleted_and_added_again_passes` | files, staged, commits |
| pass-1 | no exception at all | `test_a_merge_that_brings_the_script_in_passes` | - |
| pass-2 | the list is read from a file in tools/, which the installed copy does not have | `test_the_installed_hooks_pass_the_script_and_refuse_a_copy` | - |
| 1 | the path test is always true | `test_01_the_content_in_another_file` | files, staged, commits |
| 2 | the path test is 'ends with' | `test_02_the_path_below_another_folder` | files, staged, commits |
| 3 | the path test ignores case | `test_03_the_path_in_other_letter_case` | files, staged, commits |
| 4 | names come from rev-list only | `test_04_a_copy_in_the_same_commit` | - |
| 5 | the log's list is left out where rev-list lists no file version | `test_05_a_copy_in_a_later_commit` | - |
| 6 | names that add no object are checked as names only | `test_06_a_rename_away` | staged, commits |
| 7 | the first name of each hash wins | `test_07_a_copy_added_and_removed_in_the_range` | - |
| 8 | -m in place of --diff-merges=separate | `test_08_a_copy_added_by_a_merge_commit` | - |
| 9 | the name is cut at the line break | `test_09_the_path_followed_by_a_line_break` | files, staged, commits |
| 10 | a hash without a name counts as the covered file | `test_10_a_tag_straight_to_the_file_version` | - |
| 11 | the mode is not looked at | `test_11_a_symlink_at_the_path` | staged, commits |
| 12 | the symlink branch passes the exception | `test_12_a_symlink_at_the_path_on_the_disk` | - |
| 13 | --no-relative is left out | `test_13_a_check_run_from_a_folder_with_relative_names` | staged, commits |
| 14 | any address passes at the path | `test_14_an_unlisted_address` | files, staged, commits |
| 14b | a line that holds a listed value is skipped for addresses | `test_14b_an_unlisted_address_on_the_line_of_a_listed_value` | files, staged, commits |
| 15 | compared as 'is in the network' | `test_15_a_host_inside_a_listed_range` | files, staged, commits |
| 16 | the prefix length is cut before comparing | `test_16_a_listed_range_with_another_prefix_length` | files, staged, commits |
| 17 | the word only has to start with a listed value | `test_17_a_listed_range_with_one_more_digit` | files, staged, commits |
| 18 | a listed value only has to start with the word | `test_18_a_listed_range_without_its_prefix` | files, staged, commits |
| 19 | the last character is not compared | `test_19_the_dns_address_with_its_last_digit_changed` | files, staged, commits |
| 20 | IPv6 is not compared | `test_20_the_ipv6_dns_address_with_its_last_digit_changed` | files, staged, commits |
| 21 | the prefix is cut for values listed without one | `test_21_the_dns_address_with_a_prefix_length` | files, staged, commits |
| 22 | the side before is not looked at | `test_22_a_listed_value_glued_to_text_before_it` | files, staged, commits |
| 23 | the word ends where the address pattern ends | `test_23_a_listed_value_glued_to_text_after_it` | files, staged, commits |
| 24 | the UTF-16 branch passes the exception | `test_24_the_script_in_utf_16` | files, staged, commits |
| 25a | email addresses are skipped at the path | `test_25a_an_email_address` | files, staged, commits |
| 25b | credentials are skipped at the path | `test_25b_a_credential` | files, staged, commits |
| 25c | home paths are skipped at the path | `test_25c_a_home_path` | files, staged, commits |
| 25d | phone numbers are skipped at the path | `test_25d_a_phone_number` | files, staged, commits |
| 25e | the private list is skipped at the path | `test_25e_a_value_of_the_private_list` | files, staged, commits |
| 25f | an excepted place is dropped for all kinds | `test_25f_a_listed_value_that_is_also_on_the_private_list` | files, staged, commits |
| 25g | a line that holds a listed value is skipped for every kind | `test_25g_an_email_address_on_the_line_of_a_listed_value` | files, staged, commits |
| 26a | a text has the list as its default | `test_26a_a_listed_value_in_a_commit_message` | commits, message |
| 26b | a name passes the list | `test_26b_a_listed_value_in_a_branch_name` | - |
| 26c | the tag branch passes the list | `test_26c_a_listed_value_in_the_message_of_a_tag` | - |
| 27 | a content has the exception by default and compares the last part of the name | `test_27_the_script_sent_with_gh` | - |
| 28 | the check reads lines that ask for another address from the file | `test_28_a_line_in_the_script_that_asks_for_another_address` | files, staged, commits |
| 29 | the list is read from the content | `test_29_a_longer_list_in_the_script` | files, staged, commits |
| 30 | the check's own path is covered too | `test_30_a_listed_value_written_plainly_in_the_check` | files, staged, commits |
| 31a | the list has one more value | `test_31a_the_list_holds_these_eight_values_and_no_other` | - |
| 31b | the path is a set of two | `test_31b_the_exception_holds_at_one_path` | - |
| 32 | the shape of a list of changes is not checked | `test_32_a_list_of_changes_that_cannot_be_read` | staged, commits |
| condition-5 | a finding shows the address | `test_a_refusal_at_the_path_shows_place_and_kind_only` | files, staged, commits |
| bad-input | a byte that does not decode is dropped | `test_bad_input_at_the_path` | files, staged, commits |
| size | the word around a finding is not cut | `test_a_large_script_is_checked_quickly` | - |
| 33 | a listed value is taken out of the script | `WorkerScriptTest.test_33_the_script_holds_exactly_the_listed_values` | - |
| 34 | the script is not executable | `WorkerScriptTest.test_34_the_script_is_executable_in_git` | - |
| 35 | the script is absent | `WorkerScriptTest.test_35_what_the_guide_names_stands_beside_it` | - |

Two faults of the tests were found by the first run and fixed: the case of row 30 was refused for another reason (the value
was glued to a bracket), so its broken version was not caught; and the test of the long line waited without a limit.

### Checks at `e34598b`, one at a time

| Command | Result | Time |
|---|---|---|
| `python3 tools/check_private.py --self-test` | 84 tests, OK | 99 s |
| `python3 tools/check_ci_tests.py` | 13 run, 1 listed | 0.1 s |
| `python3 -B tools/tests/test_devstate.py` | 74 tests, OK | 22 s |
| `python3 tools/board.py validate` | valid, 65 tickets | |
| `python3 tools/check_private.py files` | exit 0 | |
| `python3 tools/check_private.py commits origin/main..HEAD` | exit 0 | |
| `python3 -B infra/monitor/test_monitor.py` | 73 tests, OK | 12 s |
| `python3 -B infra/prod-server/test_cv_live.py` | 35 tests, OK | 18 s |
| `python3 -B infra/prod-server/test_deploy.py` (stubs) | 109 tests, OK | 6 min 29 s |

The way `infra/prod-server/board-status` loads the check (its bytes, compiled, without a file name) was tried by hand:
clean text passes, a listed range is refused.

The new tests need no line of their own in CI: the step that runs `--self-test` holds them.

## Decisions and open points

- For the coordinator: conditions 4 and 7. `origin/main` moved on during the build (AP-61 is merged); it is not merged in here.
- For the reviewer and the maintainer: whether the guide's two script names become links. The guide is the maintainer's.
- `services/runner/test_show.py` also uses the check. It was not run, because this build does not hold the heavy slot; CI runs it.
- The private list is missing or empty on this server, so no check here looked for its values in the script.
- For the `pm`, not built: IPv6 addresses written with only two colons are not found, in any file (compliance condition 4).

## Workflow observations

- A broken version that is not caught showed a test that refused for the wrong reason. Naming the expected reason of each
  failure in the script is what makes that visible.
- The self-test alone comes near the 120 s limit of a tool call here; at a higher load it took exactly that. Run it with a
  longer limit or in the background.
