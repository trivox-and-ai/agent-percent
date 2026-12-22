---
ticket: AP-72
stage: review
role: reviewer
result: merge
commit: d62ed38809cbd04a417c95d21ce253f99f0314bc
model: sonnet
tokens_in:
tokens_out: total 39586
started: 2026-12-22
ended: 2026-12-22
---

## Summary

The check now refuses an IPv6 address directly after the colon of a key; the tests pass, my own probes agree, CI on the
commit succeeded, and the timings I repeated are within twice. No blocking finding. Verdict: merge.

## Definition of Done

1. Key, colon, address refused in every mode, two colons and three or more, each test seen to fail on `main`: the build
   record's table (73 broken versions, 0 not caught, version 0 = base's check) plus my run of
   `check_private.py --self-test`: 159 tests OK. Probes below.
2. What passes still passes: `python3 tools/check_private.py files` exit 0 on this tree; the build ran `commits` over
   the branch (exit 0); the self-test holds P1 to P11 (times, slices, `::`, allowed addresses, repository clean). Proven.
3. Docstring and `tools/README.md` no longer name the form; they name three remaining forms with reasons (diff read).
4. Times: I repeated T1, T2, T5 on 5 MB inputs, base vs new, on a loaded machine (load about 5.5 on 2 cores):
   T1 4.87/9.87 s (one pair, 2.0), then 7.06/9.6 and 7.29/7.99; T2 9.37/8.62; T5 4.98/7.2 (1.45). Spread between
   runs of the same input is above 2x (base T1 4.87 to 7.29), caused by the live show's load; the builder's three-pair
   medians (0.86 to 1.29) agree with the later pairs. Within the bound, not an exact proof for the first T1 pair.

Item 5 of the original ticket is AP-76's, moved by a recorded comment.

## Evidence

- CI run 51158318485 on d62ed38 (pull_request): completed, success.
- `--self-test`: 159 tests OK (244 s). `files`: exit 0.
- Probes with `Scan().found` (address built from pieces, not written here): refused after a bare key, a quoted key,
  JSON, a tab, a newline, upper case, a hex-letter key, `=`-free forms in brackets and after a comma, a three-or-more
  colon form, a key with a non-ASCII letter, an empty key, a zone suffix. Not refused: `12:30:45`, `a[1:2:3]`,
  `std::abc::def`, `ab:cd:ef:01`, a key followed by two colons, and an address followed by a colon and a word; the
  last two are documented gaps.
- Not run: the 200+ other suites (the builder and coordinator ran them; four timing failures under load named by the
  coordinator, in code this ticket does not touch). The live hook and the install are AP-76's.
- Pages: no outside page is needed.

## Findings

- note, `tools/check_private.py` KEY/BODY: the documented gaps stay (two-colon key form, address then colon-word); an
  agent reading remains the cover.
- note, `runs/AP-72/05-build.md`: timing script not committed, so the builder's times cannot be repeated exactly; I
  repeated them with my own script.
- note: changed files outside the DoD are board rank renames, AP-73, AP-76, AP-71/AP-65 comments (board moves from the
  pm's plan decision), CHANGELOG and STATUS; none needed by an item, none harmful.

Blocking: 0.
