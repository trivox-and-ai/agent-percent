---
ticket: AP-67
stage: test
role: tester
result: pass
commit: 6990793bb482bc22d3c8c2738ba5c49d32e0c163
model: sonnet
tokens_out: total 61595
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Pass. 28 cases run (about 140 single inputs), 0 failed. Every two-colon IPv6 form is refused in `files`, `staged`,
`message`, `commits` and `pre-push`; version 0 (the `IP6` line of the base) refused none of them; each of the four broken
versions of condition 6 is caught. CI on this commit: success.

## What was done

A fresh clone of the ticket's clone at the commit above, each case in a copy, one process at a time, no heavy job. The
private list is empty on this machine, so the "private list" kind was not exercised (the check prints a warning).
No address is written plainly anywhere here: my scripts join pieces. The devstate suite ran with
`AGENT_PERCENT_DEV_STATE` set to a scratch folder.

## Evidence

| # | Case (DoD item) | Expected | Happened |
|---|---|---|---|
| 1 | Item 1: 27 refuse inputs (alone, network, `/prefix`, brackets with port, URL, zone, encoded zone, upper case, `=`, parens, quotes, global, unique-local, multicast, the 2001 prefix with two colons, two hex words joined by two colons, the 2000 prefix with two colons, a slice from 2000, address then `: up` with two and three colons, `::` plus IPv4, zero-width char after, trailing dot), each in `files`, `staged`, `message` | refused in all three | all refused |
| 2 | Same 27 against version 0 (base `check_private.py`) | seen to fail | 27 not refused (one only in `files`, from a stale file of mine; rerun clean gave the same for the other modes) |
| 3 | Item 3: 19 pass inputs: `a[1::2]`, `a[::2]`, `12:30:45`, `12:30`, `std::vector`, Rust `a::b::c`, `abc::def`, loopback, unspecified, two documentation forms, `::::`, `a[1::2]: ok`, empty line, `d[0::ff]`, `x[a::b]`, a key directly followed by an address (documented as not stopped) | pass in all three modes | all pass |
| 4 | Condition 6: broken version, repetition `{3,7}` | caught | caught (every refuse row fails) |
| 5 | Condition 6: allowance widened to the first quarter | caught | caught (5 rows: global, the 2001 prefix with two colons, the 2000 prefix with two colons, the decimal-looking form, slice from 2000) |
| 6 | Condition 6: allowance ignores the number of colons | caught | my first 46 inputs did not catch it; I added one-two then two colons then three, two colons then one, colon, two, a, b, c with single colons then two colons and d (three colons, first eighth): refused by the built code, passes with the broken version. Caught by those rows |
| 7 | Condition 6: second judgement removed (`address_at`) | caught | caught (address then `: up`, two and three colons) |
| 8 | Item 2: `commits` over a branch whose file holds F1; again after a later commit removed it | refused both | both refused with file and line |
| 9 | Item 2: `commits` with F1 only in a commit message | refused | refused, "message, line 1" |
| 10 | Item 2: `pre-push` input with a commit holding F1 | refused | refused |
| 11 | Item 2: `pre-push` input whose ref name holds F1 (git cannot name such a branch, so the line was fed by hand) | refused | refused, "a branch or tag name holds an IP address" |
| 12 | `pre-push` with a clean slice commit | pass | rc 0 |
| 13 | Item 2, hook: `private_data.py` fed a JSON call, `gh issue comment` with F1 in `--body`; with F1 in `--body-file`; both clean variants | deny (2) for F1, allow (0) clean | 2, 2, 0, 0; no output echoes the address |
| 14 | Condition 4: throwaway clone; `rev-parse --git-dir` and `--git-common-dir` both `.git`; `install`; `cmp` of tool and installed copy; scratch file with F1; add and commit, each alone | commit refused, nothing committed | `cmp` same; commit refused (rc 1), HEAD unchanged; clone deleted |
| 15 | Same clone: commit message with F1 (commit-msg hook); a clean empty commit | refused; passes | refused; rc 0 |
| 16 | Item 5: whole worker script unchanged | passes with eleven values | `files` rc 0 |
| 17 | Items 4, 5: one more address appended to the worker script, committed in the clone with hooks | refused | refused, line named |
| 18 | Item 4: three further values (`/9`, `/8` of unique-local, the global `/3`) in the worker script | refused | all three refused |
| 19 | Item 4: the three allowed ranges in another file | refused (no new exception) | refused |
| 20 | Large input: 5 MB of colons, of `a:`, 1 M repetitions of an address, of `1:2:`, of `abcd:`, of `::1: ` (5 MB) | finish, no hang | 2.5 s to 3.2 s each; `::1: ` 15.8 s, linear (500k: 8 s, 1M: 17 s); version 0 about half. Noted, not a failure |
| 21 | Item 6: `check_private.py files` on the whole tree; `commits base..HEAD` | rc 0 | rc 0, rc 0 |
| 22 | Condition 8: `check_private.py --self-test` | OK | 118 tests OK |
| 23 | Condition 8: `tools/tests/test_devstate.py`, state folder in scratch | OK | 74 tests OK |
| 24 | Condition 8: `services/runner/test_show.py` | OK | 307 tests OK |
| 25 | Condition 8: `infra/monitor/test_monitor.py` | OK | 73 tests OK |
| 26 | Builder's `seen_to_fail_private_short_ipv6.py`, as a supplement to my own cases | 0 not caught | "59 broken versions, 0 not caught" |
| 27 | Condition 1: the request of 2026-12-22 on the worker script's IPv6 ranges is answered | answered before build | by reading: `status: answered`, kind rule-loosening; the new decision supersedes in part that of 2026-12-21 |
| 28 | Docstring and `tools/README.md` say an older installed copy fails open and that an address directly after a colon is not stopped | stated | by reading: present in both |

Condition 7 (the main checkout's `install`) belongs to the reviewer after the merge; not tested here.

## Decisions and open points

- The cost the plan names stands: a global-looking short name of four hex letters from 2000 up with two colons is refused.
- The private list is empty here, so no case covers that kind; this ticket does not change it.

## Workflow observations

My first script left a file between cases, which looked like a false failure; clean state per case fixed it.

## Note by the coordinator

Six sample inputs in cases 1, 5 and 6 are written in words instead of literally, because the privacy check this ticket
builds refuses them in a record as it should. Nothing else in this record was changed.
