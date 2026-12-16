---
ticket: AP-27
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 2f458aca2d76720b135d89fc27aff686b1100b45
model: opus
tokens_out: total 79190
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Approved with eight conditions. The design (one file, three sections, `pushState`, the live part started once and only
hidden after that) is the simplest that keeps the picture and the story. Three things in the plan do not work as
written: two refused cases have no break that lets them through, the CV test would fail on any correct page, and the
tester's run starts a second lab on the shared server when it does not need to.

## What was done

Read: the ticket, `01-pm.md`, `02-plan.md`, `03-compliance-plan.md`, `docs/workflow.md` (the decider), the first
paragraph of `.claude/skills/finish/SKILL.md`, `docs/decisions/2026-12-15-cv-no-phone-no-images.md`,
`services/web/live/serve.py`, `check.py`, the script of `index.html`, and `services/runner/show`. Checked each claim
of the plan that its pass rests on against the code at 2f458ac.

**Options considered.** (a) Approve as written. (b) Approve with conditions. (c) Reject. (a) is out: the faults below
would surface in the build as checks that cannot fail or that fail on correct code. (c) is not needed: every fault can
be fixed inside the plan's design, without changing that design.

**The design.** Hiding the live section and never reloading it is the only approach that keeps the `<img>` stream
and the `listen()` loop without new server state. Starting the live part on the first view of the live screen
(`startLive()`) costs one function and makes `/lab` and `/cv` cost nothing at rest. The server change is one dict and
one branch, with the host check still first. A framework, a router or a second file would add parts without making
anything simpler. Accepted.

**Allow-list cases against their breaks** (checked by reading `serve.py`):

| Row | Every case let through by the named break? |
|---|---|
| prefix, `startswith(("/lab", "/cv"))` | yes: `/labs`, `/lab/x`, `/cv.html` |
| case and slash, `lower().rstrip("/") in PAGES` | yes: `/LAB`, `/Cv`, `/lab/`. This break also refuses `/` (`"/".rstrip("/")` is `""`), so it is not "exactly" those cases. That does no harm, because the 200 test of `/` catches it. |
| file next to the page, `HERE / path.lstrip("/")` when it exists | **no** for two of four cases. `/serve.py` and `/index.html` get through. `/lab/../serve.py` does not: the folder `live/lab` does not exist, so the kernel refuses the path. `/%2e%2e/serve.py` does not either, because the path is never unquoted. |
| new paths under an unknown host | yes |
| a personal fact on the CV | the test as written fails on today's page. See condition 2. |
| a known path answered, drop `/cv` | yes |

**The CV test.** The plan checks "the served `/cv` body". That body is the whole `index.html`, which has `@keyframes`
and `@media` (lines 34, 49), the Freedoom licence link in the footer (line 85) and, after the build, the three nav
hrefs. "Only the two README links as hrefs" and "no `@`" fail on a correct page, and the easy fix would be to loosen
them. They must be scoped.

**Cost at rest.** The server branch for pages never touches `Presence`, today or after the change. So the plan's
server test (GET `/lab`, `watched` not touched, break: call `presence.story()` there) can fail, but it does not
prove the claim. The claim lives in the browser: the page must make no `/picture` or `/story` request until the live
screen is shown. The static test covers the picture's `src`, but not `listen()` started at load. Condition 3 closes
that gap. The second open point (a hidden live screen keeps polling at 400 ms) leaves the cost exactly as it is
today for a visitor who opened the live screen, so it is accepted.

**The tester's run on the shared server.** `show start` builds and runs a game container, waits a few minutes for the
first film and starts the agent, on 2 processors shared with the live show (service `agent-percent-show`, port
8018). None of that is needed to prove this ticket: the items are about the page, and `serve.py` alone streams
whatever `results/live.jpg` holds and serves whatever `results/story.jsonl` holds. `serve.py` reads both from the
clone's own `services/runner/results`, and `main()` starts its own `Presence`, so the `watched` file can be checked
in the clone. A page server alone from the clone cannot touch the live show. Condition 4 requires it. Measured now:
`/` has 4.8 GB free, `/tmp` is a tmpfs with 1.6 GB free out of 1.9 GB (that space is memory), about 2.0 GB of memory
is available, there are 2 processors, and port 8018 is listening while 8028 and 9228 are free.

**Figures.** None that the pass rests on is an estimate. 3 s (`story_for`), 400 ms (`listen`), 40 viewers and the
line counts are read from the code. "Expected 1 `/picture` request" and "expected 6 breaks" are results the build
and the test must measure; condition 6 makes the first a pass criterion.

## Conditions

1. **Every refused case fails under a named break, case by case.** Give `/lab/../serve.py` and `/%2e%2e/serve.py` a
   break that does let them through, for example serving `HERE / posixpath.normpath(unquote(path)).lstrip("/")` when it
   exists. Then show each failing. The build record lists every case of the table with the break that made its test
   fail and the failing output. Any case that no break lets through is taken out of the claim; it is not kept as a test
   that only passes.
2. **The CV test is scoped to what the CV screen shows.** Parse the served `/cv` page.
   - Inside `<section data-screen="cv">`, the `href`s are exactly the two links read from `README.md`.
   - The text of the CV section, and of everything outside the three sections, has no `@`, no `tel:`, no run of 7 or
     more digits and no `<img>`. Text means outside `<style>` and `<script>`.
   - The `href`s outside the three sections are exactly `/`, `/lab`, `/cv` and the links the page has today.
   - Each of these assertions is shown failing under its own break: an email address in the CV section, a `tel:` link,
     a third link in the CV section, a new link in the footer.
3. **The lab rests while only `/lab` or `/cv` is open, and the browser proves it.**
   - The static test of `index.html` asserts that `listen()` is called only inside `startLive()` and that the picture's
     `src` is set only there. It is shown failing when `listen()` is called at load.
   - In the browser run, `/lab` and then `/cv` are each opened directly in a fresh tab, with `results/watched` deleted
     first. After at least 5 s (above `story_for`, which is 3 s), the run records 0 requests to `/picture` and
     `/story` (from the DevTools network events) and no `watched` file.
   - The run then switches to the live screen and records both appearing.
   - The server-side test of the plan may stay, but it does not count as proof of this item.
4. **The tester starts no show and no container.**
   - The page is served by `services/web/live/serve.py` alone, from the tester's clone, with `AGENT_PERCENT_PORT=8028`
     written as a literal. 8028 was free when this was decided; if it is taken, choose another literal and record it.
     Start it detached and write its pid to a file in the clone's `services/runner/results/`.
   - The picture is a JPEG that the tester writes to that folder's `live.jpg`, changed at least once a second by a loop
     whose pid is also kept in a file. The story is a `story.jsonl` that the tester writes there.
   - Port 8018, `~/show` and the service `agent-percent-show` are never touched, stopped or restarted. The test
     record shows the service's `systemctl` state before and after, and it must be the same.
5. **One browser, found and ended by its pid file.**
   - `google-chrome --headless` is started detached under `setsid`, with `--remote-debugging-address=127.0.0.1`,
     `--remote-debugging-port=9228` (a literal, as in condition 4) and `--user-data-dir` in the scratch directory. Its
     pid goes to a file. The driving `node` script runs under `timeout`.
   - At the end, in this order: the browser's process group is ended by the pid in its file, and
     `ps -o pid= -g <pid>` prints nothing; the picture loop and `serve.py` are stopped by their pid files; the profile
     folder is removed.
   - Never `pkill -f` or `pgrep -f`. Only one tab is open at a time.
   - The record holds `df -h / /tmp` and `free -m` from before and after.
6. **"Does not restart" is a measured count.**
   - The run does live, Lab, CV, live, then back and forward through the history. Over the whole sequence it counts
     `/picture` requests from the DevTools network events. The pass is exactly 1. If the page's `onerror` reconnect
     fires, that is a fail to report, not something to explain away.
   - The story items shown before and after the round trip are compared: the items from before are all still there,
     in the same order.
   - The canvas guard is shown by a screenshot of the map after the return.
7. **"Exactly as it does today" gets a picture, not only a diff.** Two screenshots of `/` at 1366x768, taken with the
   same picture and story, one from `base` and one from the build. The only difference between them is the nav. Both
   go in `runs/AP-27/` next to the six required screenshots. The compliance notes on screenshots apply to all of them.
8. **The two open points are settled as follows.**
   - (a) `PAGES` holds only addresses that are answered with `index.html`. A data path such as AP-32's `/state` gets
     a branch and a check of its own, like `/level`. This ticket does not add `/state`.
   - (b) The hidden live screen keeps polling at 400 ms. This ticket does not change it. The build commits a comment
     on AP-26 separately, saying that a hidden live screen keeps the lab awake for that visitor.

## Evidence

- `serve.py` at 2f458ac: the host check comes first (line `if (self.headers.get("Host") ...`), paths are matched
  exactly on `urlsplit(self.path).path`, nothing is unquoted, and the branches for `/` and `/level` never call
  `presence`.
- `index.html`: `@keyframes` on line 34, `@media` on lines 49 and 50, the licence `href` on line 85, `src="/picture"` on line 66,
  `listen(); draw();` at load on line 242, `onerror` reconnect on line 241.
- `services/runner/show`: `LAB_NAME` and `AGENT_PERCENT_PORT` are read (lines 21, 23); `start` builds and runs a docker
  container and waits for the first film.
- `ss -ltnH`: 127.0.0.1:8018 is listening; 8028 and 9228 are not. `df -h`: `/` 4.8G free, `/tmp` (tmpfs) 1.6G free.
  `nproc` 2. `free -m`: 1984 MB available.

## Decisions and open points

- Decision: approved with the eight conditions above. The build record shows each condition met. The reviewer and
  the tester judge against the plan together with these conditions.
- Revisit if: the build finds that the hidden `<img>` stream reconnects on its own in Chrome (count > 1). That would
  make the hide-only design fail its own item, and the plan would come back here, not be patched in the build.

## Workflow observations

- The plan grouped several refused cases under one break without trying each one. The skill's "exactly that case"
  wording is easy to read as "per row". A short line in the plan template could ask for one row per case.
- A check over "the served page" of a single-file site reaches every screen, which makes a scoped claim impossible to
  meet. The tests of AP-28, AP-32 and AP-33 will face the same issue.
