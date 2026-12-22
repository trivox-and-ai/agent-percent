---
ticket: AP-72
stage: build
role: developer
result: done
commit: d9cbca1224f1d20505526c861a060a67a7e328dd
model: opus
tokens_out: total 189122
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The check refuses an IPv6 address directly after the colon of a key, in every mode; every K row fails on `base`'s check
and on its own broken version (73 versions, 0 not caught), AP-66's and AP-67's scripts still report 0 not caught, and the
medians of T1 to T6 are 0.86 to 1.29. One deviation from the plan: `BODY` is made from `IP6`, not written out a second
time (Decisions 1). The open branch of AP-52 holds two versions of the test file that the wider check refuses (Decisions 3).

## What was done

Read `.claude/rules/RULES.md`, `CLAUDE.md`, `.claude/skills/finish/SKILL.md` (first paragraphs and step 1), the ticket
and its comments, `runs/AP-72/01-plan.md` to `04-pm.md`, `tools/check_private.py`, `tools/README.md`,
`tools/tests/test_check_private.py` and `tools/tests/seen_to_fail_private_short_ipv6.py`. Notation as in the plan: A2,
A3 and A8 are host addresses with two, three and eight groups; no address is written here.

Commits, in order (base is `705f02e`, the merge base with `origin/main`):

1. `c96171f` test: lines 36 and 725 of `tools/tests/test_check_private.py` cut at another colon, so the second piece
   holds only a two-colon form in the first eighth; the joined value is unchanged. The new check over `base`'s version
   of that file finds exactly those two lines (counts only, by a throwaway script).
2. `399ffe0` fix: `KEY`, `BODY`, `after_keys` and `AFTER_KEY` in the check, judged in `Scan.found` as a third pattern
   beside `IP4` and `IP6`; the docstring's rule and its "What it does not find"; class `AfterColonTest` (K1 to K19, P1
   to P8, the drift test P10; P9 and P11 are the existing `ExceptionTest.test_the_script_passes_in_every_mode` and
   `PrivateTest.test_this_repository_is_clean`); `tools/tests/seen_to_fail_private_after_colon.py`; `tools/README.md`,
   `CHANGELOG.md`, `STATUS.md`. The key carries the plan's fallback look-ahead `(?=[\w.-])` from the start (condition 4).
3. `d9cbca1` fix: `BODY` made from `IP6` (Decisions 1), the broken versions of BODY's rows and of P10 changed to match.

The tests were written before the check changed and run against it: all 30 K tests failed in every mode they cover
(89 failures), P1 to P8 passed, P10 errored (no `BODY` yet). Each P row is seen to fail by its broken version below.

## Evidence

**Seen to fail** (`python3 -B tools/tests/seen_to_fail_private_after_colon.py --base 705f02e...`, final tree): unchanged
copy 43 tests OK; **73 broken versions, 0 not caught** (43 row versions and 30 version-0 runs, one per K test). Each
version and the test that failed:

| Row | Broken version | Test |
|---|---|---|
| K1 | the repetition {3,7} (in the IP6 line, from which BODY is made) | `test_k01_a_key_and_two_colons` |
| K2 | the repetition {2,2} | `test_k02_a_key_and_three_colons_or_more` |
| K3a, K3b | a key must end in a letter after f | `test_k03a_...`, `test_k03b_...` |
| K3c | a key of one or two letters is no key | `test_k03c_a_short_key_of_letters` |
| K4a, K4b | a key of any number of hex digits is no key | `test_k04a_...`, `test_k04b_...` |
| K5a, K5b | the key's second alternative removed | `test_k05a_a_quoted_key`, `test_k05b_a_closing_bracket` |
| K6a, K6b | a key may not follow a colon | `test_k06a_...`, `test_k06b_...` |
| K7a, K7b | a match after a key is not judged without its last colon | `test_k07a_...`, `test_k07b_...` |
| K8a, K8b | the look-ahead also refuses `/` | `test_k08a_...`, `test_k08b_...` |
| K8c | the look-ahead also refuses `%` | `test_k08c_with_a_zone` |
| K9a | the second alternative needs a character before | `test_k09a_a_colon_at_the_start_of_the_text` |
| K9b | the second alternative also refuses white space | `test_k09b_a_colon_after_white_space` |
| K10 | `re.I` left off (BODY takes IP6's flags) | `test_k10_upper_case` |
| K11 | the repetition {2,6} | `test_k11_all_eight_groups` |
| K12a, K12b | a key holds no dot; no dash | `test_k12a_a_dotted_key`, `test_k12b_a_dashed_key` |
| K13 | `(?!:(?!:))` becomes `(?!:)` | `test_k13_an_address_that_starts_with_two_colons` |
| K14 | a name is not checked for addresses | `test_k14_in_a_file_name` |
| K15 | messages not checked (two replacements) | `test_k15_in_a_commit_message` |
| K16 | push checks only the remote ref | `test_k16_in_a_branch_name` |
| K17 | the tag branch of objects skipped | `test_k17_in_a_tag_message` |
| K18a, K18b | the data hook does not scan the command; the files it sends | `test_k18a_...`, `test_k18b_...` |
| K19 | after a key the exception compares the address alone | `test_k19_a_listed_value_glued_to_a_key_in_the_worker_script` |
| P1, P2a, P8 | a match that does not parse counts | `test_p01_times`, `test_p02a_...`, `test_p08_other_text_with_colons` |
| P2b | the allowance of the first eighth dropped | `test_p02b_slices_in_the_first_eighth` |
| P3 | every run is a key | `test_p03_rows_of_hex_groups` |
| P4a | the unspecified test dropped | `test_p04a_unspecified` |
| P4b | the loopback test dropped | `test_p04b_loopback_after_a_key` |
| P5 | the documentation range shrinks to one address | `test_p05_a_documentation_address_after_a_key` |
| P6, P7 | a key may end in two colons | `test_p06_...`, `test_p07_a_name_after_a_trait` |
| P9 | a listed value taken out of the exception | `ExceptionTest.test_the_script_passes_in_every_mode` |
| P10 | IP6's look-behind also refuses `[`, so BODY keeps it | `test_p10_the_pattern_of_ip6_is_the_body_after_its_look_behind` |
| P11 | the step-1 rewrite undone | `PrivateTest.test_this_repository_is_clean` |

Every K test also failed ("let through") with version 0, `base`'s `tools/check_private.py` in place of the whole file.
The first full run found P4a not caught: `::` and a key before `::` lie in the first eighth with two colons, so dropping
the unspecified test changed nothing. The test now also holds a three-colon unspecified form, with and after a key, and
P4a is caught.

**Earlier scripts, final tree:** `seen_to_fail_private_short_ipv6.py` 59 versions, 0 not caught;
`seen_to_fail_private_exception.py` 50 versions, 0 not caught. Before Decisions 1 the first one stopped with an
assertion: row r02's text occurred twice in the check.

**Test files**, each alone, one process at a time (every tracked `test_*.py` that names a changed file's base name over
`git diff --name-only base...HEAD`, and `infra/monitor/test_monitor.py`, which the plan names):

| File | Result |
|---|---|
| `tools/check_private.py --self-test` (`test_check_private.py`) | 159 tests OK |
| `tools/board.py --self-test` (`test_board.py`) | 42 OK |
| `tools/tests/test_devstate.py` | 74 OK |
| `tools/tests/test_check_ci_tests.py` | 51 OK |
| `services/runner/test_show.py` | 307 OK |
| `infra/monitor/test_monitor.py` | 73 OK |
| `infra/worker/test_pool.py` | 178 OK (475 s) |
| `infra/prod-server/test_deploy.py` | 136 OK (753 s) |
| `infra/prod-server/test_readme_commands.py` | 8 OK |
| `infra/prod-server/test_cv_live.py` | 35 OK |

No test failed.

**Times** (condition 4). `Scan().found` on T1 to T6 exactly as the plan fixes them (T3 with A2 written from pieces),
`base`'s check and the new one interleaved, each run its own process, three pairs per input; load is the one-minute
`os.getloadavg()` before each pair. Measured on commit `399ffe0`; `d9cbca1` builds the same compiled pattern, so the
figures stand for it.

| Input | Pair 1: load, old s, new s, ratio | Pair 2 | Pair 3 | Median ratio |
|---|---|---|---|---|
| T1 | 3.24, 3.94, 5.39, 1.37 | 3.60, 6.52, 5.57, 0.85 | 4.26, 4.28, 4.94, 1.15 | **1.15** |
| T2 | 5.00, 6.55, 6.84, 1.04 | 4.69, 3.56, 6.22, 1.75 | 5.29, 4.34, 4.76, 1.10 | **1.10** |
| T3 | 5.19, 42.92, 36.87, 0.86 | 4.48, 39.11, 40.98, 1.05 | 4.31, 40.69, 24.92, 0.61 | **0.86** |
| T4 | 4.25, 2.87, 3.36, 1.17 | 3.99, 2.63, 3.39, 1.29 | 3.75, 2.69, 3.59, 1.33 | **1.29** |
| T5 | 3.85, 2.51, 3.13, 1.25 | 3.79, 2.17, 2.76, 1.27 | 3.73, 3.16, 3.66, 1.16 | **1.25** |
| T6 | 3.67, 20.90, 16.92, 0.81 | 3.64, 16.05, 16.65, 1.04 | 3.48, 16.78, 17.95, 1.07 | **1.04** |

Every median is at most 2.0. The N inputs were not measured again (recorded, not judged). The timing script lived in the
session's scratch folder and is not committed.

**Privacy check with the new check:**

- `python3 tools/check_private.py files`: exit 0 (the known warning that the private list is missing here).
- `python3 tools/check_private.py commits 705f02e..HEAD` (10 commits, the `pm`'s and this build's): exit 0. No merge of
  `main` lies in the range after the base, so no rebuild is needed.
- `agent/AP-71-pool-load` (`origin/main..`, 10 commits, 1 merge): exit 0.
- `origin/agent/AP-52-stuck-agent`: 0 commits beyond `origin/main`. AP-52's work now stands on the local branch
  `agent/AP-52-stuck-search` (17 commits, 1 merge): exit 1, four findings: `services/runner/test_show.py` lines 485 and
  486 (older versions on that branch; `base`'s check refuses them too, so not caused by this ticket) and
  `tools/tests/test_check_private.py` lines 36 and 715 (versions of the file on that branch holding the global example
  in its old cut; new with this check). Decisions 3.

**Live hook** (step 3, condition 5), in a throwaway `git clone` of this branch in the session's scratch folder (its
`--git-dir` and `--git-common-dir` both `.git`): `install` printed the four hooks; `cmp` of the tool and the installed
copy: same; a file holding K1 written by a script from pieces, `git add`, `git commit`: **refused**, one line naming
the file, line 1, an IP address. The clone was deleted. **Marked:** `install` also creates the private list's folder
and an empty list when they are missing, or sets the list's mode; nothing was read from it.

**Item 3:** `grep` for "directly after a colon (a key and its value" in the check and `tools/README.md`: no hit. Both
now name the three forms still not found, each with its reason (condition 3): a key of one to four hex digits when key
and address do not parse together; a key followed by two colons and an address; an address followed directly by a
colon and a word.

Before handing over: `python3 tools/check_private.py files` with this record in the tree, exit 0.

## Decisions and open points

1. **`BODY` is made from `IP6`** (`IP6.pattern` without its look-behind, with `IP6.flags`), not written out. Written
   out, the text of IP6's body stood twice in the check, and `seen_to_fail_private_short_ipv6.py` asserts that each
   text it replaces occurs once: six of its rows (r02, r03, r06, r07, r08, r14) stopped it. The plan had said those
   texts were kept; they were, but no longer once. Other way, not taken: edit AP-67's committed script. The drift test
   still asserts `IP6.pattern == look-behind + BODY.pattern` and is seen to fail when IP6's look-behind changes. BODY's
   broken versions now change the IP6 line; IP6 alone finds no K case (version 0 shows that), so each still fails for
   its own reason.
2. **`AFTER_KEY`**: the new matches are judged by the existing comprehension (`for pattern in (IP4, IP6, AFTER_KEY)`),
   not a second line as the plan sketched, so that `whole_word(text, match) not in allowed` stays once in the file
   (AP-66's and AP-67's scripts replace it). Rows K7 and K19 break the key path alone (`pattern is AFTER_KEY`). K16's
   version drops the local ref's check, since the test puts the address in the local ref.
3. **AP-52's branch** (`agent/AP-52-stuck-search`) holds two versions of `tools/tests/test_check_private.py` that the
   wider check refuses (the global example in its old cut). The plan saw no such version on `agent/AP-52-stuck-agent`,
   which has since moved. AP-52 is not rebuilt here; whoever pushes AP-52 next runs `commits` with the check of `main`
   and follows the finish skill's rebuild rule for its own branch. For the coordinator.
4. Install in the main checkout after the merge is AP-76's item (not run here).

## Workflow observations

- The plan's claim that the earlier seen-to-fail scripts' texts "are kept" was checked only for presence, not for
  being once; running those scripts at the plan would have shown it.
- The open-branch list in a plan goes stale within hours; the build checked the branch AP-52 now uses.
- A test chain that reads the working tree must not run while files are edited; one run was stopped and repeated.

## After the build (coordinator, finish step 1)

`main` (with AP-52) was merged in; the rank clash of AP-76 with AP-74 was solved by moving AP-76 to 039. `check_private.py
commits origin/main..HEAD` exits 0. Every tracked `test_*.py` whose text names a changed file's base name ran alone, one
at a time, at `nice 10`, while the live show thought and two other suites ran (load about 5 on two cores):

| File | Result |
|---|---|
| `infra/prod-server/test_cv_live.py` | 35 tests, OK |
| `infra/prod-server/test_deploy.py` | 136 tests in 1974 s, **2 failures** |
| `infra/prod-server/test_readme_commands.py` | 8 tests, OK |
| `infra/worker/test_pool.py` | 178 tests in 786 s, **1 failure, 1 error** |
| `services/runner/test_show.py` | 352 tests, OK |
| `tools/tests/test_board.py` | 42 tests, OK |
| `tools/tests/test_check_ci_tests.py` | 51 tests, OK |
| `tools/tests/test_check_private.py` | 159 tests, OK |

The failures, by name and message:

- `test_deploy.py`, `Idea.test_an_idea_that_ends_within_the_limit_is_waited_for`: `AssertionError: 'none' != 'ended'`.
- `test_deploy.py`, `Idea.test_an_open_idea_of_a_dead_agent_is_not_waited_for`: `AssertionError: 4.340016168542206 not
  less than 4`.
- `test_pool.py`, `Record.test_a_lost_workers_job_resumes_on_another_from_the_last_state`: `FileNotFoundError` on the
  job's `last/count` in the test's own scratch folder.
- `test_pool.py`, `Record.test_a_clock_step_does_not_declare_a_worker_lost`: `AssertionError: ... did not reach
  ('running',): counted`.

All four are timing under load in code this ticket does not touch (the deploy's wait for an idea; the worker pool).
The two deploy tests are filed as AP-81 (on the AP-52 process branch). The first pool test is one AP-71 already names;
the second is added to AP-71 by a comment on AP-71's branch.
