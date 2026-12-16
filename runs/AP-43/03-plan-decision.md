---
ticket: AP-43
stage: plan-decision
role: decider
result: approved-with-conditions
commit: 0f8cff184ffa0e9fa9a056394f6daaecc1d1b692
model: opus
tokens_out: total 90322
started: 2026-12-16
ended: 2026-12-16
---

## Summary

Approved with eleven conditions. Each Definition-of-Done item can be proven before the merge by stub and synthetic
tests, so nothing has to move out of the ticket. Four of the plan's checks are too narrow, though: the F4 refusal looks
for folders known to be bad, the README check runs a hand-picked list of commands, the downtime count reads only the
first outage, and the stand-in copies the live show's pid files. The plan also hands F8 and the "README in order" claim
to AP-24, which will never run the cutover. No real test show is needed. The hardcoded lab name goes to AP-24.

## What was done

Read the proposal `runs/AP-43/01-plan.md` and `runs/AP-43/02-compliance-plan.md`. Checked them against the ticket,
F1 to F9 in `runs/AP-42/01-plan.md`, `runs/AP-42/04-deploy.md`, `runs/AP-22/25-deploy.md`, `infra/prod-server/README.md`,
`infra/prod-server/show-checkout` and its tests, `services/runner/show`, `.claude/hooks/show_checkout.py`,
`.claude/settings.json`, `.github/workflows/ci.yml`, board ticket AP-24, and the first paragraph of the `finish` skill.
I wrote nothing in the proposal and ran nothing against the live show.

## Evidence

- **The stand-in as planned would reach the live agent.** `services/runner/show` `think` calls
  `stop_process agent agent/agent.py`. That function reads `$results/agent.pid` and runs `kill` on that number when the
  process's command line contains `agent/agent.py` (show, lines 71 to 80). The plan's stand-in uses "a copied `results`
  folder". A copy of the live folder brings the live `agent.pid` with it, so `show think 0` in the scratch clone would
  end the live agent whenever one is thinking. The same holds for `page.pid` and `show stop`.
- **Some README commands outside F2 and F6 print a home path.** Examples: `ls -d ~/work/agent-percent/services/runner/results`
  (the shell expands `~` before `ls` prints it), `git -C ~/work/agent-percent worktree list`, and
  `tr '\0' ' ' < /proc/$(cat .../page.pid)/cmdline`, whose output starts `python3` and an absolute path in the home folder. The README comments show
  `~`, but the commands print the absolute path. A check that runs only the commands someone listed by hand misses
  these. Item 3 of the Definition of Done says "nothing".
- **The cutover will not run again on this server.** `show-checkout --move-from` refuses once the clone has results
  ("the move is done once", show-checkout lines 109 to 110). AP-42's deploy already did the move. AP-24 is about a
  deploy command, health checks and rollback, and nothing in its Definition of Done runs the cutover or a hook. So the
  plan's two deferrals to AP-24 point at work no one will do: "these README steps [are] first proven on the real
  service" there, and "whether the loaded hook refuses is seen at AP-24's deploy". Until AP-24 exists, every deploy
  (AP-22's was one) uses `show-checkout`'s deploy path together with the README's probe, downtime and results checks.
  These are the parts that will run on the live service again.
- **F8 can be proven here.** The hook reads `AGENT_PERCENT_SHOW_CHECKOUT` or any clone marked
  `agent-percent.checkout=show` (`.claude/hooks/show_checkout.py`, `default_place`, `marked`). The command in
  `.claude/settings.json` takes its path from `CLAUDE_PROJECT_DIR`. A temporary marked clone and a checkout of `31feace`
  in the scratch folder are enough, with no live path involved.
- **The downtime count has more failure modes than the plan tests.** AP-42's probe log has `URLError 502` samples
  (`runs/AP-42/04-deploy.md` line 204), and that move ran at 00:14, so a log can cross midnight. The plan's rule "first
  failed sample to the next good one" undercounts when the page goes down more than once, for example on a restart
  loop.
- **The hardcoded lab name.** `show-checkout` lines 58, 81, 84 and 88 name `agent-percent-lab`, while `show` reads
  `LAB_NAME` (show line 23). In `test_show_checkout.py` Docker is a stub, so the name can do no harm in any test the
  plan runs.
- `git merge-base --is-ancestor 31feace base` exits 0, so F9's literal is on `main`. CI runs
  `infra/prod-server/test_show_checkout.py` by name (`ci.yml` line 26). A new test file runs in CI only when it is
  added to that list.

## Decisions and open points

**Decision: approved with conditions.** The plan covers every fault and turns each Definition-of-Done item into a check
with a named broken version. All of it is cheap: tests that take seconds, no Docker, no image build. The conditions below
close the gaps. The build record shows each one, and the reviewer checks them.

1. **F4 allows what is known to be good and refuses the rest.** Without `--move-from`, the deploy path goes on only
   when the clone has `services/runner/results`, or when an explicit flag says to start from nothing (for a fresh
   server, AP-23). The plan instead searches for "another results folder" at guessed paths, which is a list of bad
   places and is dropped. The refusal comes before the image build and before any `systemctl` call. The plan states
   what this does not stop: results that exist but are wrong (`results-check` covers that) and a shell command that
   deletes them (AP-23 covers that). Tests:
   - refusal: a broken version without the check must fail because `stop` is seen;
   - the clone has results: the deploy goes on;
   - the flag is given: the deploy goes on.
2. **F5's test checks which commit the hint names.** For the `--move-from` case, the test asserts that the commit in
   the hint is not the commit just started. A test that only matches the wording is not enough. The old line is the
   broken version for both cases.
3. **The README check reads its commands from the README.** `test_readme_commands.py` takes every command line from the
   README's code blocks. Each line is either run against the stubs with a test `HOME` and a test name, or appears on an
   explicit list with the reason it prints neither. A line in neither group fails the test. The commands listed under
   Evidence are fixed (for example `sed "s#$HOME#~#g"` or a relative form), or the record explains why each is not a
   fault. Broken versions:
   - one that is already in the plan;
   - a README line `ls -d ~/work/...` added back, which must fail;
   - a new unlisted command, which must fail.
4. **Compliance points 1 to 4 of `02-compliance-plan.md` bind the build as written.** That includes the failing-curl
   stub that prints the test name, which must be seen to fail when curl's error output is not hidden.
5. **`downtime` counts every outage and says when it cannot.** It counts from the first failed sample to the first good
   sample after the last failed one, or adds up the separate periods; the build states which. A log that ends while the
   page is down exits non-zero with "still down", and the record of a log that crosses midnight is correct. Test cases:
   a 2 s hang, a `502`, a `000`, two separate outages, a log ending down, and a log crossing midnight. Broken versions:
   `grep -c ' 000$'`, and the plan's "first failed to next good" rule, which the two-outage case must catch.
6. **The stand-in cannot reach the live show.** Its results folder is synthetic, or a copy with no `*.pid` file. Before
   `show think 0`, the record shows that the stand-in holds no pid file. The stand-in sets:
   - `HOME` to a temporary folder holding a test env file, so the real `~/show.env` is never read;
   - `AGENT_PERCENT_PORT` to the stand-in's port, never 8018;
   - `LAB_NAME=agent-percent-lab-t43`.

   `show think 0` is ended through its own pid file. `show-checkout` is not run for real. Before and after the stand-in,
   the record writes read-only values, which must be equal: `systemctl --user is-active agent-percent-show`, the live
   `page.pid`, and `docker container inspect -f '{{.State.StartedAt}}' agent-percent-lab`. The record also says that
   F1's stand-in proves only the `agent.pid` command line, since no lab answers there.
7. **F8 is proven in this ticket, not at AP-24.** Run the exact `show_checkout.py` command from `.claude/settings.json`
   in the stand-in, with `AGENT_PERCENT_SHOW_CHECKOUT` pointing at a temporary marked clone, and an Edit of a file in
   that clone as input. With `CLAUDE_PROJECT_DIR` at a checkout of `31feace` it must exit 0 (the hook is missing); at the
   build commit it must exit 2. The README carries the same command and exit codes. The sentence deferring F8 to AP-24
   is removed from the plan's intent.
8. **The README tells the truth about the cutover.** The cutover section says it ran once (AP-42,
   `runs/AP-42/04-deploy.md`) and is not repeated on this server, because `show-checkout` refuses a second move. Its
   commands are kept, corrected, as the record of the move and for a new server (AP-23). The build record says what was
   proven: the corrected commands, run in README order against a stand-in. The procedure on a live service is not
   proven again, and no ticket claims to prove it.
9. **Live use of the reusable checks moves to AP-24, word for word.** Before the build, a commit of its own adds this
   item to AP-24's Definition of Done: "The deploy uses AP-43's `public-check`, `downtime` and `results-check` and the
   hints of `show-checkout` that print no public name or home path, or replaces each with a reason in its record, and
   the first deploy record shows their output against the live show." Any deploy through `show-checkout` before AP-24
   uses these checks too, and its record shows their output.
10. **The hardcoded lab name is not fixed here; it moves to AP-24.** The same commit adds this item to AP-24's
    Definition of Done: "The deploy command builds, removes and inspects only the lab named by the show's own settings,
    so that a test deploy beside the show (another checkout, page port and `LAB_NAME`) never touches
    `agent-percent-lab`; a check with a test name was seen to fail." The reasons it goes there:
    - AP-24 replaces `show-checkout`;
    - the right source for the name is a design question for that command: the unit's environment, read without
      printing `~/show.env`, or the shell's;
    - no item of this ticket needs the fix, and the stubs make the name harmless in its tests.

    In this ticket, `show-checkout`'s header gets one sentence: the script always acts on the lab `agent-percent-lab`
    and the page port it is given, and is never run outside the show's own checkout while that holds.
11. **The new tests run in CI.** `.github/workflows/ci.yml` lists the new test files, and a CI run on the branch shows
    them. The build record has each broken version's failing output.

**The plan's open question: a real test show is not needed.** No item of the Definition of Done is about a running
show. The changes are text, scripts that read files, and the refusal and hint logic of `show-checkout`, all of which the
stubs exercise. A test show would first need the lab-name change that condition 10 puts in AP-24. It would also need an
image build and up to 420 s for a first film on a shared server with 2 cores and 3 GB. It would prove the cutover,
which never runs on this server again.

**Plan F1 and F9** are accepted as written. F9's literal `31feace` was checked against `main` above.

**Non-binding point for the build:** `--lines=0` hides the name, but it also hides the reason a start failed. If the
hint can filter out only `show start`'s address line, and a test against a stub journal holding the name shows that,
the hint stays useful. Otherwise the README should say where the reason can be read without printing the name.

## Workflow observations

- The plan pushed two proofs to a ticket that does not hold them (F8, and the README in order, to AP-24). The `finish`
  skill moves an unprovable item "word for word to a follow-up ticket before the build". The same discipline should
  apply to a plan's proof claims, not only to Definition-of-Done items. This is for the retro.
- A stand-in made by copying a live results folder carries live pid files. A pid file is a handle to a live process,
  and a scratch copy of it is not harmless. This is worth one line in the tester's or the developer's guidance.
