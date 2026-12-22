---
ticket: AP-72
stage: test
role: tester
result: pass
commit: d62ed38809cbd04a417c95d21ce253f99f0314bc
model: claude-sonnet-5-5
tokens_out: total 65752
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Pass. Every refusal case (K rows, all modes) is refused by the built check and let through by the check of `base`; each of
the three hand-made broken versions is caught; every pass case still passes; `files` and `commits base..HEAD` are clean;
all 159 unit tests pass; the times of T1 to T6 are at most 1.73 times the old in any pair, and at most 1.4 in the medians.
No heavy slot used; one process at a time. CI on this commit was running and is not part of this record.

## What was done

Cases written before running, in scratch scripts outside the clone, each address joined from pieces so that no address
stands in a command line or in this record. Cases ran in scratch git repos with a no-reply identity. Version 0 is
`git show base:tools/check_private.py`. No `install` was run; the private list was not named or read (the check prints
that it is missing here, so the private-value kind was not exercised). The scratch state folder was set for the unit run.

## Evidence

| # | Case | Expected | Result |
|---|---|---|---|
| 1 | 23 refuse cases through `files` and `staged`: key and two-colon address (K1), three or more colons (K2), keys `ip6`, `inet6`, quote, closing bracket, JSON, `eth0:inet6:`, address followed by a colon (with and without text), `/64`, text starting with the colon, space before the colon, capitals, seven colons, dotted and dashed keys, an address starting `:::`, eight-letter hex key, five-digit key, YAML list, tab, non-ASCII key | all refused, one line, no address printed | 23 of 23 refused in both modes, no address in output |
| 2 | the same 23 with version 0 | let through (the ticket's bug) | 23 of 23 let through |
| 3 | 18 pass cases: times `12:30:45` (also after a key), slices, nine hex groups (also after `mac:`), `::` alone, `key:::1`, `key: ::1`, documentation address, `Foo::dead::beef`, `<T as Trait>::fade`, `sha256:`, URN, `a:b:c:d`, CSS, emoji codes, log prefix, `key:1:2:3` | pass in `files` and `staged` | 18 of 18 pass |
| 4 | modes without installed hooks, both address forms: `message` file, `commits HEAD~1..HEAD` on a message, `commits` on a file, `staged` on a file name, `pre-push` fed a branch-name line, the privacy hook fed a GitHub create command with `--body-file` and with `--body` | each refused, nothing echoed | 14 of 14 refused (hook exit 2), no address echoed |
| 5 | broken version: key's second alternative removed | quote, bracket, JSON, start-of-text, space-before cases let through | K5a, K5b, K5a2, K9a, K9b and the tab case let through |
| 6 | broken version: `(?![0-9a-f]{1,4}:)` removed | row of nine hex groups refused | P3 refused |
| 7 | broken version: `(?!:(?!:))` becomes `(?!:)` | the `:::`-start case let through | K13 let through |
| 8 | extra evasions: `=` instead of colon, two spaces, nested keys, CRLF, brackets, non-breaking space before the colon, zero-width character in the key, two keys on a line, trailing dot, two hex keys, 5000-character line | refused | all 11 refused (version 0 refused 5 of them: those that parse as one address) |
| 9 | the documented gaps: `key::A2`, `key:A2:word`, `A2:word` bare | pass, as the docstring and README say; a hex key `ab:` plus an address that parses is refused | as documented. Version 0 passes the same three |
| 10 | `python3 tools/check_private.py files` over the branch; `commits base..HEAD` | exit 0 | exit 0 both |
| 11 | `python3 -B -m unittest tools.tests.test_check_private` (state variable set to a scratch folder) | pass | 159 tests, OK, 152 s |
| 12 | item 3: grep for the old sentence ("directly after a colon (a key and its value ...") in `tools/`, `docs/`, `STATUS.md` | none | none; docstring and README name the three remaining forms with reasons (read; matches plan decision condition 3) |
| 13 | timings, 3 interleaved pairs per input, 5 MB inputs, `Scan().found`, one process at a time, load 3.4 to 5.9 (old/new seconds, median ratio) | median at most 2.0 | T1 3.48/4.77, 3.44/4.71, 4.81/8.32: 1.37. T2 1.40. T3 1.17 (pairs 0.74 to 1.25). T4 1.31. T5 1.31 (largest pair 1.67). T6 1.20. Largest single pair 1.73 (T1). N inputs, not judged: N1 1.34, N3 1.37, N4 1.68 (largest pair 1.98), N5 1.38, N6 1.31 |
| 14 | condition 7 list: version 0 against K1, K2, K5a, K9a, K13; three broken versions; every mode; P1 to P8; timings | all run | rows 2, 5 to 7, 4, 3, 13 |

Items of the ticket: 1 held (rows 1, 2, 4 to 8); 2 held (rows 3, 10); 3 held (row 12, wording by reading); 4 held
(row 13). Item 5 was moved to AP-76 by the plan decision. Not run: the builder's seen-to-fail scripts (my own broken
versions stood in for them), AP-66 and AP-67's scripts, the pool's redaction (AP-65's), CI, the live hook after `install`
(forbidden for the tester).

## Decisions and open points

None failing. Note: `staged` exits 1 for a commit whose author address is not a no-reply one, so a test identity needs
one; unrelated to this change.

## Workflow observations

The load of 3.4 to 5.9 from other sessions made single timings vary up to 1.5 times between equal pairs; medians were stable.
