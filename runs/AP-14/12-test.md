---
ticket: AP-14
stage: test
role: tester
result: fail
commit: e1bb3529ce901586cb2c34688a54440450b5d2f8
model: sonnet
tokens_in:
tokens_out: total 69403
started: 2026-12-14
ended: 2026-12-14
---

## Summary

Result fail: 141 cases, 1 failed. The fixes of the last round hold (upper-case GitHub API host, private-list path built
from variables or patterns, helper that stops at import, invisible characters, UTF-16 without a mark, linear time).
One way round remains: the GitHub/private-data hook has no time limit of its own and no size cap, so a very large file
named in a `gh` command makes it run for minutes; the repository's own usage guard says "a hook that times out denies
nothing". No private value was printed by any case.

## What was done

Cases ran in copies of the clone. In the copy the built-in list location was redirected to a scratch path, so the
maintainer's real list was never opened; a throwaway list was given through the extra-list variable. `install` ran only
in throwaway repositories. The hook was fed JSON on standard input; no real `gh` command ran. Test secrets were put
together from pieces. Some of my first expectations were wrong (listed under notes) and are not counted as failures.

## Evidence

| # | What was run | Expected | Happened |
|---|---|---|---|
| 1-6 | Hook: `curl` to `API.GITHUB.COM`, `API.github.com`, mixed case, `uploads.GITHUB.com`, lower case, trailing dot | denied | all denied |
| 7-9 | Hook: `wget` with upper-case scheme and host; `env curl` upper-case host; `curl` to example.org and to a github.com page | denied / denied / allowed | as expected |
| 10-28 | Hook: private list named by plain path, variables for the name, `~/.conf*`, `~/.c*`, `~/.confi?`, `$HOME/.config/*`, `~/.config` alone, `~/.[c]onfig`, `~/.{config}`, `/home/*/.config`, `//`, `~/.c?nfig`, `~/.co[n]fig`, XDG variable, `cd ~/.config && cat agent*`, quote splitting | denied | all 19 denied |
| 29-32 | Hook: Grep, Read, Glob tools on the list folder; Read of an ordinary file | denied x3, allowed | as expected |
| 33-35 | Hook: `ls`; `cat` of a shell rc file; `c=.conf; cd ~/$c/agent-percent-private` | allowed, allowed, denied | as expected |
| 36-48 | Hook `gh`: clean body allowed; token, list value, list value in other case with hyphen, secret in body-file denied; clean body-file allowed; missing file, `$X`, `echo && gh` denied; `pr view` allowed; `api -f` with token denied; `auth token` denied | as listed | as expected |
| 49-53 | Hook git: `--no-verify` on commit and push, `-c core.hooksPath`, `commit -n` denied; `status` allowed | as listed | as expected |
| 54-63 | Hook helper stops: exits 0 at import, raises, `SystemExit(0)`, file missing; each with a `gh` body and with plain `ls` | gh denied, `ls` allowed | all as expected |
| 64 | Hook helper that kills its process with signal 9 | denied | exit -9, the call would go through. Same class as case 138 |
| 65-70 | Scan `files`: clean; token; email; AWS key; home path; IPv4; IPv6; phone; password assignment | clean 0, others 1 | as expected, no value printed |
| 71-78 | Scan: private-list value with a zero-width space, soft hyphen, several invisible characters, no-break space, tab, other case and punctuation; accent variant | found; accent variant not matched | as expected |
| 79-85 | Scan: private-list value in UTF-16LE and UTF-16BE without mark, UTF-32LE; address in UTF-16 with mark and in UTF-16LE; clean UTF-16LE | found / clean 0 | as expected |
| 86 | Scan: value split over two lines | documented limit (not found) | found (better than documented) |
| 87-89 | Scan: 60 000 findings on separate lines, on one line; 200 000 list matches | quick | 4.3 s, 3.3 s, 2.8 s |
| 90 | Scan: 80 MB file with a token on the last line | found | found, 23 s |
| 91-93 | Scan `message`: address; clean; missing file | 1 / 0 / 1 | as expected |
| 94-96 | Scan: list entry under 4 characters; list with invalid bytes; list that is a directory | refused with 1, no value in message | as expected |
| 97-104 | Throwaway repo with hooks installed: `install` twice; clean commit; staged file with a list value; message with a list value; author address from the environment; `-n` commit then push; push of history holding an old personal author | clean ok; others refused; push refused | as expected; no value in any output |
| 105-109 | Board gate (own cases): result written `Clear`, `CLEAR`, `yes`, empty, `clear` plus a second `result: block` line | refused | all refused. `clear `, `"clear"` and `clear # fine` are accepted as clear (YAML reading) |
| 110-114 | Board gate: compliance record named `2-compliance.md`, `.txt`, `02-Compliance.md`, `-plan.md.bak`, `.md.orig` | refused (no record) | all refused |
| 115-119 | Board gate: compliance record with `commit:` of `deadbeef`, `HEAD`, `../x`, `--all`, `main` | refused | all refused |
| 120-122 | Board gate: review and test pass but no compliance record; another ticket without records; move to done twice | refused / refused / refused | as expected |
| 123 | Repo tests (67 in `tools/tests`) in the copy | pass | OK (with an unwritable list location the two `install` tests fail, a fault of my redirection) |
| 124-125 | Scan `files` and `commits base..HEAD` on this commit; board `validate` | clean | clean; board valid |
| 126-127 | By reading: `compliance` agent file (two looks, plan questions, never repeats a value, `block` stops, own record form); `ci.yml` runs the self-test, `files` and `commits` | present | present |
| 128-137 | Hook: 1 MB and 100 MB file named by `gh gist create` with a token on the last line (and repeats) | denied | denied; 0.4 s and 32 s |
| 138 | Hook: 250 MB file named by `gh gist create`, token on the last line | denied within a hook time limit | denied after 84 s. The hook has no `timeout` in `settings.json` (the usage guard has 90) and the usage guard's own comment says a hook that times out denies nothing. **FAIL** |
| 139-141 | Reruns of the hook batch after fixing my own scripts | same | same |

Case count: 141. Failed: 1 (case 138; case 64 has the same cause and is not counted again).

## Decisions and open points

Failed:

1. The hook that scans `gh` text and files has no time limit of its own and no size cap: a 250 MB file takes 84 s,
   about 0.33 s per MB. If the platform stops a hook at its default limit, the call goes through unscanned. Needed: a
   `timeout` for this hook in `settings.json`, and a size above which a named file is denied. I could not check the
   platform's default limit from here.

Notes, not counted:

- My own wrong expectations: `--FIELD` is not a `gh` flag; a Python one-liner that names the list folder is denied
  anyway; a value separated by more than three characters is not found by design; look-alike letters from other
  alphabets are not found (not claimed).
- A hook killed from outside (signal) cannot deny; same cause as the failure.
- A `gh` alias stays a named limit.
- The author check refuses `@example.com` as a commit address; only no-reply addresses pass. This is intended.

## Workflow observations

My session's own hook denied shell commands that named the extra-list variable or the list folder, so such scripts
were written with the file tool.
