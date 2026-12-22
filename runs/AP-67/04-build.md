---
ticket: AP-67
stage: build
role: developer
result: done
commit: 6cb148664f1a48bfd3858a5060b1290f0f176813
model: opus
tokens_out: total 215429
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Built as planned with the decider's eight conditions: the check refuses every two-colon IPv6 form outside the first
eighth, and an address followed by a colon; the worker script passes with eleven values. Every case was seen to fail
(59 broken versions, 0 not caught). **One open point blocks a green CI:** the branch's merge commit 4cf0ed5 brings in
`main`'s old version of the page test, which the wider check refuses in `commits` (see "Decisions and open points").

## What was done

Read `.claude/rules/RULES.md`, `CLAUDE.md`, `.claude/skills/finish/SKILL.md`, the ticket, `01-plan.md`,
`02-compliance-plan.md`, `03-plan-decision.md`, the request, session and decision of 2026-12-22 on the worker script's
IPv6 ranges, `tools/check_private.py`, its tests and AP-66's seen-to-fail script. Light work only: no container, browser
or show, one process at a time.

Commits on `agent/AP-67-ipv6-short`:

- 5c89113 (plan step 1): the link-local example on line 485 of `services/runner/test_show.py` is two joined pieces; the
  test sees the same string at run time.
- 3d164ba (plan step 2, the build commit):
  - `tools/check_private.py`: `IP6` takes `{2,7}` colons; `NO_HOST`, the network of length 3 at zero, is a constant;
    `unsafe_ip` passes a match with exactly two colons inside it, before the loopback and documentation rules, which
    are unchanged; `address_at` judges a match that ends in a colon and does not parse again without that colon
    (condition 2), with every rule that applies, through `Pattern.fullmatch` on the same text, so the look-behind and
    the exception's whole word see the real neighbours. `EXCEPTED` holds the three ranges in pieces, eleven values.
    The docstring names the new rule, the not-stopped case of condition 2, the fail-open of an older installed copy
    (condition 7) and the decision of 2026-12-22.
  - `tools/tests/test_check_private.py`: class `ShortTest` with rows r01 to r22 and p01 to p13; r20 in
    `ExceptionTest`; `ModeTest` holds the helpers `ExceptionTest` had, unchanged; `RANGES` and the sample script carry
    the three ranges, test 31a says eleven; test 29 writes the IPv6 values in pieces too; a link-local example joins
    `PRIVATE`. Test data that must be refused is joined at run time; the slices and names that must pass are written
    plainly, so `test_this_repository_is_clean` depends on the allowance (p12).
  - `tools/tests/seen_to_fail_private_short_ipv6.py`: new, built like AP-66's.
  - `tools/tests/seen_to_fail_private_exception.py`: the renamed test 31a.
  - `tools/README.md`, `CHANGELOG.md`, `STATUS.md`; `runs/AP-67/01-plan.md`: the not-stopped row of condition 2 and the
    wording of condition 3 ("a `gh` command that sends text") in the plan's tables.

Every value of an address in the files, the commit messages and this record is in pieces or in words.

## Evidence

**Broken versions (finish skill, conditions 2, 3).** `python3 -B tools/tests/seen_to_fail_private_short_ipv6.py`, on the
final tree: `unchanged copy: 39 tests, OK`, then `59 broken versions, 0 not caught`, exit 0. Each version is an exact
text asserted once; each test failed for its named reason ("let through", "a good one refused", or for p10 to p12 the
named words), never by a crash. Modes in which it failed in brackets.

| Row | Broken version | Test that failed |
|---|---|---|
| r01 | the repetition is `{3,7}` (version 0) | `ShortTest.test_r01_alone` (files, staged, commits) |
| r02 | the last group is `{1,4}` | `test_r02_a_network_without_a_host` (files, staged, commits) |
| r03 | the look-ahead also refuses `/` | `test_r03_with_a_prefix` (files, staged, commits) |
| r04 | a match that ends in two colons passes | `test_r04_a_network_with_a_prefix` (files, staged, commits) |
| r05 | the look-behind also refuses `[` | `test_r05_in_brackets_with_a_port` (files, staged, commits) |
| r06 | the look-ahead also refuses `%` | `test_r06_with_a_zone` (files, staged, commits) |
| r07 | the look-ahead also refuses `%` and `]` | `test_r07_brackets_an_encoded_zone_and_a_port` (files, staged, commits) |
| r08 | `re.I` left off | `test_r08_upper_case` (files, staged, commits) |
| r09 | the allowance is "decimal digits on both sides" | `test_r09_a_global_address_that_looks_decimal` (files, staged, commits) |
| r10a | `is_private` passes | `test_r10a_unique_local` (files, staged, commits) |
| r10b | `is_multicast` passes | `test_r10b_multicast` (files, staged, commits) |
| r10c | the allowance network is the first quarter | `test_r10c_global` (files, staged, commits) |
| r11 | the look-behind also refuses `=` and `(` | `test_r11_glued_to_punctuation` (files, staged, commits) |
| r12 | the IPv4 look-behind also refuses a colon | `test_r12_an_ipv4_address_after_two_colons` (files, staged, commits) |
| r13 | the allowance ignores the number of colons | `test_r13_three_colons_in_the_first_eighth` (files, staged, commits) |
| r14 | the repetition is `{2,3}` | `test_r14_three_colons_or_more` (files, staged, commits) |
| r15 | `name()` drops the address kind | `test_r15_in_a_file_name` (files, staged, commits) |
| r16 | `message` branch line `scan.text("the commit message", args.file.read_text(...))` gets an empty text, and so does `self.text(f"{commit}, message", message)` | `test_r16_in_a_commit_message` (message, commits) |
| r17 | `push` checks only the local ref | `test_r17_in_a_branch_name` (pre-push, the hook's input line fed directly) |
| r18 | the tag branch of `objects` is `pass` | `test_r18_in_a_tag_message` (pre-push, through the installed hook) |
| r19a | the hook's two `scan.text("the command", ...)` calls removed | `test_r19a_in_the_body_of_a_gh_command_that_sends_text` |
| r19b | the hook's `scan.content(...)` call is `pass` | `test_r19b_in_a_body_file_of_a_gh_command_that_sends_text` |
| r20 | the exception also passes any word that starts with f | `ExceptionTest.test_r20_a_fourth_ipv6_range_in_the_script` (files, staged, commits) |
| r21, r22 | the second judgement removed | `test_r21_two_colons_followed_by_a_colon`, `test_r22_three_colons_followed_by_a_colon` (files, staged, commits) |
| p01 | the loopback test dropped | `test_p01_loopback` (files, staged, commits) |
| p02 | the unspecified test dropped | `test_p02_unspecified` (files, staged, commits) |
| p03 | the IPv6 documentation range shrinks to one address | `test_p03_a_documentation_address` (files, staged, commits) |
| p04, p08 | the allowance dropped | `test_p04_a_slice_with_a_step`, `test_p08_a_name_of_hex_letters` (files, staged, commits) |
| p05 | the allowance network is the first sixteenth | `test_p05_other_slices` (files, staged, commits) |
| p06 | a match that does not parse counts | `test_p06_a_time_of_day` (files, staged, commits) |
| p07 | the look-behind drops `\w`, and the allowance dropped | `test_p07_a_cpp_or_rust_name` (files, staged, commits) |
| p09 | one new value taken out of `EXCEPTED` | `test_the_script_passes_in_every_mode` (files, staged, commits), `test_the_installed_hooks_pass_the_script_and_refuse_a_copy` |
| p10 | a listed value taken out of the script | `WorkerScriptTest.test_33_the_script_holds_exactly_the_listed_values` ("Lists differ") |
| p11 | the page test's rewrite drops its second piece | `test_show.Prompt.test_the_page_shows_only_plain_sentences` |
| p12 | the allowance dropped | `PrivateTest.test_this_repository_is_clean` ("something private would be published") |
| p13 | a cut match is refused whatever it is | `test_p13_a_slice_before_a_colon` (files, staged, commits) |

**Version 0** (the `IP6` line of 1d985de, as text; for r21 and r22 also without the second judgement, which 1d985de did
not have): r02 to r11, r15 to r22 each FAILS, in the same modes as above. r01 is version 0 itself. r12 to r14 are
refused by version 0 too, by design: they keep what is refused today refused, and fail by their own versions.

Two of my first versions were wrong and were fixed before the final run, both seen as NOT CAUGHT: r20's first version
("any word that starts with f passes") also refused the script's IPv4 values, so the test failed for another reason;
version 0 alone does not let r22 through while the second judgement stays. The plan's p07 name `std::vector` is refused
by no version of the pattern (no hex digit follows the colons), so the test also holds a Rust name of hex letters,
which the version does refuse.

**AP-66's seen-to-fail script** on the final tree: `unchanged copy: 52 tests, OK`, `50 broken versions, 0 not caught`.

**Suites**, each alone, `python3 -B`: `tools/check_private.py --self-test` 118 tests OK (128 s);
`services/runner/test_show.py` 307 OK; `infra/monitor/test_monitor.py` 73 OK; `tools/tests/test_devstate.py` 74 OK;
`tools/tests/test_check_ci_tests.py` 51 OK; `tools/board.py --self-test` 42 OK; `infra/prod-server/test_board_lag.py`
41 OK; `test_cv_live.py` 35 OK; `test_readme_commands.py` 8 OK; `test_deploy.py` 136 OK (722 s on this loaded machine;
a first run under a 590 s cap was cut off, not failed). These are every tracked `test_*.py` that names a changed file by
its base name (`git grep -l -F -e <base name> -- '*test_*.py'`; no test names `04-build.md`), plus the monitor's
(condition 8). `tools/check_ci_tests.py`: 14 run, 1 listed. `tools/board.py validate`: valid, 70 tickets.

**Whole tree:** `python3 tools/check_private.py files` exit 0, with the new check and the worker script (it warns that
the private list is absent here). Worker script unchanged on this branch (`git diff origin/main -- infra/worker` empty).
The check's diff from 1f0eae6 changes no line of the path rule (`EXCEPTED_PATH`, `exception`).

**Live hook (condition 4).** This folder is a worktree: `git rev-parse --git-dir` prints the main checkout's
`.git/worktrees/agent-percent-AP-67` and `--git-common-dir` the main checkout's `.git`, so `install` was not run here
(the decider assumed a full clone). In a throwaway `git clone` of this branch at 3d164ba (both print `.git`): `install` printed `installed: pre-commit, pre-merge-commit, commit-msg, pre-push`; `cmp` of
the tool and `.git/hooks/check_private.py`: same; a scratch file holding the alone form, written by a script from pieces;
`git add`, then `git commit`: exit 1, `scratch.txt, line 1: an IP address`; HEAD stayed 3d164ba. The clone was deleted.

**Commits:** `python3 tools/check_private.py commits origin/main..HEAD`: exit 1, `services/runner/test_show.py, line 485:
an IP address`. `commits 4cf0ed5..HEAD`: exit 0. The finding is the version of the page test that the merge commit
4cf0ed5 takes from `main` (`git log --raw --diff-merges=separate -1 4cf0ed5` lists it), not a version this ticket wrote.
Option (a) below was tried in a throwaway clone: a branch from `main`'s tip e5feb03 with the seven non-merge commits
fe99d7b to 3d164ba cherry-picked, without conflict; `commits` over it: exit 0; its `tools`, `services` and `infra` equal
3d164ba's. The clone was deleted; this branch is unchanged.

## Decisions and open points

1. **The branch as it stands fails CI's `commits` step.** The step checks every file version the pull request's range
   adds, merges included (AP-66, row 8). The range holds 4cf0ed5, the merge of `main` made before the build, and the
   page test version it brings still holds the plain example; the wider check now refuses it. The same holds for the
   push to `main` after the merge. Not fixed here, because each way out needs a call that is not the builder's:
   - (a) rebuild the branch from `origin/main` with its non-merge commits cherry-picked (no merge commit), and push it
     with `--force-with-lease`. Recommended: nothing in the check changes, the history of this ticket stays whole. It
     rewrites a pushed branch, which the session that owns the push decides.
   - (b) the `commits` mode skips versions already reachable from the range's excluded side. That changes what the
     guard reads, so it needs its own plan and decision.
   **Other open branches that merged `main` before this lands carry the same version** and will be refused the same way
   once their range holds such a merge; the `pm` should know (AP-58, AP-64 and the rest of the open branches).
2. **Not stopped (condition 2):** an IPv6 address directly after a colon (a key and its value with no space), and one
   directly followed by a colon and a word. They are in the plan's table, the docstring and `tools/README.md`. A
   question for the `pm`: does it want a ticket for them?
3. **Condition 7:** after the merge, the session that owns the main checkout runs `python3 tools/check_private.py install`
   there and records the `cmp`. Until then the docstring and `tools/README.md` say that an older installed copy fails open.
4. Condition 5 (compliance reads `EXCEPTED` and every rewritten test text whole) and condition 6 (the tester's own
   runs) are for those stages.

## Workflow observations

- The finding of point 1 was only seen by running `commits` over the whole branch. A plan that widens the check should
  run `commits origin/main..HEAD` with the new pattern before the build, as it runs `files`.
- The privacy hook refuses a Bash heredoc whose quotes it cannot read; long test text went through the file tools.
- Two broken versions were wrong on the first run and were caught by the script's "for the named reason" rule; the rule
  earns its place.

## After the build (coordinator)

The blocker above is solved without a force push. The branch `agent/AP-67-ipv6-shortform` starts at `main` (e5feb03)
and carries this ticket's eight commits replayed in order, without the merge commit 4cf0ed5. Its files are the same as
the old branch's (`git diff` between the two tips is empty), and `check_private.py commits origin/main..HEAD` exits 0
on it. The build commit 3d164ba is 6cb1486 there, and the `commit:` field above names it. The old branch
`agent/AP-67-ipv6-short` holds only plan records and is not merged.

**Merge order.** With this check, `commits origin/main..HEAD` refuses the open branches of AP-64 and AP-52 too
(`services/runner/test_show.py`, lines 485 and 486), because each carries a merge of `main` from before the rewrite in
fec922c. AP-67 therefore merges after both. A branch that cannot wait is replayed onto `main` the same way.
