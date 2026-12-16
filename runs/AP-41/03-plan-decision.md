---
ticket: AP-41
stage: plan
role: decider
result: approved-with-conditions
commit: 4ca4f101418bdcb66e8fdda861709e0d94b803f2
model: claude-opus-5-5
tokens_in:
tokens_out: total 63782
started: 2026-12-15
ended: 2026-12-15
---

## Summary

The plan (`runs/AP-41/01-plan.md`) is approved with four conditions. It meets all five Definition-of-Done items. Its
guard says what it allows, what it refuses and what covers the rest, and every check has a way to be seen to fail.
The reading "refuse the *public* show from a development checkout, allow a test show on another port and lab name" is
accepted. One gap must be closed: `show stop` and `show forget` in a development checkout can still take the public
lab off air.

## What was done

I read the decider's part of `docs/workflow.md`, `.claude/rules/RULES.md`, the ticket `board/backlog/001-AP-41.md`,
ADR-002, `board/backlog/006-AP-24.md` and the plan. I checked the plan against the code it names:
`services/runner/show`, `services/web/live/serve.py`, `services/runner/agent/agent.py` (where results are kept),
`.claude/settings.json`, `.gitignore` and `infra/README.md`.

## Evidence

- `services/runner/show` lines 29-34: `stop()` runs `docker rm --force "$name"` with `name=agent-percent-lab` fixed
  at line 16, whatever checkout it runs from. `forget` (lines 86-92) calls `stop` too. The pid files are kept for each
  checkout, but the container name is shared by all of them. So today `show stop` in a development checkout removes
  the public show's lab. The plan leaves `stop` and `status` unguarded, does not mention `forget`, and does not list
  this case under "does not stop".
- `.gitignore`: `services/runner/results*/` and `__pycache__/` are ignored. The show's results, the folders that
  `forget` puts away and the Python cache do not count as local changes under the plan's rule that ignored files do
  not count. The claim holds.
- `services/web/live/serve.py` line 13: `ADDRESS, PORT = "127.0.0.1", 8018`, fixed. The plan's change to read `PORT`
  from the environment is needed for the test-show exception. It is the line AP-22 also adds.
- `services/runner/agent/agent.py` line 20: `RESULTS = ROOT / "services" / "runner" / "results"`, relative to the
  checkout it runs from. So the plan is right that results must be copied into the new clone.
- `infra/README.md` still says `prod-server/` is "Empty until AP-4 decides the hosting". After this ticket that is no
  longer true.

## Decision

### Definition of Done, item by item

1. **Own checkout at `main`, outside development, `show think` included.** Met. The clone in `~/show`, the mark in its
   local git configuration and the unit at `%h/show/...` meet it. The checks are `/proc/<pid>/cmdline`, `merge-base
   --is-ancestor` and `git worktree list`. The new hook makes "no development session works in it" enforceable for
   tool edits. Shell writes are named as not stopped and are covered at the next start.
2. **The three refusals.** Met. Each refusal has a reason in plain words and its own case in a throw-away
   repository. The guard is seen to fail twice: once with no guard, and once with each condition removed in turn.
3. **After AP-18 is merged.** Met. The page is checked on 8018 and under its host name, and the tests are run in the
   show's clone. Condition 3 adds that running them there must leave the clone clean.
4. **One written step in `infra/`.** Met by `infra/prod-server/show-checkout`, with its own tests and with its
   refusals seen to fail. Copying the results once at cutover is moving state, not bringing code to a newer `main`,
   so it does not break "nothing is copied by hand". Condition 4 asks for it to be written down.
5. **Nothing lost or deleted.** Met. The results are copied with `cp -a`, not moved, and the old folder is kept. A
   `diff -r` is seen to fail before the copy, and the best time is compared with `best.json`.

### The reading of "refuses ... a development checkout": accepted

The ticket's Expected line is about *the show*: the one on air under the public name, run by the user service. DoD
item 1 lists what must run from the show's checkout: the show, its unit and `show think`. A test show on another page
port and another lab name is not on air. The public host name leads to port 8018, and the test show can neither bind
that port nor remove the lab by its name. So the risk the bug names, unmerged work going on air at a restart, is
still refused. Refusing the test show as well would break AP-36 and AP-22's measurements and protect no viewer.
Requiring *both* variables, and refusing when only one is set, is the right strictness.

The DoD item therefore reads: *starting the public show refuses a development checkout*. The build must keep the
plan's wording of the refusal and its test, and the test record must check the item in this reading.

**What would make me revisit this:** a test show that can reach the public host name, for example if the tunnel or
proxy is pointed at a port taken from the environment. Also AP-23: once the separate operational user exists, a test
show in the development space will run as a different user anyway, and this exception should be checked again then.

### Rules and the maintainer

Nothing loosens a rule, guard or gate. The new hook and the guard tighten, and the supervisor or the build may add
them. No money, account, credential, licence question or deletion is involved: the clone reads the public repository
over HTTPS with no credential, and the old results are kept. The separate operational user that ADR-002 really
requires is left to AP-23. The plan says so and claims nothing more. Nothing goes to the maintainer.

### Options considered

- **approved:** rejected. `stop` and `forget` still let a development session take the public lab off air (see
  Evidence), and the plan's "does not stop" list does not mention this.
- **sent-back:** rejected. The gap is small and local, and it can be stated as a checkable condition. The plan's
  structure does not change.
- **approved-with-conditions:** chosen.

## Conditions (each checked by review and test)

1. **The public lab cannot be stopped from a development checkout.** `show stop` and `show forget`, run from a
   checkout that is not the show's while `LAB_NAME` is left at `agent-percent-lab`, do not remove that container.
   They refuse with a reason in plain words, or they skip the container and say so. In the show's own checkout, and
   for a test show with its own lab name, they work as today, so the show can always be stopped by its unit. There is
   a case for this in `services/runner/test_show.py` that stubs `docker` and asserts it is never called with `rm` on
   the public name. It is seen to fail against today's `stop`. If the build chooses to guard only the container and
   not the pid files, it says so in the guard's "does not stop" list.
2. **The hook cannot be bypassed by the shape of a path.** `.claude/hooks/show_checkout.py` resolves the path before
   comparing it. An Edit or Write to a path that reaches the clone through `..` or through a symbolic link is refused,
   with a test case for each. The case is seen to fail against a hook that compares the raw string.
3. **Running the tests in the show's clone leaves it clean.** After `python3 -m unittest services/runner/test_show.py`
   and `infra/prod-server/test_show_checkout.py` run in the show's clone, `git status --porcelain` there is empty and
   `show check` still allows. The throw-away repositories live in a temporary directory, never in the tree. This is
   shown in the build or test record.
4. **The interim step is written where it is looked for.** `infra/prod-server/README.md` holds the cutover steps: the
   copy of `results/`, the old unit kept as `.before-AP-41`, and how to roll back. `infra/README.md` no longer says
   `prod-server/` is empty. `STATUS.md` records as a key fact where the show runs from. `services/runner/README.md`
   describes `show check`, the guard and the test-show variables. A grep for `8018` and `agent-percent-lab` across
   `docs/`, `STATUS.md` and the service READMEs finds no statement that contradicts the guard (RULES §7).

## Decisions and open points

- The reading above is a decision for this ticket only. It binds nothing else in the project, so it gets no file in
  `docs/decisions/`.
- Rolling back to an older commit of `main` (the ancestor rule) is allowed on purpose, for AP-24. A commit of `main`
  that is broken is left to review, test and AP-24's health check, as the plan says.
- The plan and AP-22 touch the same lines of `show`, `serve.py` and `test_show.py`. Whichever merges second rebases.
  The review should check that the merged `port=`, `name=` and `PORT` lines appear once each.

## Workflow observations

- The ticket's wording ("a development checkout") came into conflict with a ticket ranked next to it (AP-36). The pm
  could have caught this when it split AP-41 from AP-24. A split ticket's DoD might be checked against the open
  tickets that touch the same files.
- The gap in condition 1 was found only by reading `show`, not the plan. A plan that adds a guard should list every
  subcommand of the guarded program and say for each whether it is guarded.
