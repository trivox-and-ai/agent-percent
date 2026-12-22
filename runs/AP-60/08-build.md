---
ticket: AP-60
stage: build
role: developer
result: blocked
commit: 5cb9efd635316fae39de05e66b624aecb4abf85f
model: opus
tokens_out: total 93345
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Blocked before anything was built: the decision's first revisit line came true. AP-25 merged with a different field
meaning from the one the plan and its conditions rest on: an agent carries a `work` list, the writer accepts 15 stages
(not the ten), and AP-25's stated reading names no agent unless `state` is `working`, against condition 4. AP-61's
`statuses` still fit the plan. The plan goes back to the decider; nothing was changed in the page or the tests.

## What was done

The first step the decision asks for (condition 1 and plan §5), and the two checks the `pm` added on 2026-12-22, made on
the branch head named above (`main` merged in). Read `RULES.md`, `CLAUDE.md`, the ticket and its comments,
`runs/AP-60/04-plan.md` to `07-pm.md`, AP-25's merged `tools/devstate.py`, `services/web/live/serve.py`
(`dev_state`, `/dev-state`), the `#dev` block of `services/web/live/index.html`, `runs/AP-25/07-build.md` (the
file's keys "for AP-32 and AP-60"), `services/web/live/board.py` and the Lab script's use of `status` and `statuses`.
No code was written, no test, server or browser was run, and the heavy slot was not used.

### (a) AP-25's fields as merged, against the plan

| What the plan assumed (§"Facts", §4, §5) | AP-25 as merged | Same meaning? |
|---|---|---|
| `/dev-state` answers `{age, state}`; fresh is `-5 <= age < 90` | Same (`dev_state()`; `DEV_STALE = 90` and `age >= -5` in `devRender`) | yes |
| AP-25's `devRead()` returns early on `updating`, then calls `devRender(answer)` | Same: `if (answer && answer.updating) return; devRender(answer);` | yes, the hook line fits |
| An `agents[]` entry at work has `ticket`, `stage` (and `title`, `action`, `since`, `next`, `expected`) of its own | An entry has `at_work` and `work`, a **list** of `{ticket, title, stage, action, since, next, expected}`; one role can hold several tickets at once (`work_of.setdefault(role, []).append(...)`) | **no**: the shape is per work item, not per agent. Not a rename that the `LAB_DEV` constant can absorb; `labWork`'s rule "every entry with `at_work === true` and `ticket === item.key`" has no `ticket` to compare |
| `stage` is one of the ten record stages; the page-side enum and condition 6's status table cover exactly these ten | `STAGES` has 15: the ten plus `architecture`, `design`, `test-intent`, `decision` and `close`; `begin` and `markers()` accept all 15, so any of them can reach the file | **no**: plan §5 names "a stage outside the record enum" as a change of meaning. Condition 6 asks for a ten-stage table that check C asserts "against the stages AP-25's writer accepts", which cannot both hold. The five new stages need a status word ("in progress" or "in review") that only the decider can give |
| `state: tokens` still shows the agents at work, with "waiting for tokens" (decision, question 5 and condition 4) | The writer keeps `at_work` and `work` while `state` is `tokens`, but AP-25's build record states the reading for AP-60: with `state` not `working`, "no agent is named" | **no**: AP-25's documented contract and condition 4 say opposite things for `tokens` |
| `name` is role-shaped `^[a-z][a-z0-9-]{0,39}$` | Writer's own `AGENT_NAME` is `[a-z][a-z0-9-]{0,30}`; roles from `ROLES`, plus `speedrun-agent` (at work with an empty `work` list) | yes; the page filter is wider than the writer's, which is safe |

### (b) The plan's reading of the board against AP-61

The plan reads the board side as `item.status` in `in-progress` or `in-review`. After AP-61, `/board` gives each
ticket's shown column in the same `status` field, taken from its pushed branch, with `statuses.source` (`branches` or
`main`) and an age at the top; the Lab script already turns `in-progress`/`in-review` into "in progress"/"in review"
and shows `LAB_LAG` when the source is `main`. The plan's rule still reads that field correctly. One fact in the plan
is out of date and changes nothing in the rule: "`main` never holds" a ticket in progress is no longer how the list
behaves, since the board now shows a pushed branch's column. **Fits.**

### The decision's other revisit lines

- AP-31 or AP-32 placing its view elsewhere: both are still in `board/backlog/`, unbuilt; the page has no
  `lab-views` and no matrix. Not come true.
- The fixture board's fit at 390 px without the frame scrolling: cannot be known before the build; not come true.

## Evidence

- `tools/devstate.py`: `STAGES = ("product-review", "architecture", "design", "test-intent", "plan",
  "compliance-plan", "plan-decision", "decision", "build", "compliance", "review", "test", "retro", "close", "deploy")`;
  `markers()` keeps a marker whose `stage in STAGES`; `state()` builds `work_of[role]` as a list and sets
  `agent["at_work"] = bool(agent["work"])`; `working` is computed before and apart from the `tokens` branch.
- `tools/tests/test_devstate.py` reads `agent["work"]` lists (for example `reviewer["work"]`, and
  `[work for agent in found["agents"] for work in agent["work"]]`).
- `runs/AP-25/07-build.md`, "The file's keys, for AP-32 and AP-60": "`work`, a list of `ticket`, `title`, `stage`,
  ..."; "with the file missing, stale ... or `state` not `working`, no agent is named"; "Stage enum: the 11 `stage:`
  values ... (`decision` is new since the plan) plus `architecture`, `design` and `test-intent`".
- `services/web/live/board.py`: `LINE` keeps `status`; `_statuses()` gives `{"source": "branches"|"main", "age"}`.
- `services/web/live/index.html`: `devRead()` and `devRender()` as quoted in (a); `LAB_LAG` and the
  `in-progress`/`in-review` words in the Lab script.
- `python3 tools/check_private.py files` was run before the commit (see the commit's hook).

## Decisions and open points

Nothing decided here: the builder does not decide a change of meaning (plan §5, condition 1). For the decider, the
questions this record leaves open:

1. **The `work` list.** Is a ticket in work when any `work` item of an `at_work` agent names it, with that item's
   stage? When one ticket has several items (several agents, or one agent at two stages), which stage is shown?
2. **The five extra stages.** Their status word: `architecture`, `design`, `test-intent` and `decision` read like
   "in progress" by the plan's own logic; `close` reads like `retro` ("in review"). Condition 6's table and check C
   then cover 15 stages, not ten.
3. **`tokens`.** Condition 4 against AP-25's stated reading. Either condition 4 stands and the AP-25 contract line is
   superseded for AP-60, or AP-60 names no agent outside `working`.

The heavy slot was not used and is free again for whoever the coordinator names.

## Workflow observations

- A plan decided against another ticket's approved plan, not its merged code, met three changes of meaning at the first
  look. A decided plan that names a dependency's field contract could name the dependency's build record as the place
  to recheck, since that record is where AP-25 wrote down the contract "for AP-32 and AP-60".
