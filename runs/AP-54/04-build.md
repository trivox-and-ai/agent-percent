---
ticket: AP-54
stage: build
role: developer
result: in-progress
commit:
model: opus
tokens_out: total
started: 2026-12-17
ended:
---

## Summary

The light half of the build is done; **step 2 waits for the heavy slot.** The CV folder is filled and `cv.py check`
says both files are good (9 sections, 14 entries). The check scripts the decision asks for are committed in
`infra/prod-server/cv_live.py`, with `infra/prod-server/test_cv_live.py`, which breaks every check once on made-up data
(27 tests). The README says where the setting lives (condition 3). Nothing live was touched: no drop-in written, no
`daemon-reload`, no restart. Built under the fourteen conditions of `03-plan-decision.md`, which win over the plan.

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

## Step 2: waits for the heavy slot

Not run in this session: the coordinator said this agent does not hold the heavy slot (another ticket's build has it).
When it does, in order: the no-broadcast count again (must be `0`, condition 4);
`python3 infra/prod-server/cv_live.py dropin "$SCRATCH/cv-where"` (`written`);
`python3 infra/prod-server/cv_live.py restart` (`restarted`; on `busy` or `updating`, wait and retry);
`~/show/agent-percent/infra/prod-server/deploy health` (four `pass`). Then step 3: `cv_live.py page` (`ready True 9 14`),
`cv_live.py check` (the same counts and `picture: same (200)`), `cv_live.py elsewhere` (`0 0 0`), the leak scan again,
`infra/prod-server/public-check` (`200`). If health or `page` fails, `undrop` and `restart` again and see `none`
(condition 6). Then `cv-where` is removed, and this record is completed.
