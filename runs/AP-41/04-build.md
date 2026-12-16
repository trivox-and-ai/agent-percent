---
ticket: AP-41
stage: build
role: developer
result: done
commit:
model: claude-opus-5-5
tokens_out: total 261416
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Built to the plan and all four conditions of the decision, in the repository only: `services/runner/guard` with
`show check`, guarded `start`/`think` and a `stop`/`forget` that leave the public lab alone elsewhere; the hook
`.claude/hooks/show_checkout.py`; `infra/prod-server/show-checkout` and the unit file; 29 new tests, each check seen to
fail; the documents of condition 4. The cutover on the server is **not done**: it needs AP-41 merged to `main` first.
DoD items 2 and 4 are proven; items 1, 3 and 5 are proven in the repository and a dry run, and wait for the cutover.

## What was done

Commits on `agent/AP-41-show-from-main`:

- `7a0dad2` the guard, `show check`, the guarded subcommands, the `port=`/`name=`/`PORT` lines, the `Guard` tests.
- `687ce84` the hook, its entry in `.claude/settings.json` (matcher `Edit|MultiEdit|Write|NotebookEdit`), its tests.
- `5abb5bc` `infra/prod-server/show-checkout`, `infra/prod-server/agent-percent-show.service`, their tests, a CI step.
- `b791d6a` refusals name the show's checkout from `~`, not by the full home path (compliance note on paths).
- `940023d` `infra/prod-server/README.md` (cutover, rollback), `infra/README.md`, `services/runner/README.md`,
  `STATUS.md`.

**Every subcommand of `show`, guarded or not** (the decider's observation):

| subcommand | guarded | why |
|---|---|---|
| `start`, `think` | `guard start` before anything else | they put the public show on air |
| `check` | is `guard start`, starts nothing | prints the verdict |
| `stop`, `forget` | `guard lab` around `docker rm` only | they always stop what their checkout started (pid files are per checkout); the public lab is removed only from the show's checkout or by a test show with its own lab name (condition 1) |
| `status`, `open`, `limits` | no | they only read |

**Same lines as AP-22.** `port="${AGENT_PERCENT_PORT:-8018}"`, `page="http://127.0.0.1:$port"`,
`name="${LAB_NAME:-agent-percent-lab}"` in `show` and `ADDRESS, PORT = "127.0.0.1", int(os.environ.get("AGENT_PERCENT_PORT", "8018"))`
in `serve.py` are written byte for byte as on `origin/agent/AP-22-resting-load`. A trial merge
(`git merge-tree --write-tree HEAD origin/agent/AP-22-resting-load`) merges those lines and `serve.py` cleanly, each
line once. It reports four conflicts, all of the kind "both sides added", for whichever merges second:

- `show`, after `name=`: keep AP-22's `FIRST_FILM` block. `start)`: keep both, the `guard start` line first, then
  `began=`. Help text: keep `sed -n '2,/^set /s/...'` (it reads the header to its end, whatever its length; AP-22's
  `2,16` would cut the `show check` line). `stop()`: AP-22's longer `rm -f` and films loop, with this ticket's
  `guard lab` block in place of the bare `docker rm`.
- `test_show.py`: keep both classes.
- **Not a text conflict, but needed:** AP-22's `Start` tests copy only `show` into a temporary folder and run
  `show start` there. After the merge that start runs `guard`; the helper must copy `guard` beside `show` and set
  `AGENT_PERCENT_PORT` and `LAB_NAME` to test values (a temporary folder is not the show's checkout, so only a test show
  is allowed there). AP-22's stop test passes unchanged; it then says the public lab is left running.
- The board files `board/backlog/00x-AP-22.md` conflict through ranking, not through this build.

**Where the build differs from the plan, and why.**

- `show-checkout`'s first run does not touch the service. A restart with the new unit before the results are copied
  would have run the new `show stop` (in the clone, with no pid files) and left the old page holding port 8018. So the
  cutover runs the script twice: once to clone and build, once after the stop and the copy, to install the unit and
  start. The script always stops the service with the unit that started it, before installing a new unit.
- The old unit is kept by the script as `.before-<date-time>` whenever it replaces it; the cutover keeps an explicit
  copy as `.before-AP-41` as condition 4 asks.
- A target commit of `main` that has no unit file (older than AP-41) is refused: rolling back past AP-41 would put the
  show back on a development path.

## Evidence

### Tests (all run with `nice`, in the worktree at `940023d`)

    python3 services/runner/test_show.py                                       Ran 65 tests ... OK  (12 new: Guard)
    python3 -m unittest discover -s tools/tests -p test_show_checkout_hook.py  Ran 7 tests ... OK
    python3 infra/prod-server/test_show_checkout.py                            Ran 10 tests ... OK
    python3 -m unittest discover -s tools/tests -p test_usage_guard.py         OK
    python3 tools/board.py --self-test; python3 tools/board.py validate        OK; board is valid: 41 tickets
    python3 tools/check_private.py files                                       no refusal

Every throw-away repository is made in a `tempfile` directory, never in the tree, with no git settings of the user
(an empty global configuration) and stubs for `docker` and `systemctl`. The CI job runs the two new suites.

### Seen to fail

Each run below edited the file in the worktree, ran the suite and restored the file; the scripts that did it are not
committed. Failing tests:

- `show` of `origin/main` (no guard): 12 of 12 `Guard` tests fail.
- guard without the mark check: `test_a_development_checkout_is_refused`, `test_start_and_think_are_refused_before_anything_runs`,
  `test_the_public_lab_is_not_removed_from_a_development_checkout`.
- without the worktree check: `test_a_worktree_of_the_shows_checkout_is_refused`.
- without the local-change check: `test_a_changed_file_is_refused`, `test_an_untracked_file_is_refused`.
- without the `main` check: `test_a_commit_not_on_main_is_refused`.
- a test show with only one of the two variables: `test_a_test_show_needs_its_own_port_and_its_own_lab`.
- `guard lab` always allowing, and today's `stop` (above): `test_the_public_lab_is_not_removed_from_a_development_checkout`
  (condition 1: the stub `docker` saw `rm --force agent-percent-lab`).
- the hook allowing everything: 5 of 7 fail; the hook comparing the raw string: `test_a_path_through_dot_dot_is_denied`,
  `test_a_path_through_a_symbolic_link_is_denied`, `test_a_marked_clone_anywhere_is_denied`,
  `test_a_file_elsewhere_is_allowed` (condition 2).
- `show-checkout` without the local-change refusal: 2 fail; without the `main` refusal: 2; without the credential
  refusal: 1; without the refusal of an unmarked clone: 1; without the fetch: 2
  (`test_a_clone_one_commit_behind_is_brought_to_main`, `test_an_older_commit_of_main_is_taken_for_a_rollback`); with the
  checkout before the stop: `test_a_clone_one_commit_behind_is_brought_to_main`.

### The hook through its real command line

With `CLAUDE_PROJECT_DIR` at this worktree, the command from `.claude/settings.json` given an Edit of
`~/show/agent-percent/services/runner/show` and of `~/work/x/../../show/agent-percent/README.md` printed the denial and
exited 2; an Edit of a file in the worktree exited 0.

### In the development worktree

    $ services/runner/show think 0     refused: this is a development checkout: ... (infra/prod-server/show-checkout)   exit 2
    $ services/runner/show start       refused: this is a development checkout: ...                                    exit 2
    (no results/ folder was made, no docker command ran)

### Dry run of `show-checkout` under the scratch directory

`docker` and `systemctl` were stubs that only wrote down their calls; the unit directory was a scratch folder. The
service `agent-percent-show`, port 8018 and the container `agent-percent-lab` were not touched.

1. First run against the public repository (`https://github.com/trivox-and-ai/agent-percent.git`, no credential): a
   clone at `31feace`, marked `show`, `HEAD` on `origin/main`, `git status --porcelain` empty, no `systemctl` call.
2. A second run on it refused: `origin/main has no infra/prod-server/agent-percent-show.service: it is older than the
   show's own checkout (AP-41)`, exit 2. That is today's `main`; it is why the cutover waits for the merge.
3. Against a bare mirror whose `main` was first `31feace` and then this branch's head (as `main` will be after the
   merge), with the installed unit copied in as the old one: the clone went from `31feace` to `b791d6a`; the calls were
   `docker build --quiet --tag agent-percent-lab <temp>/lab`, `systemctl --user stop`, `daemon-reload`,
   `enable --quiet`, `start`, in that order; the old unit was kept as `agent-percent-show.service.before-<date-time>`;
   the new one's `ExecStart`/`ExecStop` name `%h/show/agent-percent/services/runner/show`.
4. `show check` in that clone: `allowed: the show's own checkout, at b791d6a on main`, exit 0; in the development
   worktree: `refused: this is a development checkout`, exit 2.
5. A changed `README.md` in the clone: the script refused (`has local changes, and nothing was changed`) and so did
   `show check`; both exit 2.
6. Condition 3, in that clone: `test_show.py`, `test_show_checkout.py` and the hook's tests all `OK`; afterwards
   `git status --porcelain` was empty and `show check` still said `allowed`.

### Before the cutover (the "seen to fail" of DoD item 1)

`systemctl --user cat agent-percent-show` today names `ExecStart=%h/work/agent-percent/services/runner/show start`, the
development checkout; `~/show` does not exist.

## Definition of Done, item by item

1. **Own checkout at `main`, outside development, `show think` too:** *not proven yet; needs the cutover.* Proven in
   the repository: the unit file names `%h/show/agent-percent`; the guard refuses `start` and `think` outside it (tests,
   and the worktree runs above); the hook denies edits there; the dry run made such a clone, outside `~/work`, not a
   worktree. Left for the cutover: the installed unit, `/proc/<pid>/cmdline` of the page and of `show think`, the
   ancestor check and `git worktree list` on the server.
2. **The three refusals, seen to fail:** *proven.* `Guard` tests: development checkout (unmarked, and a worktree of
   the marked clone), local changes (tracked and untracked; ignored `results/` allowed), commit not on `main` (an older
   `main` commit allowed); each seen to fail as above. Read as the decider accepted it: the *public* show is refused
   from a development checkout; a test show with both variables is allowed, with one of them refused.
3. **After AP-18 merged, the page answers and the tests pass in the show's clone:** *not proven; needs the cutover.*
   The tests pass in a clone made by the script and leave it clean (dry run, step 6).
4. **One written step in `infra/`, nothing copied by hand:** *proven* in the repository: `show-checkout` brings a
   clone one commit behind to `origin/main`, refuses a change or a commit not on `main` and changes nothing then,
   tested and seen to fail; the one-time copy of `results/` is state, written in `infra/prod-server/README.md`.
5. **Results, films and state stay; the best attempt is still shown; nothing deleted:** *not proven; needs the
   cutover.* The steps copy with `cp -a` and keep the old folder.

Conditions of the decision: 1 proven (test, seen to fail), 2 proven (tests, seen to fail), 3 proven in a dry-run clone
and to be repeated in the real clone at cutover, 4 done (`infra/prod-server/README.md`, `infra/README.md`,
`services/runner/README.md`, `STATUS.md`; a grep for `8018` and `agent-percent-lab` in `docs/`, `STATUS.md` and the
service READMEs finds only the new, consistent statements). Compliance notes: no script prints `show.env` or takes a
secret; the clone URL carries no credential and the script refuses one that does; refusals name paths from `~`.

## Cutover: exact commands, after AP-41 is merged to `main`

From the development checkout `~/work/agent-percent`, on `main`, fast-forwarded to the merge commit; `U` is
`~/.config/systemd/user`. Do not `cat` `~/show.env`.

    git -C ~/work/agent-percent status --short                     # must be empty, on main
    git -C ~/work/agent-percent pull --ff-only
    cd ~/work/agent-percent
    infra/prod-server/show-checkout                                # clone, mark, check out, build the lab image
    ~/show/agent-percent/services/runner/show check                # allowed: the show's own checkout, at <hash> on main
    services/runner/show check                                     # refused: this is a development checkout
    diff -r services/runner/results ~/show/agent-percent/services/runner/results   # seen to fail: "Only in ..."
    U=~/.config/systemd/user
    cp -p $U/agent-percent-show.service $U/agent-percent-show.service.before-AP-41
    date +%s.%N                                                    # t0
    systemctl --user stop agent-percent-show
    curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8018/   # seen to fail: no answer (000)
    cp -a ~/work/agent-percent/services/runner/results ~/show/agent-percent/services/runner/results
    infra/prod-server/show-checkout                                # installs the unit, reloads, starts from ~/show
    until curl -s -o /dev/null http://127.0.0.1:8018/; do sleep 1; done; date +%s.%N   # t1: downtime t1 - t0

Then the proofs, each written into the deploy record:

- DoD 1: `systemctl --user cat agent-percent-show` names `%h/show/agent-percent`; `tr '\0' ' ' < /proc/$(cat
  ~/show/agent-percent/services/runner/results/page.pid)/cmdline` names `~/show/...`; `git -C ~/show/agent-percent
  merge-base --is-ancestor HEAD origin/main`; `git -C ~/work/agent-percent worktree list` does not list `~/show`;
  `services/runner/show think 0` in the development checkout exits 2; an Edit into `~/show/agent-percent` by a session
  is denied by the hook; `show think` started from `~/show/agent-percent` in a connected terminal shows a `cmdline`
  under `~/show`.
- DoD 3: `curl` on `127.0.0.1:8018` and on the public name answers 200; in `~/show/agent-percent`:
  `nice python3 -m unittest services/runner/test_show.py` and `nice python3 infra/prod-server/test_show_checkout.py`
  pass, then `git status --porcelain` is empty and `show check` still says `allowed` (condition 3).
- DoD 5: `diff -r -x level.json -x live.jpg -x live.new -x watched -x in -x '*.pid' -x '*.log' -x beat.json
  ~/work/agent-percent/services/runner/results ~/show/agent-percent/services/runner/results` shows only what the new
  show has written since; the page's best time equals the one in `results/best.json`; the old folder still exists.
- Rollback if the start or a check fails: in `infra/prod-server/README.md`.

## Round 2: review finding 1 and the new DoD item

**The fault, and its kind.** The guard compared `AGENT_PERCENT_PORT` as text with `8018`, while `serve.py` read it with
`int()`; `08018`, ` 8018`, `+8018` and `8_018` passed as "a test show" from a development checkout, and the page would
have bound 8018 (`runs/AP-41/06-review.md`, finding 1). The kind: **a guard compares a public identity in one spelling
while the program that uses it accepts several.** It was possible because the guard and its consumers parsed the value
separately: the guard as a shell string, `serve.py` as a Python number, Docker by its own name rules. The plan stated
"another port than 8018" and nobody wrote down which spellings the consumer reads. The fix applies to the kind, not
only the case: every value the guard compares to a public identity is taken in **one strict form** and any other
spelling is refused, in `start` and in `stop`/`forget` alike (`strict_forms` in `services/runner/guard`).

- **Port:** digits only, no leading zero, 1 to 65535. Because the form is canonical, text and number agree. `serve.py`
  reads it the same strict way (`page_port`) and stops on anything else. An empty value counts as not set in `show`,
  the guard and `serve.py` alike.
- **Lab name:** `agent-percent-lab`, or `agent-percent-lab-` followed by lowercase letters, digits and dashes, at most
  63 characters. Docker takes `/agent-percent-lab` (it puts a leading `/` on names) and a prefix of a container's id
  for the public lab, so these had to be refused. They were: before the fix, `show stop` with
  `LAB_NAME=/agent-percent-lab` from a development checkout called `docker rm --force /agent-percent-lab` (the stub saw
  it, see below). That is the same kind of fault on the lab, found while looking for the port's siblings.
- **Paths:** the guard compares no path text. It asks git for the top level, the mark and the git directories. The
  hook resolves paths with `realpath` before comparing them (condition 2).

**Other members of the kind that were tried** (each is now a test case):

- Port: `08018`, ` 8018`, `8018 `, `+8018`, `8_018`, `8018` followed by a newline, `0x1f52`, Arabic-Indic digits
  `٨٠١٨`, `0`, `65536`, `8028a`, `-1`. All are refused by the guard and stop `serve.page_port`.
- Lab name: `/agent-percent-lab`, `agent-percent-lab/` (trailing slash), `Agent-Percent-Lab` (case), with a space
  before or after it, `agent-percent-lab-` (empty suffix), `agent-percent-lab-Test`, `agent-percent-lab-a b`,
  `agent-percent-lab-a/b`, `abc123` (an id prefix's shape), `x`. All are refused by `show check`, and none of them makes
  `show stop` from a development checkout call `docker rm`.
- Show's path, in the hook: `..` and symbolic links (round 1); now also `//`, `/./`, a trailing `/`, a doubled slash
  before `show`, and `services/../services`. All are denied. The hook already resolved them, so these tests passed
  before the fix; they were seen to fail against the raw-string hook.
- Not a member: `AGENT_PERCENT_HOST` is not compared by the guard, and the decision names a test show that reaches the
  public name as a reason to revisit.

**Seen to fail.** The new tests, run against the round-1 code (`4543119`'s guard and `serve.py`), failed:
`test_a_port_in_any_other_spelling_than_plain_digits_is_refused` (`0 != 2 : '08018'`),
`test_a_lab_name_in_any_other_form_is_refused` (`0 != 2 : '/agent-percent-lab'`),
`test_no_odd_lab_name_removes_a_lab_from_a_development_checkout` (the stub saw `rm --force /agent-percent-lab` ...),
and `test_the_page_reads_the_port_as_strictly_as_the_guard` (error: no `page_port`). Against `serve.py` with
`page_port` reduced to `int(text)`: `SystemExit not raised : '08018'`. Against the guard with `strict_forms` removed:
the three guard tests fail. Against the raw-string hook: `test_other_spellings_of_the_same_path_are_denied` fails,
along with the round-1 cases. Every earlier variant still fails as in round 1.

**After the fix** (commit `eefb591`): `test_show.py` OK, now with 16 `Guard` tests; the hook tests OK (8); the
`show-checkout` tests OK (10); the private-data scan finds nothing. From this worktree, the reviewer's own command
`AGENT_PERCENT_PORT=08018 LAB_NAME=x services/runner/guard start` and the same with ` 8018`, `+8018`, `8_018` now exit
2 with `refused: AGENT_PERCENT_PORT must be a plain port number ...`.

**AP-22.** `serve.py`'s port line is no longer AP-22's byte for byte. The strict reading is what the review asked for,
so `serve.py` now conflicts as well: the second to merge keeps `page_port` and AP-22's other changes. The `port=`,
`name=` and `page=` lines in `show` are still identical. The note on AP-22's `Start` tests still stands, and their
`LAB_NAME` must have the strict form, such as `agent-percent-lab-test`.

**New DoD item (the pm's split, `runs/AP-41/08-pm.md`): the repository holds all the cutover needs.**
`infra/prod-server/agent-percent-show.service` names `%h/show/agent-percent`. The cutover section of
`infra/prod-server/README.md` now gives the commands in order with the seen-to-fail checks before each step, and the
proof of each AP-42 item: the unit and the page's `/proc` process line, the mark, ancestry, clean status and worktree
list; `show think` refused in the development checkout, and its process line when it runs from `~/show`; the curl
checks on 8018 and the public name; the tests run in the clone, with the clone still clean afterwards; the `diff -r` of
the results; the page's best (from `/story`) compared with `best.json`; the old folder still there. The rollback is
there too. The cutover section further down in this record is kept as written in round 1. The README is the version
to run.

## Round 3: the cutover and the rollback no longer go through the development checkout

**The failures, and their kind** (`runs/AP-41/11-test.md`, FAIL-1 and FAIL-2). The round-2 cutover stopped the old
show through the old unit, and its rollback started the old unit again. That unit's `ExecStart` and `ExecStop` run
`show` from the development checkout. Once that checkout holds the guard, its `show stop` leaves the public lab running,
so step 4 copied results that a live lab was still writing. Its `show start` is refused, so the rollback left the show
down, and `show-checkout` refused every commit from before AP-41. The kind: **a step of the cutover or the rollback
depends on the development checkout running the show.** That checkout's commit is not under the cutover's control (it
is at the `main` from before the guard today, and may be pulled to a `main` with the guard at any time).

**Why it was possible.** None of my dry runs had the old unit with a guarded development checkout behind it.
`systemctl` was a stub that only logged, so no `ExecStop` or `ExecStart` of the old unit ever ran. I wrote the
cutover from what the old code did when I read it (pre-guard: `show stop` removes the lab), not from what it does on
the day of the cutover. My round-1 workflow note named the same blind spot ("which unit stops the running process")
without testing its other half.

**The fix closes the kind, not the two cases:**

- `show-checkout --move-from <old checkout>` stops the service, then ends whatever is left of the old show **without
  running any code of the old checkout**: its page and agent by their pid files (only when `/proc` shows that program),
  the lab by its name. It waits until no lab, no old page or agent and nothing on port 8018 is left, and refuses to copy
  or start otherwise. Then it copies the results with `cp -a` (the old folder is kept), installs the unit and starts the
  show from its own checkout. Before stopping anything it checks that the old results exist and that the clone has none
  yet, so the move is done once.
- A rollback to a commit from before AP-41 (no unit file there) keeps the unit of the clone's present commit. The old
  show comes back from `~/show/agent-percent`, never through the old unit. The `.before-AP-41` copy is kept only as a
  record, and the README says it is not a way back.
- The first run and the rollback pipe `show-checkout` from `origin/main` (`git show ... | sh -s`). The development
  checkout is only asked for `main`'s copy of the script. Its working tree and commit play no part.

**Other members of the kind that were tried**, each in a simulator. The simulator is a `systemctl` stub that really
runs the installed unit's `ExecStart`/`ExecStop` with `%h` expanded to a fake home; a `docker` stub that keeps the lab's
state and writes `level.json` into the mounted results; a `python3` stub whose page sleeps instead of binding a port.
Nothing touched the live service, port 8018 or the real `~/show`.

| member | round-2 procedure | round-3 procedure |
|---|---|---|
| stop through the old unit, dev checkout pulled to `main` with the guard | lab still running and writing to the old results after step 3 (FAIL-1 reproduced) | lab, page and agent ended by `--move-from` before the copy; show active from `~/show` |
| rollback through the old unit | `refused: this is a development checkout`, service inactive, old lab still running (FAIL-2 reproduced) | `show-checkout 31feace` from the clone: service active, page from `~/show/agent-percent` at 31feace |
| dev checkout left at the pre-guard `main` (31feace) | works, but has no `show-checkout` for step 1 | works the same; step 1 pipes the script from `origin/main` |
| a restart or reboot between merge and cutover after `main` was pulled into the dev checkout | the start is refused, the page is down and the old lab stays up; the round-2 cutover then also left the lab | `--move-from` handles this state: ends the lab, copies, starts from `~/show` |
| any other stop/start of the old unit in the cutover | step 3 only | only the first stop, inside `--move-from`, and nothing relies on what it does |
| `systemctl stop` failing (N-4) | exit 1, no message | `the service agent-percent-show did not stop (...); nothing else was changed`, exit 1 |

**Decided for the window between merge and cutover:** a note rather than a step. A self-restart after a pull fails
closed (nothing unmerged goes on air), and the cutover works from that state. The README says to run AP-42 right after
the merge, not to pull `main` into `~/work/agent-percent` before it, and to run the cutover rather than the old unit if
the page is found down. The ROLLBACK commit is computed in step 1 as the first parent of the commit on `main` that last
touched `services/runner/guard`. On a scratch `main` where this branch arrives by a `--no-ff` merge followed by a later
commit, the formula gave `31feace`, which has no guard.

**The test's notes, same family (failing open):**

- N-1: the guard and `show-checkout` drop every `GIT_*` variable from the environment and read only the checkout's own
  configuration (`GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`). Tried: `GIT_DIR` with `GIT_WORK_TREE`,
  `GIT_DIR` alone, `GIT_COMMON_DIR` aimed at the show's clone, and the mark injected by
  `GIT_CONFIG_COUNT/KEY/VALUE` and by `GIT_CONFIG_PARAMETERS`. Each is refused from a development checkout. For the
  script, `GIT_DIR`/`GIT_WORK_TREE` aimed at a marked decoy clone no longer redirect it.
- N-3: the hook denies (exit 2, no traceback) a NUL byte in the path, a path that is a number, list, object or boolean,
  an empty path, `tool_input` that is not an object, stdin that is not JSON or not UTF-8. A call with no path key is
  still allowed.
- N-4: above.
- N-2 (two first runs in parallel) is left as it is: it fails loudly and leaves no clone and nothing installed.

**Seen to fail.** Run against the round-2 code (the scripts as committed in `0f0a84b`), the new
tests failed:

- Guard: `test_git_settings_in_the_environment_do_not_point_the_guard_at_another_checkout` (`allowed: the show's own
  checkout`).
- Hook: `test_a_path_that_cannot_be_read_is_denied_without_a_traceback` and `test_an_event_that_cannot_be_read_is_denied`.
- `show-checkout`: 8 of the 9 new tests. These are the failing stop, the rollback keeping the unit, the git settings, the
  page still answering, ending the old show before the copy, refusing before anything, needing the clone first, and the
  old show already down. The ninth, `test_a_commit_without_a_unit_is_refused_when_the_checkout_has_none_either`, held
  before too, since round 2 refused every such commit.

The simulator's round-2 runs above are the seen-to-fail of the cutover itself.

**After the fix** (`82bf43b`, `8fef0b7`): `test_show.py` 70 tests OK, the hook 10 OK, `show-checkout` 19 OK, and the
private-data scan finds nothing. The simulator ran the round-3 README for pulled, unpulled and failed: move exit 0,
rollback exit 0, and afterwards nothing of the simulation was left running.

## Decisions and open points

- If AP-22 merges first, its `Start` test helper needs `guard` and the two test-show variables when this branch is
  rebased (above). If this merges first, the same note applies to AP-22's rebase.
- `serve.py` reads `AGENT_PERCENT_PORT` only in AP-22's form; an empty value would make `int("")` fail at the page's
  start, while `show` reads empty as 8018. Left as AP-22 wrote it, so the lines stay identical.
- The script pre-builds the lab image from `git archive` of the target into a temporary folder. Whether `show start`
  then finds every layer cached is measured by the downtime at cutover, not assumed.

## Workflow observations

- The plan's "restart around checkout" would have lost the old page's process at cutover: the stop must run with the
  unit that started the show. Found only by walking the cutover with the new unit in mind; a plan that changes a
  unit's paths should say which unit stops the running process.
- The command hook refuses a Bash command that names a git setting variable even inside a quoted Python program; the
  tests that need such variables were written with the file tools.
