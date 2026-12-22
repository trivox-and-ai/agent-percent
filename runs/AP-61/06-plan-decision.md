---
ticket: AP-61
stage: plan-decision
role: decider
result: approved-with-conditions
commit: dcadf89df922114f098d5b1642bbca08bcd36f02
model: opus
tokens_out: total 102041
started: 2026-12-18
ended: 2026-12-18
---

## Summary

Approved, with twelve conditions. The plan's way (a fetcher on its own timer lays the branch and pull-request columns
over `main`'s board, fixed words only) is the right one of the three, for the plan's reasons. Two things in it are
wrong and are changed here:

- **The 30-minute grace after a merge is too short.** A running deploy can hold the lock for 4200 s (L1), so a merged
  ticket could fall back to backlog before its merge is live. The grace becomes 90 minutes (ruling 3).
- **The page would still not show the maintainer's words.** The Lab list renders both in progress and in review as the
  same words, "in work" (`services/web/live/index.html`, `labState`). Every check in the plan asserts on the JSON of
  `/board`, so all of them could pass while the page still cannot tell in progress from in review. The row must name
  the column, and a check under `node` must prove it (condition 6).

The deploy also needs two changes the plan did not name, so that a test install cannot touch the live state folder
(condition 5).

**What the maintainer must do:** nothing is required for AP-61. One question is asked of the maintainer (request A):
should a ticket's branch be pushed when it moves to in progress? Without that, "in progress" will rarely be seen on the
page. Neither the build nor the merge waits for the answer.

## The proposal

`runs/AP-61/04-plan.md` (planner, at 9a4be2e, committed as dcadf89). I read it with the ticket
(`board/backlog/005-AP-61.md`), `admin/sessions/2026-12-17-board-status-lag.md`, `docs/workflow.md`, `RULES.md`,
`CLAUDE.md`, the four hooks in `.claude/hooks/`, and these parts of the code, in ranges:

- `infra/prod-server/deploy`: `UNIT_FILES`, `TIMERS`, `NOTHING`, `changed_groups`, `Settings`, `live_paths`, `render`,
  `install_units` and the enabling of the timers;
- `infra/prod-server/README.md`: L1 and L2;
- `infra/monitor/`: the monitor's units and its `state_folder()`;
- `services/web/live/board.py` (`CACHE`, `_run`) and the Lab script in `services/web/live/index.html` (lines 178 to 280);
- the `finish` skill, where it moves and pushes.

The compliance look runs in parallel and is not read here. Its conditions bind beside these.

## Rulings

### 1. The show restart at the merge (open question 1)

**Accepted: one show restart, and the units stay in `infra/prod-server/`.** A new `.service` or `.timer` under
`infra/prod-server/` makes `changed_groups` give the *show* group, so the deploy restarts the show once. That runs with
the stand-in, waits for an idea under way (L3), and builds nothing because the lab does not change. The alternative was
a folder the deploy treats like `infra/monitor/`. It would change `changed_groups`, whose rule is "more, never less"
(L2), so that a unit change restarts less. That is a change to a deploy guard made for one ticket's convenience, and it
is refused. The cost is about a minute of stand-in, once.

**When to merge** (condition 8): when nobody holds the heavy slot, no pause by the maintainer is in force, and the
deploy's last result is not `held`. The merging session records all three in the finish record. No agent starts the
deploy: the timer takes the merge.

### 2. Branches that have no pull request (open question 2)

**They count, for 7 days after their head commit.** "From the push" needs them: a ticket's branch is pushed before its
pull request is opened (`finish` step 1). An abandoned pushed branch would otherwise show its ticket as in work forever.
Deleting that branch would be the only remedy, and deleting public content is the maintainer's decision (`RULES.md` §4).
The head commit's committer time is already in the blob-less fetch. A time more than 5 minutes in the future makes the
branch count as nothing. The 7 days do not touch the 15-minute bound, which concerns moves and closures. A branch with
a pull request is governed by the pull request's state, not by its age (condition 2).

### 3. The grace after a merge (open question 3)

**90 minutes, not 30.** The grace only matters before the merge is live. Once the page's checkout has the merge, `main`
says `done` and rule 1 of the plan wins on its own. So the grace has to cover the deploy's worst lag:

- a running deploy holds the lock for up to 4200 s (70 min, L1);
- then the 5-minute poll;
- then the deploy itself, about 10 minutes.

That is about 85 minutes. At 30 minutes, a merged ticket would drop back to backlog for up to an hour whenever a long
deploy runs, and the page would show a column that is neither `main`'s nor the branch's last word, with no lag
sentence. If a deploy fails or rolls back, the ticket shows in review for at most 90 minutes. That is true: the merge is
not live. The DoD's 15-minute item covers pull requests closed *without* a merge and deleted branches, so the longer
grace does not affect it (condition 1).

### 4. GitHub's API without a login (open question 4)

**This raises no doubt about the platform's terms, so it is not a §4 item and no request is filed.** The REST interface
is documented for use without a login, and it is used here within its published limit, with no account and no
credential. The repository is public, and the deploy already reads it the same way over https. Two things follow:

- **The command hook.** `private_data.py` denies an agent's `curl` or `wget` to GitHub's API, "so that what is sent can
  be checked". The hook covers what agents type. It does not cover a service under a timer. The fetcher does not loosen
  it, because the property the hook protects is proven another way: every request is a GET built from one fixed
  template, with no body, no `Authorization` header and a fixed User-Agent, and check G asserts all of this. No agent
  calls the real API or fetches the real remote from a shell during the build or the tests. The tests use loopback and
  `file://`, as the plan says (condition 4).
- **The limit.** The plan's worst case of about 60 calls an hour is the whole of the address's limit. The extra `head=`
  calls are capped at 1 per run, so the worst case is 36 an hour. A candidate that is still unsettled counts as nothing
  and never as "no pull request". A 403 or 429 gives `ok: false` and the lag sentence (condition 3).

### 5. c6ce2f2 versus `main` (open question 5)

**Accepted, and done literally as well.** The reviewer's note was true before PR #55 merged. Since then c6ce2f2 is an
ancestor of `main` (9a4be2e; `git merge-base --is-ancestor c6ce2f2 base` succeeds). It is not on the first-parent line,
because it arrived inside the merge. `git diff c6ce2f2 base -- tools services infra` is empty. Check A runs at dcadf89
as planned. It also runs once in a scratch worktree of c6ce2f2 itself, with only the new test and fixture files added.
That costs seconds and makes the DoD's words literally true (condition 7).

### 6. The workflow note: push the branch when the ticket moves to in progress?

**Yes, that is needed for the maintainer's words. It is a new rule, so it goes to the maintainer (request A), and
AP-61 does not wait.** Today the `finish` skill moves a ticket to `in-review` and only then pushes (step 1). The move to
`in-progress` is committed at the start of the build and reaches the remote only underneath the in-review move. So
after AP-61, "in review" will show within 15 minutes, but "in progress" will almost never show. That is what the
maintainer reported: the list "never shows a ticket in progress".

One push right after the move would publish only:

- the plan-stage records, which compliance's plan look has already cleared;
- the move itself.

Later build commits stay local until `finish`. This is not a merge and loosens no gate. But it adds a step to the build
stage, and a new rule belongs to the admin dialogue (`docs/workflow.md`, "Changing the rules"). If the maintainer
agrees, the supervisor writes it into the skill or `/run`. AP-61's DoD is met as worded either way: it measures "from
the push".

### 7. Do the checks prove the maintainer's words as they would see them on the live page?

**Not as planned. With conditions 6, 11 and 12, they do.**

- **The visible words.** The maintainer looks at the Lab list, not at `/board`'s JSON. The list says "in work" for both
  columns, so the ticket's expected result ("each of the four shows the column its latest board move gave it: in
  progress or in review") is not visible even when the JSON is right. Condition 6 makes the row say "in progress" or
  "in review", and proves it under `node`.
- **The live check.** B(iii) is the only check on the live page, and it reads JSON. Condition 11 has it render the live
  answer through the Lab script as well.
- **In progress.** Until request A is answered, in progress will rarely be seen live. Condition 12 has the tester say so
  plainly, instead of calling the report fixed.

## Requests for the maintainer (text for the coordinator to file)

**A. `admin/requests/2026-12-18-push-at-in-progress.md`** (a question, not a §4 item; blocks nothing)

> **Should a ticket's branch be pushed as soon as the ticket moves to in progress?** AP-61 makes the live board show
> the column of a ticket's pushed branch within 15 minutes. Today a branch is pushed only at the `finish` step, after
> it has already moved to in review. So the page will show "in review" for tickets being checked, but it will almost
> never show "in progress" for tickets being built. That is the half of your report of 2026-12-17 that AP-61 alone does
> not fix. The proposed rule: right after `board.py move <KEY> in-progress`, the build pushes its branch once. That
> commit holds only the plan records, which compliance has already cleared, and the move. Later build commits are
> pushed at `finish`, as now. Cost: no money; one push per ticket. Risk: an unfinished ticket's plan is public a few
> hours earlier. The plan is public at the merge anyway. What waits: nothing. AP-61 is built and merged either way.
> Cheapest alternative: keep things as they are, and accept that "in progress" shows only for a branch that happens to
> be pushed early (`runs/AP-61/06-plan-decision.md`, ruling 6).

## Conditions (numbered; T = for the tester)

1. **The grace after a merge is 90 minutes** (ruling 3). Check C's cases become: merged 31 minutes ago and not live →
   in review; merged 91 minutes ago and not live → `main`'s column; merged and live (`main` says `done`) → done. The
   broken version "grace 30 min" fails the first case.
2. **A branch without a pull request counts for 7 days after its head commit's committer time** (ruling 2). A time
   more than 5 minutes in the future counts as nothing. Check C gets three cases: 6 days → counts; 8 days → `main`'s
   column; future → `main`'s column. Each is seen to fail with the limit removed.
3. **Pull request state is never guessed.** At most 1 `head=` call per run, so at most 36 calls an hour in all. A
   candidate absent from a full page of closed pull requests and not settled in this run counts as nothing. A `head.repo`
   that is null counts as not this repository. Check C covers both; check E covers a 429 the same way as a 403.
4. **Every request has one fixed shape** (ruling 4): GET only, no body, URL from the one template, a fixed User-Agent
   `agent-percent-board-status` (no host name, no address, no version of anything local), and no `Authorization`
   header. Check G asserts this statically, and also on the loopback fake API, which records the method, the headers and
   the body length of every request it gets. No agent sends a request to the real API or fetches the real remote from a
   shell during the build or the tests.
5. **A test install never touches the live state folder.**
   - `Settings` reads `AGENT_PERCENT_BOARD_STATE`.
   - `render` adds it to every `[Service]` when it is set, so that the timer's unit and the page's unit read the same
     folder.
   - `live_paths()` is false when it is set.
   - The rename in `render` covers `board-status` beside `show|page|updating|deploy|monitor`.
   - A `test_deploy.py` case installs under a test prefix. It asserts that no rendered unit names the live state folder
     or a live unit name, and it is seen to fail with the setting dropped from `extra`.
6. **The row names the column.** In the Lab script, `labState` says "in progress" or "in review" instead of "in work".
   The `b-work` class stays. The change in `index.html` is limited to that and to the lag sentence, so that AP-60's work
   on the list's look meets a small change. A `node` check (AP-28's harness) renders AP-1 and AP-2 from the overlaid
   `/board` answer and finds "in progress" and "in review" in the row text. It is seen to fail on the script as it is at
   dcadf89. Propagation adds a comment on AP-60 that names this change.
7. **Check A also runs at c6ce2f2 itself** (ruling 5), in a scratch worktree with only the new test and fixture files
   added. The build record gives that commit's hash, the failing output and the empty `git diff c6ce2f2 dcadf89 -- tools
   services infra`.
8. **Placing the merge** (ruling 1). Merge only when nobody holds the heavy slot, no pause by the maintainer is in
   force, and the deploy's last result is not `held`. The finish record states all three, with the time. No agent starts
   the deploy, restarts the show, or enables the timer by hand: the timer's deploy installs it. If the deploy does not
   take the merge within its L1 bound, a Bug is filed. It is not fixed by hand.
9. **The decision file binds the numbers.** `docs/decisions/2026-12-18-board-columns-from-pushed-branches.md` states:
   the rule for a shown column, the 90-minute grace, the 7 days for a branch without a pull request, the closed
   vocabulary, and the use of GitHub's API without a login with its cap, each with its reason. `STATUS.md` records
   request A as open.
10. **(T) The tester repeats checks A to G in its own clone** and applies at least the broken versions of C (`done`
    passed as done, the grace at 30 minutes, the 7-day limit removed) and of D (the fetch without `--filter=blob:none`)
    itself. It does not take `seen_to_fail.py`'s output on trust. It confirms, by `git cat-file --batch-all-objects
    --batch-check` in its own fixture store, that no blob is present, and it confirms condition 5's case.
11. **(T) DoD item 2 is judged as the maintainer sees it.** After the deploy, B(iii) is done on the first pushed move to
    in review, by any ticket, with read-only commands only:
    - read loopback `/board`;
    - run the Lab script under `node` over that answer;
    - record the time from the pushed commit to the row saying "in review".

    It goes into the deploy-stage record. Above 15 minutes, or with no such move within 48 hours of the deploy, a Bug is
    filed and linked from AP-61. A browser screenshot is not required, because it is heavy.
12. **(T) The tester states plainly what is still not seen.** Until request A is answered, the record says that "in
    progress" shows on the live page only for a branch pushed before it moves to in review. It does not record the
    maintainer's report as fully answered. The DoD items are ticked on their own wording.

## What would make me revisit

- The maintainer answers request A with "yes". Then the supervisor's change to the skill, not AP-61, carries it. This
  decision only needs a look if that change moves the push to before compliance's plan look.
- GitHub changes its limit or its terms for use without a login, or a 403 or 429 shows up in more than one run in ten
  over a day. Then the fetcher's cadence or its source is looked at again.
- AP-60 merges first and changes `labState`. Condition 6 then applies to the merged function, and its check is written
  against that.
- A deploy's lag is ever measured above 85 minutes. The grace in condition 1 is then too short.
