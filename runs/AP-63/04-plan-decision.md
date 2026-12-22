---
ticket: AP-63
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 78aa7e8f98b2fa7bac28b5b0d52d649d62a881cb
model: opus
tokens_out: total 118687
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Approved, with ten conditions. The plan is right: one read-only check that renders the page's own Lab script and
times AP-63's own push to the row. Its recommendations 2 to 5 are accepted. Recommendation 1 is changed. The
coordinator may not make the live measurement and write it up, because that is a test result from the session that
built the ticket. A fresh tester makes it instead, from its own clone, and the coordinator only pushes (condition 1).
One flaw in the design: the plan says the check writes no file, but the harness reads the page from a path. Condition 3
covers it.

**What the maintainer must do:** nothing.

## The proposal

`runs/AP-63/02-plan.md`, cleared by compliance in `03-compliance-plan.md` with three notes. I read both with the ticket
`board/backlog/003-AP-63.md` and its three comments, `RULES.md`, `CLAUDE.md`, and **the `finish` skill, whose first
paragraph this decision is checked against below**, and its steps 1 and 2. I also read the decider's table of roles in
`docs/workflow.md`, `.claude/agents/tester.md` and `reviewer.md`, the open request
`admin/requests/2026-12-22-tester-outside-call.md`, `admin/requests/2026-12-18-push-at-in-progress.md`, conditions 8 and
11 of `runs/AP-61/06-plan-decision.md`, and `runs/AP-69/04-plan-decision.md` for the form. In the code I read `LAB_NODE`
and `LabPage` in `services/runner/test_show.py`, `statuses_file` in `services/web/live/board.py`, `HOSTS` and `PAGES` in
`serve.py`, the Lab constants in `index.html`, the head of `infra/prod-server/board-status`, `record` in
`infra/prod-server/deploy`, the triggers of `.github/workflows/ci.yml` and the four hooks in `.claude/hooks/`.

## The plan's claims, checked against the code

| Claim | Found |
|---|---|
| `LAB_NODE` renders the Lab script under `node` with a hand-made DOM | true; but it reads the page **from a file path** (`process.argv[1]`, `fs.readFileSync`) and the steps from stdin (condition 3) |
| The row's key is cell 1 | true: `open` finds a row by `children[1]` of the head |
| `HOSTS` holds `127.0.0.1`; `/` answers `index.html` | true, `serve.py` lines 75 and 77 |
| `/board` reads `columns.json` from `AGENT_PERCENT_BOARD_STATE` | true, `statuses_file` in `board.py` |
| `statuses.source` is `branches` or `main` | true, `_statuses` in `board.py` |
| `LAB_POLL` 30 s, `CACHE` 20 s, `DEADLINE` 120 s, `HEAD_CALLS` 1 | true |
| The deploy's public record shows the deployed commit | true, but in `after`, not only `target`: `target` is what was tried, `after` what is running (condition 6) |
| CI runs on a pull request and on a push to `main` only | true; so CI on AP-63's branch starts with its pull request, after the push |

**Not measured by the plan, and not needed:** the 8-minute bound. It is a sum of code constants, and the plan rests
nothing on it. The pass rests on the ticket's 15 minutes and on the measured time, as it must.

## Rulings on the open questions

1. **Who makes the live run: changed.** The plan has the coordinator start the run, keep the output and write
   `NN-lag.md`. That breaks two rules. In `docs/workflow.md` the coordinator never writes a test result, and a measured
   pass or fail against a Definition-of-Done item is one. The reviewer's rule also counts a run made only by the session
   that built the ticket, and not repeated, as no proof. The reviewer cannot repeat this run, because the push happens
   only once.
   
   So a **fresh `tester` agent, the measuring tester**, makes the run from its own clone. The coordinator does only
   what a checker may not do: it pushes. The measured run needs no outside call. It reads loopback and the timer's
   state, read-only, which `tester.md` step 3 allows for a ticket about a live service. AP-61's condition 11 gave this
   same job to the tester. So the open request about outside calls does not stand in the way. The step-2 tester and the
   reviewer judge the measuring tester's record, as the pm's comment wanted.
   
   The run starts before CI has passed on the pushed commit, because CI starts only with the pull request that the push
   opens. I rule that this is not a check of the commit. It is an observation of the live board, made with the
   commit's instrument. Every verdict on the commit still waits for CI. If the instrument changes after the run, the
   observation is void (condition 2).
2. **Seen to fail with a stub `systemctl` and the real board tool behind the test's own server: yes.** A test install
   would enable units in the live user manager, and the ticket's own words ("never the live one") point away from that.
   A read-only `systemctl --user is-active` or `is-enabled` is not "touching" the user manager in the sense of the
   `finish` skill. It cannot start, stop or write, and `tester.md` allows it.
3. **The page's script is read from the live page: yes.** `cannot render` with exit 2 is the right answer to a Lab
   script that `LAB_NODE` no longer fits. It is not a pass and not a fail of the board status.
4. **`LAB_NODE` read by `ast`, never imported: yes.** One source. Moving it under `services/` would restart the show at
   the merge for nothing.
5. **The measured move is AP-63's own push to in review at `finish` step 1: yes.** A push at in progress waits for the
   maintainer's answer to the 2026-12-18 request.

**Also ruled:**

- **No new dated decision.** The check adds no binding number.
- **The check is light.** `node` with a hand-made DOM is not a browser, a container or a show, so it needs no heavy
  slot.

**Options weighed for ruling 1:**

- **The coordinator runs it, and the reviewer cross-checks.** This breaks the two rules above.
- **The step-2 tester measures from the commit's time once CI has passed.** It is conservative, but CI runs a job
  allowed 12 minutes, and one of its suites took 6 minutes on its own. The window would often close before the first
  poll, and a missed window cannot be repeated.
- **A push at in progress first.** That waits for the maintainer.

The measuring tester is the only option that meets every rule today. Its cost is one light agent that mostly waits for
about 16 minutes.

## Conditions (B = the builder shows it in the build record, M = the measuring tester, R = the reviewer checks, T = the step-2 tester checks)

1. **(M) The live measurement at `finish` step 1.** It replaces the plan's "commands at `finish` step 1". Run it in
   this order, each command alone and with every value written out:
   1. The coordinator does step 1 up to its commit: moves the ticket, merges `origin/main`, validates and commits. It
      does not push yet.
   2. The coordinator makes the measuring tester's clone at the commit it is about to push, as in step 2 of the skill,
      cloned from the local checkout. It starts a fresh `tester` agent and tells it all of the following:
      - its only job is the run below;
      - it holds no heavy slot;
      - the paths of an output folder in the scratch space;
      - the record path `runs/AP-63/NN-lag.md`, with stage `deploy` and role `tester`.
   3. The measuring tester takes the pushed-at time from the commit itself. It runs
      `git log -1 --format=%cI <hash>` and writes the time as `YYYY-MM-DDTHH:MM:SSZ` in UTC. The commit is made before
      the push, so the measured lag can only come out longer than the true one, and the time does not rest on anyone's
      word.
   4. It starts
      `setsid bash -c 'echo $$ > <out>/lag.pid; python3 -B <clone>/infra/prod-server/board-lag AP-63 in-review <time> > <out>/lag.out 2>&1; echo $? > <out>/lag.exit'`
      To stop it early, it runs `kill -- -<the number in lag.pid>`, never `pkill -f`.
   5. The coordinator pushes `git push -u origin agent/AP-63-board-lag` only once `<out>/lag.out` shows the first poll
      line. It then opens the pull request as step 1 says. It pushes no other ticket branch and merges nothing until
      `lag.exit` exists.
   6. When `lag.exit` exists, the measuring tester runs `board-lag --look AP-63 in-review` once. It then writes
      `NN-lag.md`, quoting all of the following:
      - the whole output and the exit code;
      - the commit and its time;
      - the `--look` lines.

      The coordinator copies only that record back. It runs `python3 tools/check_private.py files`, then commits and
      pushes the record. Step 2 starts on that commit once CI has passed it.
2. **(R, T) The observation stays valid only while the instrument does.** The measured commit and the commit that
   step 2 checks must not differ in any of these:
   - `infra/prod-server/board-lag`;
   - `LAB_NODE` in `services/runner/test_show.py`;
   - the Lab script of `services/web/live/index.html`.

   The reviewer checks this with `git diff <measured> <checked> -- <those paths>`. Any difference makes item 2
   unproven. If CI fails at step 1, the fix must leave the instrument alone. Otherwise the plan's failure path applies:
   item 2 waits for the next pushed move to in review of any ticket, measured as in condition 1.
3. **(B, R, T) The page goes to `node` without a file of its own, or the claim changes.** `LAB_NODE` reads the HTML from
   a path. The builder does one of two things:
   - gives the HTML through an inherited pipe (`pass_fds`, `/dev/fd/<n>`), so nothing is written;
   - writes it inside a `tempfile.TemporaryDirectory`, and the README and the record say so instead of "writes no
     file".

   The tests feed a page of more than 64 KiB, which is larger than a pipe's buffer, and a `node` that never reads it.
   Both end within the render timeout, with the stub's start counted. If a file is used, the folder is gone after
   exit 0, 1 and 2.
4. **(B, R, T) Compliance's three notes are conditions:**
   - Any other exception ends with a fixed phrase and exit 2, never a traceback.
   - The output and errors of `node` and of `systemctl` are never echoed.
   - The marker test also covers a `node` that fails after reading a page that carries the marker.
   - `NN-lag.md` quotes the check's output, the commit and its time, and nothing more from the page. From `/deploys` it
     quotes only `result`, `after` and `started`.
5. **(R, T) The settings meant for tests can only make the check stricter.** `--limit` can only be lowered, and the
   check refuses any value above 900. The poll interval and the request and render timeouts can only be lowered, and a
   value above today's is refused with exit 2. Each refusal has a test and its own broken version, written out as for
   `--limit 901`. `--port` changes nothing but the port.
6. **(R, T) Item 1, proven by the checkers themselves, read-only.** The reviewer and the step-2 tester each run
   `python3 -B infra/prod-server/board-lag --look AP-63 in-review` in their own clone. They also run
   `curl -s -m 10 -H 'Host: 127.0.0.1' http://127.0.0.1:8018/version` and the same for `/deploys`. They then run
   `git merge-base --is-ancestor f7b460b <after>` for the first record whose `result` is `deployed` and whose `after`
   holds f7b460b. Expected:
   - `timer: active, enabled`;
   - `source branches`;
   - exit 0;
   - ancestry exit 0.

   "No hand step" is shown by that record and the coordinator's statement, and the build record quotes both. If that
   deploy was `held` or rolled back, the build stops, as the plan says.
7. **(T) The step-2 tester judges `NN-lag.md` against what it reads itself.** It checks the following:
   - The pushed-at time equals the committer time of the measured commit in its own clone.
   - The `page: head` line names a commit that has f7b460b as its ancestor.
   - The `+<s> s` lines come about every 30 s, and the last one is within 900 s.
   - The exit code matches the last line.

   It also runs the whole offline suite and applies, by its own hand, the broken versions for these four cases:
   - the time taken from the check's start;
   - the source not checked;
   - the key matched by prefix;
   - the JSON's `status` read in place of the rendered cell.
8. **(B) Before the push, the builder runs** `python3 -B infra/prod-server/test_board_lag.py`,
   `python3 -B runs/AP-63/seen_to_fail.py` and `python3 tools/check_ci_tests.py`, and quotes each exit code. The
   instrument is the thing condition 1 runs before CI.
9. **(R) `infra/prod-server/README.md` names the limits of the check.** It measures one push. A third new branch pushed
   in the same minutes can pass 15 minutes (L13). A Lab script that `LAB_NODE` no longer fits gives `cannot render`, not
   a result.
10. **(R) Placing the merge** follows AP-61's condition 8, as the plan says. Nobody holds the heavy slot, no pause is in
    force, and the deploy's last result is not `held`. The finish record states all three with the time. Nobody
    deploys or restarts anything by hand.

## Every item has a check before the merge, and a tester runs it

| Item | Check | Who | Seen to fail on |
|---|---|---|---|
| 1 timer active, `source: branches`, deployed with no hand step | `--look`, `/version`, `/deploys`, ancestry (condition 6) | reviewer and step-2 tester, read-only | stub `inactive` and `disabled`, `source main`, the real board tool with no `columns.json` or a stale one |
| 2 at most 15 min from the push to the row | the timed run on AP-63's own push (condition 1) | measuring tester; judged by the step-2 tester (condition 7) | the plan's item-2 rows, each with its broken version |
| 3 committed, seen to fail, record quotes time and timer | `seen_to_fail.py`, the marker test, `NN-lag.md` | step-2 tester | the rows above, and the state cell printed as found |

Nothing waits for a run after the merge.

## Checked against the finish skill's first paragraph

- **One row and one broken version for each case**, applied by a committed script with exact text, `python3 -B` and
  `PYTHONDONTWRITEBYTECODE=1`: yes. Condition 5 adds rows for the test-only settings.
- **Stops counted:** the server, `systemctl` and `node` stubs count their calls, and condition 3 adds the stub's start
  for the pipe case.
- **Limits and what grows against them:** answer size, a trickle, a stand-in, a clock step, a hung `node`, two runs at
  once and `AccuracySec` are all covered. A page larger than a pipe's buffer was missing, and condition 3 adds it.
- **Every file read**, `test_show.py`, is fed bad bytes, other shapes, a folder, a pipe and a link to nowhere, and each
  ends in `cannot render`.
- **A check before the merge that a tester can run:** every item now has one (the table above). The only step that is
  not a checker's is the push. That is the input the measurement observes, not a proof.
- **Figures:** the pass rests on the ticket's 15 minutes and the measured time. The 8 minutes and the 150 lines are
  marked as calculation and estimate, and no pass rests on them.
- **Commands for the server:** each stands alone with literal values. The long run is detached, with a pid file, an
  exit-code file and a process-group stop. The live page and the user manager are read only, and they are marked.
- **Hooks:** I gave each command set as a condition to `.claude/hooks/private_data.py` and `merge_email.py`, as a Bash
  call. That covers the `date`, `git log`, `setsid` run, `kill`, `git push`, `--look`, both `curl` reads,
  `merge-base`, both `systemctl` reads, the test file, `seen_to_fail.py` and `cat` of the exit file. None was refused.
  The same feed of `curl` to `api.github.com` was refused, with exit 2. `show_checkout.py` sees only file edits, and no
  condition edits the show's checkout. `usage_guard.py` judges usage, not commands.
- **Against the rules of the agents named:**
  - The tester and the measuring tester make no push and no outside call. They read loopback and `systemctl`
    read-only, as `tester.md` step 3 allows, and they stop processes by pid.
  - The reviewer makes only read-only local calls.
  - The coordinator pushes and copies records, and writes no result.

## Evidence

- `git rev-parse HEAD` in the clone gives the hash above.
- The hook feed, run from a script in the scratch space on the commands of the conditions, gave exit 0 for all 14
  commands from both Bash hooks. `curl -s https://api.github.com/repos` gave exit 2 with the API denial.
- `test_show.py` from line 3300: `const html = fs.readFileSync(process.argv[1], "utf8")`, and `LabPage.play` passes
  `str(self.PAGE)` as the path.
- `ci.yml`: `on: pull_request` and `push: branches: [main]`; the job timeouts are 5, 12 and 5 minutes.
- `deploy`, `record`: the public fields include `target`, `after`, `result` and `started`, and none of them says who
  started the deploy.

I sent no request to GitHub or the live page, ran no suite, started nothing and committed nothing.

## What would make me revisit

- The maintainer answers the outside-call request or the push-at-in-progress request. Either changes who can measure
  and when.
- CI on AP-63's pull request is red and the fix touches the instrument (condition 2).
- The measuring tester's run ends in exit 2 (`cannot render`), for example because AP-60 changed the Lab list first.
- Another ticket branch is pushed, or anything is merged, while the measurement runs.
- The retro or the maintainer reads ruling 1's "an observation, not a check" as a loosening of "no check starts on a
  commit CI has not passed". Then it goes to the maintainer.

## Workflow observations

- The `finish` skill has no place for a measurement that must start at the push. This ticket needs a checker before
  CI, and step 1 has none. If such tickets recur, the supervisor should name the slot in the skill rather than leave it
  to a decision each time.
- The pm's comment offered "the reviewer or the coordinator" for runs that need a push. The coordinator cannot write a
  result (`docs/workflow.md`). The comment template could say so.
