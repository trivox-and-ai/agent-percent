---
ticket: AP-54
stage: test
role: tester
result: pass
commit: 829c74a5cb7681b84af680198c9280c0d4199c4d
model: sonnet
tokens_in:
tokens_out: total 44468
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Pass: 27 cases run, 0 failed. The failed case of the earlier test (`10-test.md`, case 6: the retro's merge gate read `hits: 7`, all from the phone shape firing on commit hashes and token counts) now reads `hits: 0`. The three Definition-of-Done items still hold by counts: the page answers `ready True 9 14`, the checker says `good (9 sections, 14 entries)` and `picture: same`, the setting is nowhere else. Two notes on the new shape rule (it misses two odd phone forms), neither a failure.

Light, read-only cases only; the heavy slot was not held. Nothing live was written, restarted or deployed. The restart subcommand was not invoked (its stub-based unit tests ran). No CV folder was opened, listed or named, no environment file was read, no CV value was printed.

## What was done

Read the ticket and the diff (`base...HEAD`). Since the last tested commit the code changed in one place: the leak scan's phone shape now blanks ordinary record numbers (hashes, times, percentages, labelled counts, URL segments, known short hashes) before the CV rule looks. I ran the failed case first, then my own probes of the new rule, then the live read-only checks and the scan's bad inputs.

## Evidence

| # | What was run | Expected | What happened |
|---|---|---|---|
| 1 | Earlier failed case: the retro's gate as written: `scan --pid <page MainPID> --page 8018 --base base --text <made-up PR body with a run id and a token percentage> --text <made-up merge message>` | `hits: 0`, exit 0 | 70 needles, 705 tracked files, 0 untracked, 17 commits, 2 extra texts, images 0, shapes 0, `hits: 0`, exit 0 |
| 2 | Same scan with a made-up text holding a made-up phone and a made-up gmail address | 2 shapes, `hits: 2` | shapes 2, `hits: 2` |
| 3 | `test_cv_live.py` (35 tests, includes the new shape rows and the test over the committed AP-54 records) | all pass | OK |
| 4 | `test_readme_commands.py` | pass | 8 tests OK |
| 5 | `cv_live.py page` (live, DoD 2) | `ready`, counts as the build | `ready True 9 14`, exit 0 |
| 6 | `cv_live.py check` (live, DoD 2) | good, `picture: same` | `cv.json: good (9 sections, 14 entries)`, `email.txt: good`, `picture: same (200)`, exit 0 |
| 7 | `cv_live.py elsewhere` (live, condition 2) | 0 0 0 | `show.env: 0; this shell: 0; show process: 0 (no show process read)` |
| 8 | Phone forms I wrote (plain, dashed, dotted, bracketed, spaced, `+` forms, `####`, Russian 8 and +7, `tel:`, `tel:+`, `mobile`, `t.me/+`, "my number is", "id", "version" followed by ten digits, "### #######") | each counts 1 | all 1 |
| 9 | Ordinary record text: a 40-character hash, `183143 (34 %)`, a hash alone | each counts 0 | all 0 |
| 10 | Odd forms that could hide a phone: digits glued to letters (`tel5551234567`), after a labelled word (`run`, `pid`, `port`, `total`, `tokens` plus digits), before a unit (`ms`, `bytes`, `sec`, `tokens`, `%`), after a named URL segment (`wa.me/5551234567`, `.../runs/<n>`) | blind spot or counted | 0 for all of these. A real phone could pass in these forms. Note A below |
| 11 | A real phone beside an ordinary hash in one line | 1 | 1 (the unit test covers it too) |
| 12 | `scan --text <missing file>` | a word, non-zero | `failed: FileNotFoundError`; the exit status shown by my pipeline was that of `tail`, so not read (the earlier test read exit 2 for the same input) |
| 13 | `scan --base nosuchref` | a word, non-zero | `failed: CalledProcessError` |
| 14 | `scan --pid 999999` (no such process) | a word | `no setting in the page process` |
| 15 | Images added or changed on the branch | 0 | 0 |
| 16 | Untracked files in the clone | 0 | 0 (`git status`, and the scan's `untracked files read: 0`) |
| 17 | `/home/` in the added lines of the branch | no path | 3 lines, all the word `/home/` named as a thing searched for in test tables, no path |
| 18 | `AGENT_PERCENT_CV` next to `show.env` in `STATUS.md`, `docs/`, `board/`, `services/`, `README.md` | none saying the setting is in `show.env` | 0 |
| 19 | `STATUS.md` still names the private list as open (condition 13) | yes | yes (the item about the empty private list stands) |
| 20 | Second run of the gate scan, same inputs (same command twice) | same result | `hits: 0` again |
| 21 | Seen-to-fail of the new rule, by reading the tests: a stage record with a hash and token counts commits clean (hits 0); 12 real phone forms and an address still count; a short hash of digits only counts unless its commit is known | present and passing | present in `test_cv_live.py` (rows `RowH_ShapesInRecords`, the new `RowL` case), all pass in case 3 |
| 22 | DoD 1: content as text, three contacts, no phone, no picture | as the specification | by reading, counts only: 9 sections, 14 entries, email flag true, same as the build; not compared with the private specification (not opened, by rule) |
| 23 | DoD 2: `/cv/text` answers `ready`, `cv.py check` both files good, counts only in the record | yes | cases 5 and 6 |
| 24 | DoD 3: no CV content, contact value or folder name in the repository, a record, a commit message or the stream; how it was checked | scan 0 hits | case 1 (70 needles from the page and the page process's environment, 705 tracked files, 17 commits, extra texts), cases 15 to 18 |
| 25 | Condition 12 (tester repeats live checks) | run | cases 1 to 7 |
| 26 | Condition 13 (record and branch against ruling 5) | no value, folder, home path, host name, digest, image | cases 15 to 19; this record follows the same rule |
| 27 | Conditions 4 to 6 (heavy restart steps) | not repeated | not run: they need the heavy slot and a live restart. The stub-based restart tests ran in case 3 |

## Notes

- **A. The shape rule has two blind spots for a phone written oddly.** Digits glued to letters (`tel5551234567`) and digits after a named URL segment (`wa.me/5551234567`) count 0, as do digits after a labelled word such as `run` or `pid` and before a unit such as `sec`. The code says each pattern is narrow and a phone written plainly matches none, which holds (case 8). The scan's other layers stay: the page-sourced needles, and `cv.py`, which refuses a phone in the CV. An agent would write these forms only to get past the scan, so this is a note. If the scan is used on text that may hold a WhatsApp link, the `wa.me/` form should be added.
- The same-kind search for the earlier failure (the shape rule counting ordinary record numbers): the members tried were commit hashes, token counts with a percentage, run ids, times and durations, URLs with numbers, versions, byte sizes. All now count 0 (cases 9 and 21, and the committed AP-54 records).

## Not run

Conditions 4 to 6 and the live restart (heavy slot not held). A screenshot (none taken, by rule).
