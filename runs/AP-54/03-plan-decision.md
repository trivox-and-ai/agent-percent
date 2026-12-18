---
ticket: AP-54
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 29aeeee96ab96d11c107c35f7596f71d0509a64c
model: opus
tokens_out: total 96400
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Approved, with fourteen conditions. The plan's fill (step 1), its counts-only checks and its seen-to-fail table stand.
Two parts change:

1. **The setting goes into the page's own unit, not into `~/show.env`** (ruling 1). `~/show.env` is loaded by every
   development shell and by the show's unit, so it would hand the CV folder to every page server, test and screenshot an
   agent starts, and to the live show's own process. A drop-in of `agent-percent-page.service` reaches the page and
   nothing else. A check then shows that the setting is in no other place.
2. **The check scripts are committed, not deleted** (ruling 4). The plan keeps them in the scratchpad and removes them
   in step 3.6, so no tester could repeat a check. They hold no value, so they can live in the repository with tests on
   made-up data.

Step 2 is heavy and safe beside the deploy timer, given the lock conditions (ruling 2). The leak scan needs three more
inputs and a source of needles a tester can reach (ruling 3). The record rules are in ruling 5.

## The proposal

`runs/AP-54/01-plan.md` at 29aeeee. It has five steps. (1) Fill a new private folder with `cv.json` and `email.txt`
using the file tools, and check it with `cv.py check`. (2) Put `AGENT_PERCENT_CV` into `~/show.env`, run
`deploy install`, restart the page under the deploy's lock, and run `deploy health`. (3) Check `/cv/text`, run
`cv.py check` on the page's own folder, compare the picture, and run a leak scan. (4) Write a counts-only record.
(5) Break seven checks once each on made-up data. It names three open choices: where the setting lives, whether step 2
is heavy, and whether the folder is a new one.

I read `CLAUDE.md`, `RULES.md` (§1, §4, §6), `docs/workflow.md`, the three CV decisions of 2026-12-15,
`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`, condition 10 of `runs/AP-33/03-plan-decision.md`,
`infra/prod-server/README.md` (settings, deploy, install), the page's and the show's unit files, `deploy`'s `lock()`,
`restart()`, `install()` and `install_units()`, the setting's use in `cv.py`, `serve.py` and `test_show.py`, and the
four hooks with their settings. I did not open, list or name the private CV folder or the specification's folder. I read
no environment file and did not touch the live show.

## Rulings

### 1. Where the setting lives: the page's unit drop-in, and a check that it is nowhere else

**Options weighed.**

- **(a) `~/show.env`, as planned.** It matches the README and the ticket's wording. But `.bashrc` loads that file, so
  the folder's path is in every shell of this user: every agent, every subagent and every tester. A page server started
  for a screenshot of some other ticket would show the real CV. A test that forgets to clear the setting would read it,
  and an assertion diff would print it. A screenshot committed as evidence, or a terminal on the stream, would then carry
  the CV out. A debugging `env` would print the folder's path. `agent-percent-show.service` also reads `~/show.env`
  (`EnvironmentFile=%h/show.env`), so the live show's own process, and anything it starts, would hold the path. The
  plan's own mitigations are a README sentence and one test row. Both depend on every later agent remembering, and the
  sentence is a rule that a reader has to follow, not a wall.
- **(b) A drop-in only for the page's unit,**
  `~/.config/systemd/user/agent-percent-page.service.d/cv.conf`, with one `Environment=AGENT_PERCENT_CV=…` line. Only
  the page process gets the setting. `deploy install` and `install_units()` write the unit files themselves and leave a
  drop-in folder alone. The deploy restarts the page through the unit, so every later deploy keeps the setting. It
  departs from the README's sentence "One optional setting there is for the CV screen", which the build changes (see
  condition 3). It needs a `daemon-reload` before the restart. `deploy install` is no longer needed, because
  `~/show.env` does not change.
- **(c) A check that refuses the setting outside the service** (code in `cv.py` that reads the folder only under the
  page's socket activation). It would protect against a stray setting, but it is new code against AP-33's merged tests,
  and with (b) the setting is not stray. It is not needed now.

**Decided: (b), together with a counting check that the setting is nowhere else** (conditions 1 to 4). (a) leaks by
default and protects only when everyone remembers. (b) keeps the path out of every place it is not needed, at the cost
of one sentence in the README. The ticket's text says "the page's settings", which (b) also is. The "refuse" half of
(c) becomes a check, not code. The setting must not be in `~/show.env`, in the development shell or in the show
process's environment, and the check reads each place as a count, 0 or 1, never a value. If the setting is ever wanted
somewhere else, that is a new decision.

### 2. Step 2: heavy, and safe beside the deploy timer under the lock conditions

**Heavy.** The heavy list in `docs/decisions/2026-12-16-one-heavy-build-light-beside.md` names "deploys". Restarting
the live page is what the deploy's *page* group does, and it changes what viewers get. The load is small, but the slot
also keeps two live changes apart: a heavy job running beside it could be a test show, a deploy or a browser on the same
page. Holding the slot for about a minute costs little. Steps 1, 3, 4 and 5 are light.

**Safe beside the timer.** `deploy` takes its lock with `fcntl.flock(LOCK_EX | LOCK_NB)` on the state folder's `lock`
file. `flock(1)` uses the same system call, so the two exclude each other. While the restart holds the lock, a timer run
says "busy" and ends, and the next poll five minutes later picks up the merge. While a deploy holds the lock,
`flock -n` fails and the restart does not run. The socket unit holds the port, so a request during the few seconds of
the restart waits and is not refused. Three gaps need closing (condition 5):

- `flock(1)` creates a missing file. A wrong lock path would then lock nothing and the restart would still run. The lock
  file must be seen to exist first, and the path must be the one the deploy itself uses: the deploy timer's unit carries
  `AGENT_PERCENT_DEPLOY_STATE`, or the default under the state home.
- With (b), `systemctl --user daemon-reload` must run before the restart, under the same lock.
- The plan has no way back. If `deploy health` does not print four `pass`, the build removes the drop-in, reloads and
  restarts under the lock again, and the page shows its placeholder.

### 3. The leak scan: what it sees, and what it must add

The plan's scan covers tracked files, `runs/AP-54/`, the branch's commit messages and diffs, and the command texts of
the session. It prints counts and kinds, never a value. These are right. What it misses:

- **Screenshots.** A text scan cannot read a picture. No screenshot or other picture is taken in this ticket, and the
  scan counts image files (`png`, `jpg`, `jpeg`, `gif`, `webp`, `svg`, `pdf`) added or changed on the branch: it must
  be 0.
- **Untracked files and the pull request's text.** The scan also covers untracked files in the build's clone
  (`git status --porcelain`), the PR title and body file written before `gh pr create`, and the merge commit message.
  `check_private.py` alone does not cover them, because the private list it reads does not exist yet.
- **Short strings that identify the maintainer.** The 40-character rule leaves out the `name` and the `headline`, which
  are the most identifying strings in the CV. They are needles whatever their length, matched case-insensitively.
- **The names the specification's answers exclude** (projects and sites that must not appear). They are needles too,
  checked against `cv.json` in-process and against everything the scan reads. The count must be 0.
- **Phone and email shapes.** Every string on the branch's diff and commit messages that has a phone form (`cv.py`'s
  own rule) or an email form other than a no-reply or `example` address is counted. It must be 0. This part needs no
  private input, so a tester can repeat it as it is.
- **A folder name that can serve as a needle.** "A name that says nothing about its content" is right, but a short
  ordinary word would match everywhere and hide a real hit. The folder's last part carries a random token of at least
  eight characters.

The scan prints nothing but counts, kinds and repository paths. On a hit it never prints the line. It holds no value in
its own text or arguments and reads needles in-process.

### 4. Each check seen to fail, and repeatable by a tester without the builder or the private folder

The table of step 5 breaks every check once on made-up data. That meets "a check counts only once it has been seen to
fail". It needs two extra rows: one for the setting-elsewhere check of ruling 1 (planted in a made-up settings file and
in a child process's environment: count 1) and one for the scan's added inputs of ruling 3 (a made-up image file, a
made-up PR body). Row S tests the drop-in writer, with its target folder given by a variable the way
`AGENT_PERCENT_UNITS` gives the deploy its folder, never the real one.

But the plan deletes its scripts in step 3.6. A tester would then have neither the checks nor their seen-to-fail runs.
The scripts hold no value, so they are committed: the drop-in writer, the page and environment check (3.1 and 3.2), the
picture check (3.3), the elsewhere check and the leak scan. They go in one file under `tools/` or
`infra/prod-server/`, with a test file on `GOOD_CV` and `FAKE_EMAIL` that runs the seen-to-fail rows. Only
`cv-where` is removed.

**What a tester can repeat, and how.**

- The live page answers `ready True N M`. The tester reads `/cv/text` in-process and prints counts. The page is public,
  so this reads nothing private.
- `cv.py check` runs on the folder named in the page process's environment, and the picture equals the address. The
  committed tool reads both in-process and prints only `good (N sections, M entries)` and `picture: same`. That is
  the same kind of read AP-33's own `cv.py check` does. The tester never opens, lists, names or `cat`s the folder, and
  runs nothing else against it.
- The setting is nowhere else: counts 0, 0, 0.
- The leak scan. Its needles come from what a tester can reach: every string of `/cv/text` (the page is public), and
  the folder's path and last part from the page process's environment, in-process. The address is a needle only in the
  builder's run, which reads `email.txt` in-process. The tester covers the address with the email-shape count instead,
  which needs no private input.
- Every seen-to-fail row, from the committed test file, on made-up data.

### 5. What the record may contain

Allowed: counts (sections, entries, strings cut, strings left out by kind, needles, hits); verdicts and exit codes; the
lines `cv.py check` prints; the line `ready True N M`; `picture: same`; repository paths of hits; commands as written,
with `$d`, `$SCRATCH` and `$HOME` in place of values; the standard paths of the drop-in and the state lock written with
`~`; the precondition's `0`; tokens and the model.

Not allowed: any CV text, even a heading; the maintainer's name; the address or any part of it (its length, its domain,
a hash or any digest of it or of any other value); the CV folder's name or path in any form; the specification's
folder; a home path; the host name or the public host name; what the specification's answers say, the names they
exclude, or which items were left out (only how many, and of which kind); a screenshot of the real CV. A refused string
the CV needs is reported as a count and a kind, with a note for the decider (AP-33's revisit trigger), never quoted.

## Conditions

1. **The setting lives only in the page's unit.** A committed script, run by its path, reads `cv-where` and writes
   `~/.config/systemd/user/agent-percent-page.service.d/cv.conf` (folder mode 700, file mode 600) through a temporary
   file and a rename. It prints only `written` or `unchanged`, never the file. `~/show.env` is not changed, and
   `deploy install` is not run for this ticket.
2. **The setting is nowhere else** (T). A committed check prints three counts, each 0 or 1 and never a value: an
   `AGENT_PERCENT_CV=` line in `~/show.env`, read in-process and never shown; the setting in the checking shell's own
   environment; and the setting in `/proc/<MainPID>/environ` of `agent-percent-show`. All three must be 0. If the first
   is 1 from an earlier attempt, the line is removed in-process and the check runs again.
3. **The README follows the decision.** The `AGENT_PERCENT_CV` paragraph of `infra/prod-server/README.md` says that
   the setting lives in the page's drop-in, never in `~/show.env`, because that file is loaded by every shell and by the
   show, and that a page server started by hand gets no setting. Grep `AGENT_PERCENT_CV` and `show.env` across
   `STATUS.md`, `docs/`, `board/` and the service READMEs, and update every surface that says otherwise (`RULES.md`
   §7). `test_readme_commands.py` must pass with any new command in the README.
4. **Precondition, twice.** The no-broadcast count (`0`) is taken right before step 1 and again right before step 2.
   If it is not 0, nothing starts.
5. **Step 2 is heavy and runs under the deploy's lock.** It runs only when the agent was told it holds the heavy slot.
   Before the restart, the build checks that the lock file exists at the deploy's own state path, printing a word only.
   `flock -n` must not create it. `daemon-reload` and `restart agent-percent-page.service` both run while the lock is
   held, after the `results/updating` check. A held lock means wait and retry. The marker and the lock are never
   removed.
6. **A way back.** If `deploy health` does not print four `pass`, or `/cv/text` does not answer `ready`, the build
   removes the drop-in, reloads and restarts under the lock again, sees the placeholder answer (`none`), and records
   the failure as counts.
7. **The check scripts are committed** (ruling 4): the drop-in writer, the page and environment check, the picture
   check, the elsewhere check and the leak scan, in one file holding no value, with a test file on made-up data. Only
   `cv-where` is deleted from the scratchpad after step 3.
8. **The leak scan's extra inputs** (ruling 3): images added or changed on the branch (0); untracked files in the
   clone; the PR title and body file and the merge commit message, before each is sent; the `name` and the `headline` as
   needles whatever their length, case-insensitive; the specification's excluded names as needles, also checked against
   `cv.json` (0); phone and email shapes on the branch's diff and messages (0); and the folder's last part carrying a
   random token of at least eight characters.
9. **Seen to fail, two more rows**: the elsewhere check (a planted line and a planted environment: count 1) and the
   scan's new inputs (a made-up image: count 1; a made-up PR body with a made-up long CV string: 1 hit). All rows run
   from the committed test file and never touch `~/show.env`, the real unit folder, port 8018 or the real CV folder.
10. **Fill rules from AP-33's condition 10 stand unchanged.** The two files are written with the file tools straight
    into the new folder. Nothing goes into a clone. `cv.py check` is the only output read. Nothing is added beyond what
    the specification marks for the CV. A fact that a decision forbids but the specification asks for goes to an admin
    request, not into the CV.
11. **The record** follows ruling 5. One line of evidence per Definition-of-Done item, plus the seen-to-fail table and
    the commands with placeholders.
12. **(T) The tester repeats** the live checks of ruling 4: `ready True N M` equal to the record, the in-process
    `good (N sections, M entries)` and `picture: same` from the committed tool, the elsewhere counts `0 0 0`, the scan
    with page-sourced needles and the shape counts, and every seen-to-fail row from the test file. The tester never
    opens, lists, names or prints the CV folder or the specification's folder, and takes no screenshot of the real CV.
13. **(T) The tester checks the record and the branch against ruling 5.** That means no value, no folder name, no home
    path, no host name, no digest of a value and no image, and `STATUS.md` still naming the private list as open.
14. **If the permission check refuses** writing the drop-in or restarting the page, the build files the request below
    and sets `blocked_by` on the ticket. It does not try another way.

**What would make this decision be revisited:** a deploy that drops or overrides the drop-in (then the setting moves into
a file the deploy renders, by a new decision); a need for the setting in another process; or the private list coming to
exist, after which `check_private.py` takes over the address and the name and condition 8's builder-only needle can go.

## What I would want the compliance look to have checked

- That nothing in the plan or this decision names the CV folder, the specification's folder, a home path, the host name
  or the public host name, or quotes the specification's answers.
- That the setting's place keeps the folder's path out of every shell and out of the show process (ruling 1). The
  plan's `~/show.env` placement fails this. The drop-in passes.
- That the leak scan's inputs cover pictures, untracked files and the PR text, and that its output can hold no value
  (ruling 3).
- That the CV takes only what the specification marks for the CV, with no phone, no pictures and nothing the answers
  exclude, and that a conflict goes to an admin request.
- That the session's tool calls showing content (the Write calls of step 1) happen only when the no-broadcast count is
  0, since the maintainer allowed the content in session history but not on the stream.
- That the committed scripts and tests hold made-up values only, and the records nothing beyond ruling 5.

## Requests for the maintainer (text for the coordinator to file only if condition 14 triggers)

File as `admin/requests/2026-12-17-cv-page-setting.md`, kind `server`, raised by the decider for AP-54, blocking AP-54:

> **What is needed:** create the folder `~/.config/systemd/user/agent-percent-page.service.d/` (mode 700) and in it a
> file `cv.conf` (mode 600) with two lines, `[Service]` and `Environment=AGENT_PERCENT_CV=<the CV folder>`. Then run
> `systemctl --user daemon-reload` and `systemctl --user restart agent-percent-page.service` while no deploy runs.
> Do not put the line into `~/show.env`.
>
> **Why:** AP-54 filled the CV folder, and `cv.py check` says both files are good. The live page learns the folder
> only from this setting. A drop-in gives it to the page alone. `~/show.env` would give it to every shell and to the
> show (`runs/AP-54/03-plan-decision.md`, ruling 1).
>
> **Where the value is:** the session that filled the folder gives it in the admin dialogue, never in this repository.
>
> **Cost:** two minutes of the maintainer's time; no money.
>
> **Cheapest alternative:** the CV screen keeps its placeholder until this is done.
>
> **Check:** `/cv/text` answers `ready`; the ticket's record gives counts only.

Separately, and not blocking AP-54: the private list (`admin/requests/2026-12-14-private-list.md`) is still open. Once
it exists with the maintainer's name and email address in it, `check_private.py` catches them anywhere in the
repository and its history, and condition 8's builder-only address needle becomes a second line of defence.

## Workflow observations

The plan named its own riskiest choice and its alternative, which made ruling 1 quick. It missed that `~/show.env` also
feeds the show's unit, and that deleting the check scripts leaves nothing for a tester to repeat. A plan whose checks
read private data should say how a tester repeats them before it is proposed.
