---
ticket: AP-54
stage: build
role: developer
result: done
commit:
model: opus
tokens_out: total 183143
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Done. The live page shows the maintainer's CV from the CV folder: `/cv/text` answers `ready True 9 14`, `cv.py check` on
the folder the page process's own environment names says both files are good with the same counts, and the picture is
the folder's address (`picture: same (200)`). The setting lives only in the page's drop-in; it is in neither
`~/show.env`, this shell nor the show (`0 0 0`). The leak scan finds nothing (`hits: 0`). The check scripts are
committed in `infra/prod-server/cv_live.py` with `test_cv_live.py`, which breaks every check once on made-up data
(27 tests). Built under the fourteen conditions of `03-plan-decision.md`, which win over the plan. Steps 0, 1 and the
committed checks ran light; step 2 ran once the coordinator gave this agent the heavy slot (AP-25's build had finished).

## What was done

**Precondition (condition 4, first time).** `systemctl --user list-units 'agent-percent-broadcast*' --no-legend | wc -l`
printed `0` right before step 1. Nothing was on air while the specification was read and the files were written.

**Step 1: the fill.** The specification and its answers were read with the file-reading tool only, as the maintainer
allowed. The CV folder is new, outside every repository, the show's clone and the specification's folder; its last part
carries a random token of more than eight characters (condition 8). Commands, as run, with placeholders:

    read -r d < "$SCRATCH/cv-where"; test ! -e "$d" && install -d -m 700 "$d" && test -O "$d" && echo made
    read -r d < "$SCRATCH/cv-where"; chmod 600 "$d/cv.json" "$d/email.txt"; python3 services/web/live/cv.py check "$d"; echo "exit $?"

`cv-where` was written with the file-writing tool; `cv.json` and `email.txt` were written with the file-writing tool
straight into the folder (condition 10). Outputs read: `made`, then

    cv.json: good (9 sections, 14 entries)
    email.txt: good
    exit 0

**What went in, by count (ruling 5: no content, no names).**

| | Count |
|---|---|
| sections of the specification's CV part / sections in `cv.json` | 9 / 9 |
| entries of the specification's CV part / entries in `cv.json` | 14 / 14 |
| `approach` | not used: the page draws it before the summary, which would reorder the specification |
| strings cut at a sentence boundary | 0 |
| strings refused by `cv.py`'s rules (phone or email form) | 0, so AP-33's allow-list trigger did not fire |
| facts the specification's answers confirmed and added to their place | 3 |
| sentences taken word for word from the fact bank for an entry the answers asked for | 2 |
| strings with a note to the editor removed (no word added) | 4 |
| left out: pictures (photo, screenshots, diagrams) | 11 |
| left out: buttons, links and the footer (the page draws the three contacts itself; no CV file exists) | 6 |
| left out: parts that are not CV content (requirements, hosting, open questions, do-not-use lists) | all |
| phone number, home address, date of birth, family | none in the files; `cv.json` has no field for a phone or a picture |
| names the answers exclude, found in `cv.json` | 0 (leak scan below) |

The specification's answers were followed. English only.

**Committed check scripts (conditions 1, 2, 7).** `infra/prod-server/cv_live.py`, one file holding no value:

- `dropin WHERE` writes `~/.config/systemd/user/agent-percent-page.service.d/cv.conf` (folder 700, file 600) through a
  temporary file and a rename from the path in the one-line file; it prints `written` or `unchanged`, or a refusal
  without the value. A path that is not absolute, holds a space, a `%`, a quote or `..`, or is not a folder is refused.
- `undrop` removes it (the way back of condition 6): `removed` or `absent`.
- `restart` opens the deploy's own lock (its unit's `AGENT_PERCENT_DEPLOY_STATE`, else the default state folder)
  without creating it, refuses while `results/updating` exists, takes `flock(LOCK_EX|LOCK_NB)` and runs `daemon-reload`
  and `restart agent-percent-page.service` while holding it (condition 5). It removes neither the marker nor the lock.
- `page` prints `state email sections entries` from `/cv/text` and never echoes a body that is not JSON.
- `check` reads `AGENT_PERCENT_CV` from `/proc/<MainPID>/environ` of the page, runs `cv.main(["check"])` in-process and
  compares `/cv/email.png` with `cv.png` of the folder's address: `picture: same (200)` or `differs`.
- `elsewhere` prints `show.env: N; this shell: N; show process: N`, each 0 or 1.
- `scan` is the leak scan of ruling 3: needles from the builder's folder (`--where`: path, last part, address, name and
  its long words, headline, every CV string of 40 characters or more), from a page process (`--pid`) or from the public
  page (`--page`) for a tester, plus `--excluded`; inputs: tracked and untracked files, every branch commit's message and
  diff, extra texts (`--text`: the PR body, the merge message), image files added or changed on the branch, phone and
  email shapes on the branch's added lines and messages, and the shell command texts of a session transcript
  (`--commands`). It prints counts, kinds and repository paths only.

`test_cv_live.py` imports AP-33's `GOOD_CV` and `FAKE_EMAIL`, uses temporary folders, settings files, unit folders,
locks and git repositories and a page server of its own process on a free port, and after each test asserts that no
output holds a made-up value. CI runs it (`.github/workflows/ci.yml`, step "The live CV screen's setting and checks").

**The leak scan, builder's run before step 2** (light; with `--where`, the scratchpad's excluded-names file and this
session's transcript):

    needles: 76
    excluded names in the CV: 0
    tracked files read: 683
    untracked files read: 2
    commits read: 3; extra texts read: 0
    images added or changed on the branch: 0
    phone or email shapes on the branch and in the texts: 0
    command texts: 27; with a needle: 0
    hits: 0

It runs again after step 2 and before the merge, with the PR body and the merge message as `--text`.

**README (condition 3).** The `AGENT_PERCENT_CV` paragraph of `infra/prod-server/README.md` now says that the setting
lives only in the page's drop-in, never in `~/show.env` (loaded by every shell and by the show), that the deploy leaves
the drop-in alone, and that a page server started by hand gets no setting. `AGENT_PERCENT_CV` and `show.env` were
grepped across `STATUS.md`, `docs/`, `board/` and the service READMEs: no other surface ties the setting to
`~/show.env`. `services/web/README.md` names the setting without saying where it lives, so it stays.

## Seen to fail (made-up data only; none touches `~/show.env`, the real unit folder, port 8018 or the CV folder)

| Row | Check | Good run | Broken run, seen to fail |
|---|---|---|---|
| C | `cv.py check` | `cv.json: good (3 sections, 2 entries)`, `email.txt: good`, exit 0 | unknown key: `cv.json: unknown field in the top level`, exit 1; `email.txt` removed: `email.txt: missing`, exit 1 |
| P | `page` | own server with the setting: `ready True 3 2` | setting unset: `none False 0 0`; one bad field: `none False 0 0`; a body that is not JSON: `unreadable 502`, body not echoed |
| E | `check`, the page process's environment | a child process with the setting: the two good lines | a process without it: `no setting`, exit 1 |
| I | `check`, the picture | `picture: same (200)` | the page's folder holds another made-up address: `picture: differs (200)`, exit 1 |
| L | `scan` | a made-up repository with a base and a branch: `hits: 0` | a long CV string in a file: `hit: notes.md: a CV string`; the folder's name in a commit message: kind `folder name`; the name upper-cased in an untracked file: kind `the name`; the address in a command text: `with a needle: 1` |
| L2 | `scan`, ruling 3's added inputs (condition 9) | as above | an image committed: `images ... : 1`; a PR body with a long CV string: `hit: text 1: a CV string`; an email form in a message and a phone in a file: `shapes ...: 2`; an excluded name present in the CV: `excluded names in the CV: 1` |
| S | `dropin` | `written`, one `Environment=` line, modes 700 and 600, then `unchanged`; an old line replaced, not added to | a writer that appends (its rename replaced by an append): two `Environment=` lines, which the one-line check counts; five bad paths refused, no file written |
| X | `elsewhere` (condition 9) | `show.env: 0; this shell: 0; show process: 0` | a planted line: `show.env: 1`; a planted show environment: `show process: 1`; a planted shell: `this shell: 1`; exit 1 each |
| K | `restart` under the lock | a free scratch lock: `restarted`, the stub saw `daemon-reload` then `restart` | lock file missing: `lock missing`, not created; lock held by another descriptor: exit 1, busy; marker present: `updating`; the stub saw no call; marker and lock still there |
| T | AP-33's CV classes with the setting set | `CvReader`, `CvPath`, `CvPage` pass with `AGENT_PERCENT_CV` on a second made-up folder | a copy of `test_show.py` without the line that clears the setting fails |

## Checks

| Run | Result |
|---|---|
| `python3 infra/prod-server/test_cv_live.py` | 27 tests, OK |
| `test_show` CV classes (`CvReader`, `CvPath`, `CvPage`, `CvTree`, `CvCommits`) | 32 tests, OK |
| `python3 infra/prod-server/test_readme_commands.py` | first seen to fail on the new paragraph (a `cv.py check` span unclassified), reworded; 8 tests, OK |
| `python3 tools/board.py validate` | valid |
| `python3 -m unittest discover -s tools/tests` | OK |
| `python3 tools/check_private.py files` | exit 0 (the private list is still missing: names not checked; `STATUS.md` open item) |

## Step 2: the page pointed at the folder (heavy slot held)

| Command (placeholders for values) | Output |
|---|---|
| `systemctl --user list-units 'agent-percent-broadcast*' --no-legend \| wc -l` (condition 4, second time) | `0` |
| `python3 infra/prod-server/cv_live.py dropin "$SCRATCH/cv-where"` | `written`, exit 0 |
| `python3 infra/prod-server/cv_live.py restart` (deploy lock held, no update marker) | `restarted`, exit 0 |
| `~/show/agent-percent/infra/prod-server/deploy health` | `health: a pass b pass c pass d pass` |

`~/show.env` was not changed and `deploy install` was not run (condition 1). No way back was needed (condition 6).

## Step 3: checked on the server (counts only)

| DoD | Command | Output |
|---|---|---|
| 1, 2 | `python3 infra/prod-server/cv_live.py page` | `ready True 9 14` |
| 1, 2 | `python3 infra/prod-server/cv_live.py check` | `cv.json: good (9 sections, 14 entries)`, `email.txt: good`, `picture: same (200)` |
| 2 | (the counts of the two lines above and of step 1) | equal: 9 and 14 |
| 3 | `python3 infra/prod-server/cv_live.py elsewhere` | `show.env: 0; this shell: 0; show process: 0`; the show unit is active but has no main process of its own (its work runs in a container), so its environment is the settings file's, counted 0 |
| 3 | `cv_live.py scan --where "$SCRATCH/cv-where" --excluded "$SCRATCH/excluded" --commands <this session's transcript>` | `needles: 76`, excluded names in the CV `0`, 686 tracked files, 4 commits, images `0`, shapes `0`, 50 command texts with a needle `0`, `hits: 0` |
| 3 | `cv_live.py scan --pid <page MainPID> --page 8018 --excluded "$SCRATCH/excluded"` (the tester's needles) | `needles: 75`, `hits: 0` |
| 3 | `python3 tools/check_private.py files`; `commits origin/main..HEAD` | exit 0 both (private list still missing: names not checked) |
| 2 | `~/show/agent-percent/infra/prod-server/public-check` | `200` |

**DoD 1** (the CV shows the specification; contact is links and email; no phone, no pictures): 9 of 9 sections and 14
of 14 entries of the specification's CV part, `ready`, email `True`, `picture: same`; `cv.json` cannot hold a phone or a
picture (the allow-list in `cv.py`) and the CV makes one `img`, the address (AP-33's tests); the answers were followed.
**DoD 2** (the live page reads the private folder): the `page` and `check` lines above, counts equal. **DoD 3** (no
leak): both scans `hits: 0`, images `0`, shapes `0`, no command text with a needle, `check_private.py` exit 0. The
terminal was kept clean: every output read was a word, a count or a verdict; nothing was on air (`0`, twice); content
went only through the file tools; shell commands got the folder only through `$SCRATCH/cv-where`, which was deleted
after the last scan. No screenshot of the real CV was taken. The branch merged `origin/main` without a conflict and the
board validated (60 tickets).

## Retro fixes (retro proposals 3 and 4)

- `restart` now refuses with exit 2 ("refused: a made-up lock needs a stub systemctl") when `--lock` or `--marker` is
  given and `AGENT_PERCENT_SYSTEMCTL` is unset. `main()` catches `OSError` and `CalledProcessError` and prints
  `failed: <class name>` only, exit 2.
- Seen to fail against the old `cv_live.py` (30 tests, 1 failure, 2 errors): `test_refused_without_a_stub_systemctl`
  (`AssertionError: reached systemctl`, the call was mocked, nothing reached the real program);
  `test_a_missing_excluded_file_is_a_word_not_a_traceback` (`FileNotFoundError`, uncaught);
  `test_a_folder_that_is_not_a_repository_is_a_word_not_a_traceback` (`CalledProcessError`, uncaught).
- Pass with the fix: `test_cv_live.py` and `test_readme_commands.py`, 38 tests, OK. `board.py validate`: 60 tickets,
  valid. `check_private.py files`: private list still missing, no hit.

## Round 2 fix (review `change` and test `fail` on `56f06b4`)

**Kind.** A shape rule too wide for the texts it scans. `shapes()` handed every line of the branch's records, messages
and extra texts to `cv.py`'s `phone_form`, a rule written for CV text, where any run of seven or more digits through
spaces, dots, dashes, slashes or brackets is suspect. Run records are full of such runs that are no phone: the hash on
every `commit:` line, token counts with a percentage, CI run numbers. A branch with stage records could never print
`hits: 0`, so the gate would have been ignored or loosened.

**Why it was possible.** No test scanned a real record. The scan tests used a made-up repository with one sentence in
it, and the scans before `5006ddd` passed only because the records with hashes did not exist yet.

**Members tried** (made-up text, `RowH_ShapesInRecords.ORDINARY`). Counted as a phone by the old code: a full hash with
a digit run, a short hash (`8304127e`), a 64-hex digest, token counts with `(37 %)`, a bare token total over a million,
"N recorded tokens", `CI run <11 digits>`, `(run <11 digits>, ...)`, an Actions URL with run and job numbers, ISO
date-times (`T` form and space form), durations (`1:23:45.678`, `12m 34s`, `<7 digits> ms`), byte counts (bare,
`KiB`, grouped with spaces) and a PID. Not counted by the old code either, kept as rows: version strings
(`3.12.10`, `v2.41.0`) and a loopback address with a port. A short hash of digits only (about one short hash in
27) cannot be told from a phone by its shape; it is blanked only when it starts a commit the repository knows.
Left counting on purpose: a long dotted number such as a private IP address or a four-part build number, which has
the shape of a dotted phone and has no business in a public record anyway.

**Change** (`infra/prod-server/cv_live.py`). `shapes(text, commits=())` now gives `phone_form` the line with the
ordinary record numbers blanked (`ORDINARY`, `ordinary_blanked`): words mixing letters and digits, times and durations,
numbers with `%` or a unit, numbers labelled `run`, `job`, `pid`, `port`, `total` or `tokens`, and numbers after a named
URL segment. `scan` passes the repository's commit names (`git rev-list --all`) so a digits-only short hash of a known
commit is blanked too. The plus-form rule (`check_private.PHONE`) and the email rule still read the whole line, and
`cv.py`'s rule for CV text is unchanged.

**Seen to fail against the old code** (35 tests, 15 failures, 1 error):
`test_seen_to_fail_ordinary_record_text_is_no_shape` failed on 13 of its 15 rows, e.g. `(line='commit: 3a9e04...')`,
`(line='the build 204518 (37 %), the checks 118034 (21 %)')`, `(line='CI run 50419283746: success')`;
`test_seen_to_fail_the_committed_records_of_ap_54`: `{'05-compliance.md': 1, '06-review.md': 1, '07-test.md': 1,
'08-compliance.md': 2, '09-review.md': 3, '10-test.md': 3, 'retro.md': 4} != {}`;
`test_seen_to_fail_a_stage_record_with_a_hash_and_token_counts` (scan in a made-up repository):
`(1, 'hits: 3') != (0, 'hits: 0')`; `test_seen_to_fail_a_short_hash_of_digits_only_when_the_commit_is_known`:
`TypeError: shapes() takes 1 positional argument but 2 were given`.
The guard the other way, `test_real_phone_forms_and_an_address_still_count` (13 phone forms with `+`, spaces, dashes,
dots, a slash and brackets, and an address), passes on the old code by design; it was seen to fail on two too-wide
masks: a first draft that blanked any number after a `/` (the row with a slash: `0 != 1`; this record quotes no
phone form, the scan would count it), and `ORDINARY` set to every number (9 failures, every form without a plus). The first draft's time pattern also blanked `1:80` inside
`127.0.0.1:8018` and was narrowed.

**Pass with the fix.** `test_cv_live.py` 35 tests OK (the records test reads every `runs/AP-54/*.md`, this one
included: 0 shapes); `test_readme_commands.py` 8 tests OK; `board.py validate`: 61 tickets, valid;
`check_private.py files`: exit 0, private list missing as before, no hit. The phone rows of the new test are written as forms
with `#` for digits and filled at run time (`dial`): written out, they were caught by the private-data check (the plus
forms) and by the scan itself (17 shapes on the branch at the first fix commit, all in the test file), the same kind
again, in the test's own fixtures. The short hashes of that test are split the same way. No subcommand ran against the live page or
the real systemctl; the heavy slot was not held.

**Scan of the branch, repository only** (`cv_live.py scan --repo . --base main`, no folder, no process, no page, so no
needles; the gate's full form with `--pid`, `--page` and `--text` is the tester's): `commits read: 16`, `images added or
changed on the branch: 0`, `phone or email shapes on the branch and in the texts: 0`, `hits: 0`.
