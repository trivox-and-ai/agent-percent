---
ticket: AP-72
stage: plan
role: developer
result: done
commit: 571be234016fac6657897a87c6638d8324ba3d7a
model: opus
tokens_out: total 157563
started: 2026-12-22
ended: 2026-12-22
---

## Summary

A colon that ends a key now lets a match start directly after it: the text after the colon is judged exactly as if a space
stood there, in every mode. A key of one to four hex digits is not a key, because it cannot be told from a group of an
address; that is the one form still not found. The wider check refuses two test lines of `main` (rewritten, step 1), no
open branch, and stays within twice today's time on the tester's inputs (measured, under load; the build measures again).
Item 5 can only be proven after the merge, so the plan asks the `pm` to move it to a follow-up ticket (open point 1).

## What was done

Read: `.claude/rules/RULES.md`, `CLAUDE.md`, `docs/workflow.md` (stage 6), `.claude/skills/finish/SKILL.md` (this plan is
checked against its first paragraph at the end, and follows its rule for a change that makes the check refuse more: run
`commits base..HEAD` with the new check at the plan, and on the open branches), the ticket, `runs/AP-71/01-pm.md` (where
the `pm` filed it), AP-67's `01-plan.md`, `03-plan-decision.md`, `04-build.md`, `07-test.md` row 20 and `08-close.md`,
`tools/check_private.py`, `tools/README.md`, the other users of `IP6` (`infra/worker/pool.py`,
`services/runner/agent/agent.py`, `tools/devstate.py`) and the head of `tools/tests/seen_to_fail_private_short_ipv6.py`.
Nothing is built. A scratch copy of the check with the planned change, outside the repository, gave every result marked
"seen" below; it was deleted afterwards.

Notation, as in AP-67's plan, because this record is checked too: `G` is a group of one to four hex digits whose value is
2000 (hex) or more; **A2** is a host address with exactly two colons (`G::G`), **A3** one with three or more, **A8** one
written with all eight groups. `key` is a word such as `addr`. No address is written here, plainly or in pieces.

## Why it is missed today

`IP6` refuses a colon before a match (`(?<![\w:.])`). Without that look-behind every tail of a longer row of colons would
be a match of its own: in a row of nine two-digit hex groups (a hex dump), the last eight parse as an address and would be
refused. So the look-behind stays, and the new rule says when a colon is not inside such a row.

## The rule

**What it must stop.** A key, a colon and directly after it an IPv6 address that a host can have, with two colons and
with three or more, in every mode. A **key** is a run of word characters, dots and dashes that is *not* one to four hex
digits; a run that is not one to four hex digits can never be a group of an address, so the colon after it cannot be inside
an address. Also a colon at the start of the text or after a character that is neither a word character, a dot nor a colon
(a quote, a bracket, white space). The key may itself follow a colon (`eth0:inet6:A2`).

Forms (each a row below): K1 `key:A2`; K2 `key:A3`; K3 keys that end in a hex digit (`ip6`, `inet6`, `id`); K4 a key of
five or more hex digits; K5 a quote or a closing bracket before the colon; K6 a chain of keys, also with a hex key between;
K7 followed by a colon, alone and before a word; K8 with a prefix, a network prefix and a zone; K9 a colon at the start of
the text and after white space; K10 upper case; K11 `key:A8`; K12 a dotted and a dashed key; K13 `key:` then an address
that starts with two colons (three colons in all, refused today when a space stands before it).

**How.** Two constants and one generator in `tools/check_private.py`, and one more line in `Scan.found`, beside the line
that is there (which keeps its exact text, so the seen-to-fail scripts of AP-66 and AP-67 keep working):

    KEY = re.compile(r"(?:(?<![\w.-])(?![0-9a-f]{1,4}:)[\w.-]+|(?<![\w.:])):(?!:(?!:))", re.I)
    BODY = re.compile(r"(?:[0-9a-f]{0,4}:){2,7}[0-9a-f]{0,4}(?![\w:])", re.I)   # IP6 without its look-behind

    def after_keys(text):
        """Each match of BODY directly after the colon of a key (AP-72)."""
        for key in KEY.finditer(text):
            match = BODY.match(text, key.end())
            if match:
                yield match

    spots += [(match, "an IP address") for match in map(address_at, after_keys(text))
              if unsafe_ip(match[0]) and whole_word(text, match) not in allowed]

A match is judged by the same `unsafe_ip`, `address_at` (an address followed by a colon) and worker exception as any
other. The `(?!:(?!:))` skips a colon followed by a lone colon: that text can never parse, and skipping it keeps the
tester's input of repeated loopback forms from doubling in time (first prototype: 14.9 s to 41.1 s; with it, see Limits).
A test asserts `IP6.pattern == r"(?<![\w:.])" + BODY.pattern`, so the two cannot drift apart.

**What it allows, and why.** Everything that passes today still passes: the new line only adds findings, and an address
after a key is judged by the same allow rules (loopback, unspecified, documentation, the first eighth for two colons, the
worker script's eleven values). Text whose colon follows a key but whose rest does not parse is not an address and passes,
as today.

**Not stopped, and what covers it.**

| Not stopped | Why | Covered by |
|---|---|---|
| a key of one to four hex digits, a colon and an address, when key and address together do not parse (for instance `cafe:A8`) | such a key cannot be told from a group of an address; starting after it would refuse the tails of hex dumps and MAC-like rows. When key and address together parse, `IP6` judges them as one and refuses them (seen) | the compliance agent's reading; the docstring and `tools/README.md` name it |
| a row of eight hex groups after a key that is no group (`zz:` and eight groups) is refused, as with a space | not a gap but a cost: it is refused today with a space too | rewritten if ever met, never excepted |
| an installed copy of the check from before this ticket | an old copy fails **open** for the new form | CI checks every pull request with the current copy; item 5 (open point 1) |
| the pool's redaction of printed lines (`infra/worker/pool.py`, `Redact`) uses `IP6.sub`, not `Scan` | it is not a mode of the check, and the ticket does not name it; a line with `key:A2` is not redacted there | a question for the `pm` (open point 3) |
| as before: pieces, lines split, encodings, pictures, files with a NUL byte | unchanged | the compliance agent |

`services/runner/agent/agent.py` and `tools/devstate.py` use `IP6` beside their own `COLONS` pattern, which already
matches every text the new rule finds; they do not change. Every caller of `Scan` (the hooks, `devstate`'s whole-file
scan, the monitor, the CV page, `board-status`, `cv_live.py`) refuses the new form from now on; their suites must pass.

## Ordinary text with colons that must keep passing (seen with the prototype: 0 findings before and after)

Times (`12:30:45`, `at:12:30:45`, `t=10:20:30.123`, an ISO time with `Z` and with an offset); ports (`host:8080`,
`localhost:8080:80`); a URL with a port and colons in the path; Python slices (`x[1::2]`, `x[i::2]`, `x[lo:hi:2]`,
`x[::-1]`, `x[a:b:c]`, `a[f(x):1:2]`, `x[10::]`, `key: x[1::2]`); C++ and Rust names (`std::vector`, `std::chrono::abc::def`,
a name of hex letters after a namespace, `Vec::<u8>::new`, `<T as Trait>::abc::def`); log prefixes (`error: x`,
`error:bad`, `warning:x:y:z`, `error:` before three hex groups); after a key: a slice-like form in the first eighth, the
loopback, a documentation address; a MAC address alone and after `mac:`; `sha256:` and a hash; emoji codes; a URN with a
UUID; `{a:1,b:2}`; `a:b:c:d`; CSS `a:hover:not(.x)`; Ruby symbols; `image:tag:latest`; a Windows path; a Markdown table
row; a YAML item `- a:b`; a key before seven hex groups. Each of these is a pass row of the tests (P rows below).

## What the wider check refuses today (seen, at 571be23 and on the open branches)

| Run | Old check | Wide copy |
|---|---|---|
| `files` over the 967 tracked files of this branch | exit 0 | exit 1: two findings, `tools/tests/test_check_private.py` lines 36 and 725 |
| `commits fddb7ab..HEAD` (this branch; `fddb7ab` is its base on `main`) | exit 0 | exit 0 |
| `commits main..agent/AP-52-stuck-agent` (20 commits, 1 merge of `main`) | exit 0 | exit 0 |
| `commits main..agent/AP-71-pool-load` (8 commits, no merge) | exit 0 | exit 0 |

The two findings are the global example of the test data, written in two pieces whose second piece is a quote, a colon and
a three-colon form: under the new rule the quote ends a key. They are rewritten (step 1) by cutting the same example at
another colon, so that the second piece holds only a two-colon form in the first eighth; the joined value the tests use is
the same. Neither open branch adds a version of that test file, so no branch needs to be rebuilt; the finish skill's
rebuild rule does not apply. The build runs `commits` over the open branches again before its pull request, since they may
have moved (step 4).

## Cases and the broken version for each

One test per row, in `files`, `staged` and `commits` unless the row names other modes. Each broken version is an exact-text
replacement in a new committed script, `tools/tests/seen_to_fail_private_after_colon.py`, built like AP-67's: each text
asserted to occur once, the unchanged copy first required to pass, tests run with `python3 -B` and
`PYTHONDONTWRITEBYTECODE=1` in a copy, each named test required to fail for its named reason ("let through" or "a good one
refused"). **Every K row also runs against version 0, `tools/check_private.py` of the ref `base`** (the check on `main`
before the change), which the ticket asks for: each must fail there.

### Must be refused

| # | Case | Broken version that lets it through |
|---|---|---|
| K1 | `key:A2` | `BODY`'s repetition `{2,7}` becomes `{3,7}` |
| K2 | `key:A3` | `BODY`'s repetition becomes `{2,2}` |
| K3a | `ip6:A2` | the key must end in a letter other than a to f: `[\w.-]+|` becomes `[\w.-]*[g-z_.-]|` |
| K3b | `inet6:A3` | the same |
| K3c | `id:` and a unique-local address | `(?![0-9a-f]{1,4}:)` becomes `(?![0-9a-z]{1,2}:|[0-9a-f]{1,4}:)` |
| K4a | a key of eight hex letters before A2 | `(?![0-9a-f]{1,4}:)` becomes `(?![0-9a-f]+:)` |
| K4b | a key of five digits before A2 | the same |
| K5a | a quoted key: quote, colon, A2 | the second alternative `|(?<![\w.:])` is removed |
| K5b | a closing bracket, colon, A2 | the same |
| K6a | `eth0:inet6:A2` | the key's look-behind `(?<![\w.-])` becomes `(?<![\w.:-])` |
| K6b | a word key, a hex key, A2 | the same |
| K7a | `key:A2:` | `map(address_at, after_keys(text))` becomes `after_keys(text)` |
| K7b | `key:A2: up` | the same |
| K8a | `net:` and a network with a prefix | `BODY`'s look-ahead also refuses `/` |
| K8b | `net:A2/64` | the same |
| K8c | `key:A2%eth0` | `BODY`'s look-ahead also refuses `%` |
| K9a | a text that starts with `:A2` | the second alternative becomes `(?<=[^\w.:])` (it then needs a character before) |
| K9b | `key :A3` | the second alternative's look-behind also refuses white space |
| K10 | K1 in capitals | `re.I` left off `BODY` |
| K11 | `key:A8` | `BODY`'s repetition becomes `{2,6}` |
| K12a | a dotted key (`net.ipv6.addr:A2`) | the key's class `[\w.-]+` becomes `[\w-]+` |
| K12b | a dashed key (`link-local:A2`) | the key's class becomes `[\w.]+` |
| K13 | `key:` and an address that starts with two colons and has three | `(?!:(?!:))` becomes `(?!:)` |
| K14 | K1 and K2 in a file name (`files`, `staged`, `commits`) | AP-67's r15 version (`name()` drops the address kind) |
| K15 | K1 and K2 in a commit message (`message`, `commits`) | AP-67's r16 version |
| K16 | K1 in a branch name fed as the pre-push hook's input line | AP-67's r17 version |
| K17 | K1 in a tag message (`pre-push`, through the installed hook) | AP-67's r18 version |
| K18 | K1 in `--body` and in a `--body-file` of a `gh` command that sends text (`.claude/hooks/private_data.py`) | AP-67's r19a and r19b versions |
| K19 | the worker script with `key:` and one of its eleven values glued to it: refused, the whole word is not the listed value | the exception compares the address alone in place of the whole word (`whole_word(text, match) not in allowed` becomes `match[0] not in allowed` in the new line) |

K14 to K18 also fail with version 0 alone, which shows each mode reaches the new line.

### Must still pass (each seen to fail by a version that refuses it)

| # | Case | Broken version that refuses it |
|---|---|---|
| P1 | `at:12:30:45` and the other times above | a match that does not parse counts (AP-67's p06 version) |
| P2 | the slices above, with and without a key | the same version for the ones that do not parse; AP-67's allowance dropped for `key:` with a slice-like form |
| P3 | a row of nine two-digit hex groups, and one after `mac:` | the key's `(?![0-9a-f]{1,4}:)` removed (every run is a key) |
| P4 | `::` alone and `key:::1` | the unspecified test dropped; the loopback test dropped |
| P5 | `key:` and a documentation address | the IPv6 documentation range dropped |
| P6 | a name of hex letters after a namespace (`Foo::` and a hex name with two colons) | the key may end in two colons: `):(?!:(?!:))` becomes `)::?(?!:(?!:))` |
| P7 | `<T as Trait>::` and a hex name | the same |
| P8 | the log prefixes, `sha256:`, a URN, CSS, emoji codes, `a:b:c:d` | a match that does not parse counts |
| P9 | the worker script and its eleven values, in every mode (AP-66 and AP-67's tests) | one value taken out of `EXCEPTED` |
| P10 | `IP6.pattern` equals the look-behind plus `BODY.pattern` | `BODY`'s repetition changed (K1's version) |
| P11 | the check's own file, the seen-to-fail scripts and the rewritten test lines pass `files` (`test_this_repository_is_clean`) | the step-1 rewrite undone |

AP-66's and AP-67's seen-to-fail scripts must still report 0 not caught on the final tree (their replaced texts are kept).

## Limits

The ticket promises one: none of the tester's 5 MB inputs (`runs/AP-67/07-test.md`, row 20) takes more than twice its time
before. What can grow against it: the length of the text, the number of colons, of keys, of words before a colon, of
bodies that start a match and do not parse, and the length of one word. The inputs, fixed here so that before and after
are the same: T1 5 MB of colons; T2 of `a:`; T3 one million times A2 and a space; T4 of `1:2:`; T5 of `abcd:`; T6 of the
loopback form, a colon and a space. Added for the new rule: N1 of `k:`; N2 `key:A2 ` repeated; N4 of a quote and a colon;
N5 of `x:1:2:`; N6 of `a.b:`; N3 one word of 5 MB. Each is timed through `Scan().found` in one process, old and new copy
interleaved, twice each, one process at a time.

Seen on this server (2 processors, Python 3.14, **load 1.7 to 6.8 from other sessions**, so the figures are noisy):

| Input | Old (s) | New (s) | Ratio, pair by pair |
|---|---|---|---|
| T1 | 4.6, 4.7 | 8.5, 7.5 | 1.85, 1.60 |
| T2 | 2.9, 3.4 | 4.3, 5.0 | 1.48, 1.47 |
| T3 | 47.1, 37.6 | 47.3, 39.1 | 1.00, 1.04 |
| T4 | 4.5, 3.4 | 4.8, 6.1 | 1.07, 1.79 |
| T5 | 3.2, 3.0 | 3.9, 3.5 | 1.22, 1.17 |
| T6 | 19.4, 34.4 | 30.6, 36.6 | 1.58, 1.06 |
| N1 | 4.3, 4.6 | 7.8, 9.3 | 1.81, 2.02 |
| N2 | 3.7, 5.1 (finds nothing) | 24.6, 17.8 (finds and parses a million addresses, like T3) | not comparable |
| N3 | 2.1 | 2.8 | 1.33 (first run only) |
| N4 | 4.4, 6.6 | 8.8, 9.2 | 2.00, 1.39 |
| N5 | 4.4, 5.4 | 7.2, 10.8 | 1.64, 2.00 |
| N6 | 5.1, 5.1 | 10.3, 6.5 | 2.02, 1.27 |

The bound holds for T1 to T6 in every pair. The N inputs are not under the ticket's bound; they show no input grows
faster than linear (N3, one long word, costs one scan of the word).

T1 is closest to the bound: every colon is a place where the key pattern is tried. If the build's own measurement of T1 is
above 2.0, the key's first look-behind gets `(?=[\w.-])` in front (no key can start at a colon) and is measured again;
the decider may also take the ratio with both measured on an idle machine. The existing quick tests (`a large file full of
findings`, `a large script`, under 5 s) must keep passing.

**Files the code reads.** None new; no policy file. The key rule is a constant in the check.

## Definition of Done

| Item | How it is met | Check before the merge (tester, own clone) | Seen to fail |
|---|---|---|---|
| 1. key, colon, address refused in every mode, two and three or more colons | `KEY`, `BODY`, `after_keys`, the new line | `python3 -B tools/check_private.py --self-test`; K1 to K19 | version 0 (`base`) and each row's version, by the seen-to-fail script |
| 2. what passes still passes; `files` and `commits` over the branch | the new line only adds findings; step-1 rewrite | P1 to P11; `python3 tools/check_private.py files`; `python3 tools/check_private.py commits base..HEAD`; the same `commits` over each open branch | each P row's version; the table above shows `files` refusing `main` without the rewrite |
| 3. docstring and `tools/README.md` | both name only the hex-key form, with the reason | `grep` of both for the old sentence ("directly after a colon (a key and its value"): no hit; reviewer reads both | the old sentence is on `main` |
| 4. times on the six inputs, at most twice | measured above, again in the build | the tester times T1 to T6 with `base`'s check and the new one, interleaved, in its own clone | figures above |
| 5. after the merge, `install` in the main checkout, copy equal | cannot be proven before the merge | moved to a follow-up ticket (open point 1); before the merge, the live hook in a throwaway clone (step 3) | a scratch commit holding K1 refused |

None needs a deploy, a heavy slot or an outside call.

## Commit order

Never `--no-verify`. All light; one process at a time. Before step 1: compliance clears this plan, the decider decides, the
`pm` has moved item 5, and `python3 tools/board.py move AP-72 in-progress` runs.

1. Rewrite lines 36 and 725 of `tools/tests/test_check_private.py` (the global example cut at another colon). Commit.
2. Change the check (`KEY`, `BODY`, `after_keys`, the new line, the docstring's rule and "What it does not find"), its
   tests (K and P rows, the drift test), the new seen-to-fail script, `tools/README.md`, `CHANGELOG.md`, `STATUS.md`. Commit.
3. Live hook, in a throwaway `git clone` of the branch (this folder is a worktree: `git rev-parse --git-dir` and
   `--git-common-dir` differ, seen, so `install` here would write the main checkout's hooks): `install`, `cmp` of the tool
   and the installed copy, a scratch file holding K1 written from pieces by a script, `git add`, `git commit`, each alone:
   **refused**. The clone is deleted.
4. Run the seen-to-fail script, AP-66's and AP-67's, `--self-test`, every tracked `test_*.py` that names the check (seven
   files: `tools/tests/test_check_private.py`, `test_devstate.py`, `test_check_ci_tests.py`,
   `services/runner/test_show.py`, `infra/monitor/test_monitor.py`, `infra/worker/test_pool.py`,
   `infra/prod-server/test_deploy.py`, each alone), the timings, `files`, `commits base..HEAD` and `commits` over the open
   branches; write the build record.

**Touches another checkout, marked:** the main checkout's installed hooks stay the AP-67 copy until `install` runs there
after the merge (item 5, open point 1). Until then CI is the guard.

## Evidence

- Prototype on sample texts (scratch, deleted): K1 to K13 old 0, new 1 each; every pass case above old 0, new 0; the two
  not-stopped hex-key cases old 0, new 0. Output was counts only.
- `files` and `commits` with the old and the wide copy: the table "What the wider check refuses today"; output was file and
  line only.
- `git rev-parse --git-dir` and `--git-common-dir` in this folder print different folders (a worktree).
- `git grep -l -F check_private -- '*test_*.py'`: the seven files of step 4.
- The step-1 rewrite, tried on the two lines in the scratch copy: one finding each before, none after; the joined value is
  the same string.
- `python3 tools/check_private.py files` with this record in the tree: exit 0 (it warns that the private list is absent
  here, which has an open request). The wide copy over the same tree names only the two test lines, not this record.

## Check against the first paragraph of the finish skill

- What it must stop, what it does not and what covers that; allowed is a named good set (today's allow rules), the rest
  denied: "The rule".
- One row and one broken version per case, exact text asserted once, by a committed script reading `base`, `python3 -B`
  and `PYTHONDONTWRITEBYTECODE=1`: "Cases". No step is stopped or faked, so no stop counter.
- The one limit (time) lists what can grow and feeds each: "Limits". No new file is read.
- A check per item that the tester can run in its own clone; the item only a run after the merge can prove is moved to a
  follow-up ticket before the build (open point 1). The figures are measured, with the load named.
- The step touching another checkout is marked; the live hook runs in a throwaway clone.
- The finish skill's rule for a check that refuses more: `commits` run at the plan over this branch and the two open
  branches (all pass); a rebuild is not needed.

## Decisions and open points

1. **Item 5 is moved, word for word, into a follow-up ticket before the build** (finish skill: "an item that only ... a run
   on the server after the merge can prove"). Proposed: the `pm` files it (Task, light, its work is the main checkout's
   `install` and the `cmp`, recorded), and AP-72 keeps the live-hook proof in a throwaway clone. Other reading: the decider
   treats it as AP-67 treated its condition 7 (the close records it); the skill's sentence says the plan is not approved
   while it holds such an item, so this plan does not propose that.
2. **A quote or bracket before the colon counts** (K5). It costs the two test lines of step 1. The narrower rule, keys
   only, needs no rewrite (seen: `files` exit 0 with it) but lets a quoted key through. Proposed: the wider rule.
3. **The pool's redaction** (`infra/worker/pool.py`, `Redact`) uses `IP6.sub` and does not see `key:A2`. Not in this
   ticket's items. A question for the `pm`: a ticket, or a line in AP-65, which works on the pool.
4. **T1's ratio** is 1.6 to 1.8 under load. The fallback is named under "Limits".

## Workflow observations

- The first prototype doubled T6's time; only timing the tester's exact inputs showed it. Row 20 did not write its inputs
  out exactly (which address was repeated a million times); this plan fixes them so that before and after match.
- Other sessions raised the load from 1.7 to 6.8 during the timings; interleaving old and new kept the ratios fair.
