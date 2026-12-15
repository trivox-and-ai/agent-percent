---
ticket: AP-41
stage: plan
role: developer
result: done
commit:
model: claude-opus-5-5
tokens_in:
tokens_out: total 74241
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The show gets a clone of its own, `~/show/agent-percent`, detached at a commit of `main` and marked as the show's,
outside `~/work` where every development checkout and worktree lives. `show start` and `show think` refuse to put the
public show on air from anything else, and one script in `infra/prod-server/` creates that clone, brings it to a newer
`main` and installs the user service. The results are copied, not moved, so nothing is lost and the old ones stay.

## What will be built

**Where the show lives, and who writes there.** `~/show/agent-percent`: a plain clone (not a worktree) of the public
repository over HTTPS, with no credential, so nothing can be pushed from it. Its local git configuration carries the
mark `agent-percent.checkout=show`, which no development checkout has. Only two things write there: the infra script
(clone, fetch, checkout) and the running show (its gitignored `services/runner/results/`). No development session
works in it: a new hook, `.claude/hooks/show_checkout.py` (PreToolUse on Edit, Write and NotebookEdit), refuses a file
change under that path, so a session started from this repository cannot edit the show by accident.

**The guard: `services/runner/guard`**, a new small script, called by `show start` and `show think` before anything
else, and by a new `show check`, which only prints the verdict (exit 0 or 2). `stop` and `status` are not guarded, so
the show can always be stopped.

- *Allows* the public show (page port 8018, lab container `agent-percent-lab`) only when the checkout is the show's:
  marked, not a worktree, no local change (tracked or untracked; ignored files such as `results/` do not count),
  and `HEAD` is an ancestor of `origin/main` (an older commit of `main` is allowed, so that AP-24 can roll back).
- *Allows* from any checkout a test show beside it (AP-36): only when both `AGENT_PERCENT_PORT` is set to a port other
  than 8018 and `LAB_NAME` to another name than `agent-percent-lab`, so it can neither take the public page nor remove
  the public lab (`stop` removes the container by name). This needs `show` and `serve.py` to read those two variables;
  the build adds exactly the lines AP-22 already has (`port=`, `name=` in `show`; `PORT` from the environment in
  `serve.py`), so the two merge as one.
- *Refuses* in plain words, naming which of the three it is: "this is a development checkout: the public show runs
  only from the show's own checkout (infra/prod-server/show-checkout)", "the show's checkout has local changes: ...",
  "the show's checkout is on a commit that is not on main: ...".
- *Does not stop:* the same Unix user changing files in the clone with a shell command, setting the mark in a
  development checkout, or moving `origin/main` locally; files changed under a show that is already running; a commit
  of `main` that is broken. *What covers it:* a change in the clone is refused at the next start and by the infra
  script; the hook covers edits by tool; the separate operational user of ADR-002 (AP-23, which needs administrator
  rights on the server) is the real wall; a broken `main` is for review, test and AP-24's health check.

**Bringing it to a newer `main`: `infra/prod-server/show-checkout [commit]`**, the one written step until AP-24.
First run: clone, set the mark, detach at `origin/main`. Later runs: refuse local changes, `git fetch origin main`,
refuse a target not on `main`, build the lab image from the new code while the old show still runs, then
`systemctl --user restart agent-percent-show` around `git checkout --detach <target>`. It also installs the unit file
from the repository when it differs. AP-24 replaces it with the deploy command; AP-23 calls it from the setup script.
`infra/prod-server/README.md` says how to run it.

**The unit**, kept from now on as `infra/prod-server/agent-percent-show.service`: the same as today except
`ExecStart=%h/show/agent-percent/services/runner/show start` and `ExecStop=... show stop`. `EnvironmentFile`, `Requires`
and `TimeoutStartSec=900` stay as they are (AP-22's `FIRST_FILM=840` counts on the 900).

**Results, films and the best attempt.** They stay where the show finds them: `services/runner/results/` of the
checkout it runs from. At cutover the whole folder is copied with `cp -a` (2.8 MB today; AP-22's films, up to about
230 MB, and any list of published films inside it come along unchanged) while the show is stopped. The old folder in
the development checkout is left as it is; nothing is deleted, and removing it later is a decision of its own.

## Cutover, shortest page downtime

Requires AP-18 and this ticket merged to `main`, since the clone must hold both.

1. While the old show runs: run `show-checkout` (clone, mark, detach at `origin/main`, build the lab image), then
   `show check` in the new clone (must allow) and in the development checkout (must refuse).
2. `systemctl --user stop agent-percent-show` with the old unit, so that the old `show stop` ends the old page.
3. Copy `results/`; install the new unit; `systemctl --user daemon-reload`; `systemctl --user start agent-percent-show`.
4. Check the page and the best attempt. If the start fails: put the old unit back (the old file is kept as
   `agent-percent-show.service.before-AP-41`) and start it; the old results were never touched.

The page is down only from step 2 to the end of step 3: a stop, a copy of seconds and a start with the image already
built. The time is measured and written in the deploy record.

## Definition of Done, each with its check

1. **Own checkout at `main`, outside development, `show think` too.** `systemctl --user cat agent-percent-show` shows
   the `~/show` path; the page's and the agent's processes run programs under it (`/proc/<pid>/cmdline`); `git -C
   ~/show/agent-percent merge-base --is-ancestor HEAD origin/main`; `git worktree list` of the development clone does
   not list it; `show think` from the development checkout is refused; an Edit into the clone is denied by the hook.
   *Seen to fail:* the same checks run before cutover show the development path; the hook's test is run against a
   hook that allows everything.
2. **The three refusals.** New cases in `services/runner/test_show.py` with throw-away git repositories: a marked
   clone on a `main` commit is allowed; with a changed file, with an untracked file, on a commit not on `main`,
   unmarked, and a marked worktree are each refused with their reason; a test show with its own port and lab name is
   allowed from an unmarked checkout, and refused with only one of the two set. *Seen to fail:* the cases are run
   first against `show` without the guard, then once with each condition of the guard removed.
3. **After AP-18 merged:** the page answers on 127.0.0.1:8018 and under its host name, and `python3 -m unittest
   services/runner/test_show.py` passes in the show's clone. *Seen to fail:* the same request during step 2 of the
   cutover gets no answer.
4. **One written step in `infra/`.** `show-checkout` run on a clone one commit behind brings it to `origin/main`; on a
   clone with a change, or with a target not on `main`, it refuses and changes nothing (tests with throw-away
   repositories in `infra/prod-server/test_show_checkout.py`). *Seen to fail:* run against a script without its
   refusals.
5. **Nothing lost or deleted.** `diff -r` of the old and new `results/`, leaving out what `stop` removes anyway
   (`level.json`, `live.jpg`, `in/`, pid files), is empty; the page's best time equals `best.json`; the old folder is
   still there. *Seen to fail:* the same `diff -r` before the copy reports the missing folder.

## Decisions and open points

- The test-show exception is needed by AP-36 and by AP-22's own measurements; without it the guard would break them.
- **Same files as AP-22:** `services/runner/show` (the guard call, `check`, and AP-22's own `port=` and `name=`
  lines), `services/web/live/serve.py` (AP-22's `PORT` line only), `services/runner/test_show.py` (a new class at the
  end), `services/runner/README.md`. Whichever merges second rebases; the overlapping lines are identical.
- AP-24 takes over `show-checkout` as its deploy command; AP-23 calls it from the setup script.
- **To the maintainer:** nothing. No money, account, licence doubt or deletion is involved, and the guard tightens.
  The separate operational user is AP-23's to ask for.

## Workflow observations

The ticket's "refuses when it is a development checkout" collides with AP-36's test show from a development checkout;
the plan resolves it by refusing only the public show there.
