---
title: Agent% status
status: active
owner: the maintainer
last_updated: 2026-12-23
---

# Status

**Phase: first prototype.** An agent invents a speedrun of Freedoom E1M2 and a page shows it live (AP-18, done
2026-12-15; no idea has finished the level yet, the best got past the blue key). Since 2026-12-15 the project, its development sessions and the page run on a small shared server, reached only
through the maintainer's VPN; the page is public there and linked from the README, not announced elsewhere yet
(`docs/decisions/2026-12-15-the-first-server.md`). Since 2026-12-18 the server may also open SSH to the maintainer's
worker PCs, and to nothing else (`docs/decisions/2026-12-18-worker-pcs.md`). The repository is public on GitHub.

**Next:** the resource monitor is built (AP-40) and the live show runs `main` from its own checkout (AP-42, AP-43). The
monitor writes the files other programs read whole (AP-48, done). AP-24 built the deploy (`infra/prod-server/deploy`, a
timer every five minutes, health check and rollback), and AP-46 has installed it on the live show: its timer's first
deploy took `main` to the live page, so releases are rolling now (`docs/decisions/2026-12-17-rolling-release.md`) and
every merge into `main` reaches the page within about ten minutes. AP-46's build finishes its measurement and goes to
its checks; its close waits for the maintainer's answer on F4's one-time outage
(`admin/requests/2026-12-17-ap46-f4-cutover-outage.md`), and its observation items over the following days are AP-56,
which also waits for a server restart (`admin/requests/2026-12-17-server-restart.md`). AP-53 is done: the deploy's
snapshot names what it could not copy. AP-28 (the Lab's backlog list), AP-45 and AP-21 (the page's header) are done and
live. Order, after the maintainer's feedback of 2026-12-17 that the CV and the Agentic Lab are the showstoppers: the CV
screen (AP-33, done), then the real CV (AP-54, done: the live page shows the maintainer's CV from the private folder,
named only in the page unit's drop-in, never in `~/show.env`); AP-62 (an obvious bug found on 2026-12-18: `main`'s own
test of the dev state is red because `tools/devstate.py` lacks the close stage, and CI never runs that test file nor
notices a test file it does not name; P1, light; built 2026-12-18: the dev state knows the close stage and the
`coordinator` role, and CI runs every committed test file or lists it with a reason, checked by
`tools/check_ci_tests.py`, which counts a test only as the whole one-line command of its own CI step; done 2026-12-18 after three rounds of checks); AP-57, the disk kept above what a lab build needs (light, building; it now also carries the
maintainer's rule that a disk hold ends at its room level, `docs/decisions/2026-12-17-disk-hold-ends-at-room-level.md`,
and clean-up only of what is provably this project's); AP-55 (an obvious bug: since the red key every attempt scores
99999, so none can be better; built 2026-12-21: switch group 32 was missing, and a place with no way is now measured again
with every group opened; done 2026-12-21 after one round of checks and a second review that repeated the group script, merged 2026-12-22; its merge rebuilds the lab image); AP-58 (an obvious bug: the deploy's results check cannot see a change to the 10.7 MB `story.jsonl`,
light, built after AP-57's merge because both change the deploy), with AP-61 before it (an obvious bug the maintainer asked about on 2026-12-17: a board move is committed on the ticket's branch, so the live board and its export, which read `main`, never show a ticket in progress or in review; `admin/sessions/2026-12-17-board-status-lag.md`; built light on 2026-12-18: a fetcher on its own timer lays each ticket's pushed-branch column over `main`'s, `docs/decisions/2026-12-18-board-columns-from-pushed-branches.md`; done 2026-12-21, but the live board does not show it yet: since AP-68 the timer runs, and its job refuses GitHub's list of closed pull requests, which has grown above 1 MB; that is AP-69, an obvious bug, built light on 2026-12-21 and done 2026-12-22 after its checks (a second tester was needed for the one run against GitHub): the job reads 30 pull requests at a time and remembers each branch's, `docs/decisions/2026-12-21-board-status-remembers-branches.md`; AP-63 proved it live and measured the lag, done 2026-12-22: the live board showed a pushed move to in review after 325 s, the limit is 900 s; its build on 2026-12-22 adds `infra/prod-server/board-lag`, a read-only check that times one pushed move to the rendered row of the live board, measured live by a fresh tester at the push of its own move to in review); then the heavy slot's next build, the development
system's state that the Lab reads (AP-25, done 2026-12-18; live once the deploy takes the merge), the Lab's backlog as a table with ticket types in colour and the ticket in work
marked with its stage and agent (AP-60, the maintainer's feedback of 2026-12-17, `admin/sessions/2026-12-17-lab-backlog-view.md`;
it reads the agent from AP-25's file and follows it in the heavy slot), the worker pool (AP-64, the maintainer's item 4 of
admin session 2026-12-18: jobs on the lent worker PCs, done 2026-12-22 against a stand-in after one round of checks; its
contract is the maintainer's guide `infra/worker/README.md`; its tests fail at random under load, which AP-71 fixes first,
then AP-65 runs its first real job), every agent at work on the Lab (AP-32), the Lab's pictures of the workflow and
the operational agent (AP-19), the Lab's matrix (AP-31) and the stuck speedrun agent (AP-52, parts B to D, built after
AP-55's merge), with the support tickets AP-59 (the lab image rebuildable from nothing), AP-23 and AP-47 taking their
turns where support falls behind. Beside them as light work: AP-68 (done; an obvious bug: the automatic deploy took AP-61's merge without installing its timer; built
2026-12-21: every run of the deploy puts missing units in place and switches a new timer on once; seen live the same day), AP-63 (done 2026-12-22). AP-60 is built (2026-12-22, in the heavy slot, free since AP-55's lab image deploy ended at 10:42 UTC; its plan was approved again after AP-25's merge changed three field meanings, `runs/AP-60/09-plan-decision.md`) and is done 2026-12-22 after one round of checks; AP-52 (parts B to D) is next in that slot. Light beside it: the process branch of AP-63's retro fixes, then AP-67 (the privacy check misses an IPv6 address in its shortest form, a bug; done 2026-12-22 after the maintainer allowed three general IPv6 ranges in the worker script, `docs/decisions/2026-12-22-worker-script-ipv6-ranges.md`; after its merge the main checkout runs `python3 tools/check_private.py install` again, since an older installed copy fails open for these forms), AP-72 (the privacy check misses an IPv6 address directly after the colon of a key, a bug; built 2026-12-22, three forms still not found are named in `tools/README.md`; the install in the main checkout after its merge is AP-76), AP-58's stages up to the plan once AP-57 merges, AP-64, AP-70 (an alarm for a timer job that keeps failing), the stages up to
the plan of AP-19 and then AP-32, and the proposal of AP-29 with AP-30 for the matrix. The live page shows the Lab's
backlog list (a table once AP-60 merges; on the live page a ticket is marked in work, with its agent, only once the deploy installs the exporter on the server (AP-77, which AP-47 then measures); until then the live list shows what the board says, since AP-61 each ticket's column from its pushed branch), AP-21's header and the maintainer's real CV now (AP-54), the agents at work once AP-32 merges. The `show think 15` runs wait for a free heavy slot. The CI job
`deploy` takes about 4.5 of its 12 minutes (2026-12-21); AP-12 owns that. One heavy job runs at a time and
light builds run beside it (`docs/decisions/2026-12-16-one-heavy-build-light-beside.md`). Product and support take turns, and an obvious bug goes
before both; the pm re-applies these rules at every pick. The order is
the rank of the tickets in `board/backlog/`; the pm keeps it; the Agentic Lab is EPIC-07.

Decisions are in `docs/decisions/`, one file each; structural ones are ADRs in `docs/adr/`.

## Open items

- [ ] Stack and hosting of the two spaces (AP-4, ADR-002). The first server is in use, shared with another project
      until it moves out; set it up by script (AP-23); the deploy from `main` (AP-24) is live since AP-46.
- [ ] API account, key and monthly ceiling for autonomous running: the maintainer's action, after AP-10 has a
      cost estimate from measured stages.
- [ ] An account on a streaming platform: the maintainer's action, after AP-1 and AP-4. Videos are hosted on the
      project's own website (AP-20); the maintainer adds a video platform later.
- [ ] A limited GitHub login for the foreman: `admin/requests/2026-12-14-foreman-github-login.md`.
- [ ] Whether a ticket's branch is pushed as soon as it moves to in progress, so that the live board shows "in
      progress" and not only "in review": `admin/requests/2026-12-18-push-at-in-progress.md`, the maintainer's
      answer (AP-61's decision, ruling 6). Nothing waits for it.
- [ ] Whether the monitor may clear this project's old build cache and old tool versions by itself:
      `admin/requests/2026-12-21-automatic-clean-up.md`, the maintainer's answer. AP-57 waits for it, and AP-58 for AP-57.
- [ ] Whether a tester may make the one read-only outside call that a plan decision gives it:
      `admin/requests/2026-12-22-tester-outside-call.md`, the maintainer's answer (AP-69's retro). Until then no tester
      is given one; the reviewer makes such a run.
- [ ] Whether a measurement that only a ticket's own push can make may start before CI has passed:
      `admin/requests/2026-12-22-measure-before-ci.md`, the maintainer's answer (AP-63's retro). AP-63 did it once on a
      decider's ruling; nothing waits for the answer.
- [ ] Whether a pre-push failure in a test of code the branch does not change may let the push go when the same test
      also fails on `base` under the same load or an open Bug names it:
      `admin/requests/2026-12-22-push-with-failures-in-untouched-code.md`, the maintainer's answer (AP-72's retro). Until
      then such a failure holds the push (finish step 1).
- [ ] Whether only the reviewer, not compliance and the tester, is told the CI run:
      `admin/requests/2026-12-22-ci-run-in-check-prompts.md`, the maintainer's answer (AP-72's retro). Until then all
      three prompts name it.
- [ ] Whether a heavy run recorded at an earlier commit counts for a later one when the diff outside `runs/` and
      `board/` touches no file the run uses: `admin/requests/2026-12-23-heavy-run-at-an-earlier-commit.md`, the
      maintainer's answer (AP-77's retro). Until then each check counts only for the code it saw.
- [ ] The deploy's live test fails step 7 by a race in `remedy()`, which reads the show unit's start stamp while the
      unit is still activating (AP-89, a P1 Bug from AP-77's retro). With AP-74's leftovers, the live suite exits 1 on
      a clean run until both are fixed.
- [ ] `board.py new` can give the same key in two clones that have not pushed; keys are reserved by hand in prompts
      until AP-83 (from AP-72's retro) is built.
- [ ] A deploy that restarts the show failed its health check and rolled back while test suites ran beside it on
      2026-12-22 (AP-84, a Bug); the next deploy on a quiet machine passed.
- [ ] Whether the privacy check may read a PNG only by its text chunks: `admin/requests/2026-12-22-private-check-png-chunks.md`,
      the maintainer's answer (AP-60's retro). Nothing waits for it.
- [ ] A separate build machine, the forge, that the project's server reaches over SSH with a key, for the heavy jobs:
      `admin/requests/2026-12-16-forge-build-pc.md`, the maintainer's action. Once it exists, AP-49 moves image builds,
      test shows, browser runs and the testers' real-Docker cases there; the live show and the page stay where they are.
- [ ] The maintainer's look at the live page and a stranger's two-minute test, before the page is announced:
      `admin/requests/2026-12-16-announce-the-live-page.md`, the maintainer's action. It blocks AP-50 only; AP-21 closes
      on its build.
- [ ] Whether the usage guard lets a few read-only checks through while it pauses the line:
      `admin/requests/2026-12-16-read-only-checks-in-a-pause.md`, the maintainer's decision (it loosens a guard).
- [ ] Whether a check the tester may not run goes to the decider before the next round, not only after the third:
      `admin/requests/2026-12-17-unrunnable-check-to-the-decider.md`, the maintainer's decision (it loosens a gate).
- [ ] The list of private values is empty, so names and streets are not checked:
      `admin/requests/2026-12-14-private-list.md`. Once it exists, the email address and phone number of the CV screen
      go into it (`docs/decisions/2026-12-15-cv-contact-details.md`); the phone number is kept
      there though the page no longer shows it (`docs/decisions/2026-12-15-cv-no-phone-no-images.md`).
- [ ] Whether compliance may look before the first push when a change publishes something under a privacy exception:
      `admin/requests/2026-12-21-compliance-before-the-first-push.md`, the maintainer's.
- [ ] Whether a job that starts a container or builds an image on a worker PC holds the server's heavy slot:
      `admin/requests/2026-12-22-worker-jobs-and-the-heavy-slot.md`, the maintainer's. Until it is answered the worker
      pool (`infra/worker/pool.py`, AP-64) starts such a job nowhere without the slot.
- [ ] Whether the workers answer the forge request (AP-49) or option (c) of AP-57's R2 is the maintainer's. The first
      worker is registered on the server (`admin/requests/2026-12-18-first-worker.md`, answered).
- [ ] How impact and complexity choose the next ticket: a proposal for the maintainer to accept (AP-29).
- [ ] Releases are rolling (`docs/decisions/2026-12-17-rolling-release.md`), and nothing yet finds what a merge broke
      before a viewer does: where the full regression runs and what a regression found in it does, a proposal for the
      maintainer to accept (AP-35); then the regression suite (AP-36), the regression mark in the board tool (AP-37) and
      what is live on the Agentic Lab (AP-38). Deferred to AP-35: the test-levels decision of 2026-12-14 still says the
      full regression runs "before every release" and that only the commit that passed it is released, which a rolling
      release contradicts; AP-35's accepted proposal supersedes it with a new entry, and AP-12 and AP-16 follow; AP-16 also settles the audit "before each release" of
      `docs/decisions/2026-12-14-compliance-and-security.md`.
- [ ] Ideas from published guides, demo files and videos of runs (AP-39): priority to be estimated by AP-29 and AP-30;
      the terms of each source kind are read before use, and a doubt goes to the maintainer as a request.
- [ ] The shared server's disk was 86 % used on 2026-12-15, up from 78 % the same morning, and 87 % (4.7 GB free) on
      2026-12-16: the resource monitor (AP-40, `docs/monitoring.md`) is built in `infra/monitor/` and
      installed on the live show by AP-46. Its alarms show at the start of every session, in request texts that a session files into
      `admin/requests/`, and through ntfy once the maintainer writes the topic (`docs/decisions/2026-12-15-alarms-through-ntfy.md`); the film writer's hold and the
      show's build check are in; AP-24's deploy (`infra/prod-server/deploy`, installed by AP-46) holds its own builds, AP-46 measures the monitor's cost on the
      live show; the page line is AP-25's and AP-32's. On 2026-12-17 it had 4427 MB free (decimal MB; the earlier "4217" was MiB), against the 4565 MB that a lab build needs under AP-57's stricter rule and 5565 MB with its margin. The project alone cannot free that: the build cache carries no label and cannot be told apart from the other project's on the same daemon, and the maintainer's direction of 2026-12-17 keeps every clean-up to what is provably this project's. `admin/requests/2026-12-17-disk-room-for-lab-builds.md` (filed by AP-57's build, on its branch) asks the maintainer; once AP-57's rule is live and until the request is answered, a merge that changes the lab is held by the deploy, so AP-55 waits. A hold of the monitor is to end at AP-57's room level, never while critical (the maintainer, `docs/decisions/2026-12-17-disk-hold-ends-at-room-level.md`; built in AP-57).
- [ ] Claim the name: the maintainer's action. On 2026-12-14 `agentpercent` was not registered under .com, .dev, .ai,
      .tv, .live and .net, and no GitHub or YouTube account had it. Twitch gave no clear answer, and the official
      trademark registers are not searched yet.
- [ ] Technical design of the two run modes, and the ceilings in `docs/token-budget.md`: AP-10.
- [ ] Before the builds of AP-24 and AP-25, the decider had three tickets filed (2026-12-16): the monitor's in-place
      write of `alarms-public.json`, a Bug ranked first (AP-48, done); the first live deploy, which installs the monitor on
      the show's checkout and proves it and the deploy on the live show, right after AP-24 (AP-46); and the
      development state reaching the page from the installed exporter and monitor, after AP-24 and AP-25 (AP-47).
      AP-25's build (2026-12-17) proves the exporter, the route and the Lab's block beside the show, with a loop for the
      timer and a stand-in session. AP-77 (built 2026-12-22) has the deploy install it: the exporter runs as a user
      timer every 20 s (`agent-percent-devstate.timer`), its settings live in a drop-in of its unit that nobody prints,
      and `systemctl --user disable --now agent-percent-devstate.timer` stops it for good, until a `deploy install` by
      hand switches it on again (`infra/prod-server/README.md`).
      A real alarm, a real session and the CPU share over an hour on the installed timer remain AP-47's.
- [ ] A stale unit comment, deferred by AP-82 (`runs/AP-82/04-plan-decision.md`, condition 4): since AP-82 the exporter
      writes `dev-state.json` into its markers folder, so in `infra/prod-server/agent-percent-devstate.service` the half
      sentence "the file it writes and the monitor code it reads are found beside the script" is false for the file. A
      second sentence of the same comment is stale too: it names two settings given in the drop-in, where the README and
      the decision name three (the page's host name too) (`runs/AP-77/10-review.md` note 3,
      `runs/AP-77/11-compliance.md` note 1). Changing a `.service` file restarts the show, so it waits for the next ticket whose deploy restarts the show
      anyway. In the same way `services/runner/test_show.py`'s `written()` stays a test-only caller of `publish` with an
      explicit folder (`publish`'s second parameter is the folder it writes into).

## Key facts

- First game: Freedoom, level E1M2 on the lowest difficulty; the time to reach is 55.49 s (ADR-003).
- GitHub account: `trivox-and-ai`.
- The public show runs only from its own checkout of `main`, `~/show/agent-percent`, brought to a newer `main` by
  `infra/prod-server/show-checkout` (AP-41); the user service starts it from there since the cutover (AP-42).
- Ticket keys: `AP-n`, next free number in `board/README.md`.
- Worker PCs are used only through the worker pool, `infra/worker/pool.py` (AP-64; notes in `infra/worker/POOL.md`),
  which follows the maintainer's guide `infra/worker/README.md`. Its registry and state stay on the server; outputs name
  a worker by its registry file name only.
- Releases are rolling: every merge into `main` goes live by itself through `infra/prod-server/deploy auto` (a timer
  every five minutes, health check, rollback); there are no release candidates and no release trains
  (`docs/decisions/2026-12-17-rolling-release.md`). A merge whose deploy fails or rolls back reopens its ticket.
