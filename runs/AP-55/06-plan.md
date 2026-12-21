---
ticket: AP-55
stage: plan
role: developer
result: done
commit: 3d0bbc55f4826a4d8d56a17de98d75e631f5375e
model: opus
tokens_out: total 213579
started: 2026-12-21
ended: 2026-12-21
---

## Summary

One function in `services/runner/lab/lab.py` changes: `USED` gets the missing switch group, and a place with no way is
measured again with every group opened, plus 50000, so 99999 is left for "no way at all". Nothing else that runs live
changes, and `best.json` needs no migration. The merge need not wait for AP-57: the deploy builds the image before it
stops the page. Heavy: one committed container command (minutes, estimated) and the group script (about ten minutes, estimated).

## What was done

Read: the ticket, `.claude/skills/finish/SKILL.md` (the plan is checked against its first paragraph below), the workflow,
the lab, the agent, the runner's tests, the deploy and the monitor on `main`, AP-52's plan and decision, and AP-57's
branch. Read only: the live show's results, the disk and image sizes. No container was started and no way was
searched on the real level; AP-52's lengths and times are quoted as claims.

### The design

In `lab/lab.py` (the values of `USED` come from the group script; expected as shown):

```python
USED = [3, 17, 32, 34]
CLOSED = 50000  # added to a way that goes through a group which is not in USED
NO_WAY = 99999

    def far(self, keys, place, goal):
        every = frozenset(tag for *_, tag, _, _ in self.level.lines if tag)
        for opened, offset, most in ((frozenset(USED), 0, CLOSED - 1), (every, CLOSED, NO_WAY - 1)):
            if (keys, opened) not in self.ways:
                self.ways[keys, opened] = self.level.walker(keys, opened)
            left, _ = self.ways[keys, opened].way(place, goal)
            if left is not None:
                return min(offset + left, most)
        return NO_WAY
```

`judge` ends with `return reached, self.far(keys, places[-1][:2], GOALS[len(reached)][1])`. `try_route` is unchanged.

**Offset and caps.** The bands are 0 to 49999 (a way with `USED`), 50000 to 99998 (fall-back), 99999 (none). The offset
must stay below 99999, or an attempt with no way would beat a fall-back, so "a very large offset" is no option. That no
real way exceeds the offset is not proven for the level: the longest known way is 6024 units (AP-52's claim) and the
largest `left` below 99999 in the live history is 5813, both about an eighth of it. The two `min` calls therefore
guarantee the order whatever the level holds. Their price is that two ways of 49999 units or more would tie.

**Who reads the number.**

| Reader | What it does with 50000 or more |
|---|---|
| `score`, `against` | `[2, -53341]`: compared as lists of integers, same shape |
| `out/<n>.json`, `story.jsonl`, `best.json`, `ideas.jsonl` (`left`, `before`, `result`) | a plain integer, as 99999 is today |
| live page (`index.html`) | does not show an attempt's `left`; its only `.left` is a search's seconds |
| `infra/prod-server/results-check` | reads the best attempt's identity, not `left` or `score` |
| the model's prompt (`describe`, `ideas.jsonl` texts) | "About 53341 units of way left": misleading, as "99999" is today; open question 3 |

**Cost of the second walk.** Only an attempt with no way under `USED` pays it. AP-52 claims 14.7 s for a search that
finds nothing and 18.1 s for one of 6024 units, so about 30 to 33 s at worst (estimate; the build measures it). A
walker keeps the cells it has looked at, so later judgements with the same keys should be quicker. The agent does not
give up meanwhile: in the phase `judging`, `Agent.wait` asks only for the 2 s beat (limit `STALL`, 90 s), which a
thread of its own writes. The viewer sees that attempt's result some seconds later.

### Per Definition-of-Done item

| # | Files and change | Check before the merge | Broken version it is seen to fail on |
|---|---|---|---|
| 1 | new `services/runner/ways.py`, part `groups`; `USED` in `lab.py` | `python3 services/runner/ways.py groups`, once, by the builder; the output goes into the build record | the check of item 4 fails without group 32 (W2) |
| 2 | `lab.py`: `far`, `CLOSED`, `NO_WAY` | the light tests of item 3, and the fall-back case of item 4 on the real level | L1, L2, L4 to L8 |
| 3 | `test_show.py`, class `Lab`: stand-in level and walker, the real `judge`, and `try_route` for the comparison | `python3 services/runner/test_show.py Lab` | L1 fall-back removed, L2 offset removed, L3 comparison reversed |
| 4 | `ways.py`, part `check` | `python3 services/runner/ways.py check` | W1, W2 |
| 5 | `test_show.py`, class `Ideas`; `agent.py` is not changed | `python3 services/runner/test_show.py Ideas` | A1, A2 |
| 6 | `services/runner/README.md`, one paragraph: `USED`, the fall-back, 50000 and the caps, 99999, and the two `ways.py` commands | a light test reads the values from the README and compares them with the constants | R1 |
| 7 | none | `ways.py check` prints seconds for each judgement; copied into the record | none: a measurement |
| 8 | none | the disk command below, run by the tester, and again by the coordinator before `move done` | none: a reading |

Also a line in `CHANGELOG.md` and the state in `STATUS.md`.

### Broken versions

A new `services/runner/seen_to_fail_judge.py` applies each as an exact-text replacement that must occur once, in a
temporary copy, with `python3 -B` and `PYTHONDONTWRITEBYTECODE=1`. The unchanged copy must pass first. W1 and W2 run only
with its option `--container`.

| Row | Broken version | The case that must fail |
|---|---|---|
| L1 | the fall-back pass removed | way of 3341 with all groups only: expects 53341, gets 99999 |
| L2 | the offset set to 0 in the pass | a fall-back of 3341 must rank below a `USED` way of 6024 |
| L3 | `score > order["against"]` reversed | 3341 after 6024 must be better, and 6024 after 3341 not |
| L4 | no way at all returns `CLOSED` | expects 99999 |
| L5 | the cap on a `USED` way removed | a way of 60000 with `USED` must rank above any fall-back |
| L6 | the cap on a fall-back removed | a fall-back of 60000 must stay below 99999 |
| L7 | the two passes in the other order | a place with a `USED` way builds one walker, the one with `USED` |
| L8 | walkers kept by keys only | the second pass must use the walker with every group |
| A1 | `run()` takes the stored best before its first flight | the first `try` order has no `against` |
| A2 | `fly()` sends the stored score | the second `try` order's `against` is the first answer's score, not the stored `[2, -99999]` |
| R1 | the README names the old `USED` | the README test |
| C1, C2, C3 | `--network none` dropped; `:ro` dropped; the public lab's name used | a light test of the argument list that `ways.py` builds, one assertion each |
| W1 | the lab of c5001ea in place of the new one | `ways.py check --lab <folder>`: 99999 three times |
| W2 | 32 taken out of `USED`, fall-back kept | the lengths still fall, but are 50000 or more: `check` demands below 50000 |

### The container command: `services/runner/ways.py`

One file. Outside it builds the `docker run` line; inside it is the same text, given on standard input, so nothing but
the lab folder is mounted and no development script enters the image.

- The run: `--rm --interactive --pull never --network none --cap-drop ALL --security-opt no-new-privileges --cpus 1
  --memory 512m --pids-limit 64 --read-only --tmpfs /tmp`, the clone's `lab/` mounted `:ro`, a name of its own
  (`agent-percent-ways-<process number>`), and the existing lab image, never built or pulled. A missing image ends it
  with a plain sentence and exit 2.
- **`groups`**: with the blue and red keys, the way from (654,-2928) to the yellow key with 3, 17, 34 and with each
  other group added. Then the four legs (start to blue, blue to red, red to yellow, yellow to exit), each with the old
  `USED`, the new `USED` and every group. It prints group numbers and lengths only.
- **`check`**: first the old lab, taken from Git at `c5001ea8b874641dd8ba7480c76ae5dcfce3727c` into a temporary folder and
  mounted read-only: `judge` must give 99999 from all three places. Then the clone's lab: three lengths below 50000 that
  fall in the ticket's order. Then two forced cases through the same `judge`: the old `USED` with the fall-back (50000 to
  99998), and a goal put off the map (99999, both searches run to their end). Seconds per judgement and peak
  memory are printed. Exit 0 only when all of it holds. `--lab <folder>` replaces the clone's lab, for W1 and W2.
- **Clean-up**: `--rm` removes the container; the script removes its own by name on an error or Ctrl-C and deletes the
  temporary folder; if the script is killed, `timeout 1200` inside the container ends it and `--rm` still applies.
- **Estimates**, from AP-52's times: `check` about 3 minutes, at most 5; `groups` about 10 minutes (up to 34 searches);
  memory under 100 MB. The machine is loaded, so times may double. `groups` can outlast a command limit: run it
  detached, with its output and exit code in files in a scratch folder.

**CI.** The light tests go into `test_show.py`, which `ci.yml` already runs and `tools/check_ci_tests.py` already counts.
No new `test_*.py` file and no entry in `.github/ci-not-run.txt`. `ways.py` and `seen_to_fail_judge.py` are run by hand.

### Why the best is measured again without a migration

It is so. Every start makes a new `Agent`, whose `__init__` sets `self.best = self.last = None`. `run()` takes only the
route from the file, and `fly()` sends a score only when there is a best in memory:

```python
start = json.loads(kept.read_text())["route"]           # run()
if "error" in self.fly(start):                          # run(), the first flight
if self.best:                                           # fly()
    order["against"] = self.best["score"]
if self.best is None or result["better"]:               # fly(), after the answer
    self.best = result
```

The lab treats a missing `against` as better, so the answer of the new judge becomes the best. On the live show the
stored best is `[2, -99999]`, at (654,-2928). A deploy keeps `results/`, stops the agent and starts it again, so no
process carries the old score over. The file keeps its old `score` until a better attempt is found; no code reads it.

Two effects of the kept state, neither needing a change: old ideas keep `left` 99999 and `better: false` in the
history and in the model's prompt, and earlier attempts that got further (idea 57) are not flown again. AP-52 does that.

### The disk before the merge

`main` has no `deploy room`. The deploy's own check there is the function `held()`: the monitor's `allows-build`, then
free space of at least 3000 MB plus 1.5 lab images. `allows-build` looks for the hold marker in its own checkout, so in a clone
it always allows: the check must load the show's copy. **Marked: reads the show's checkout; it writes nothing there.**

```sh
python3 -B - <<'PY'
import importlib.machinery, importlib.util, os, pathlib
path = str(pathlib.Path.home() / "show/agent-percent/infra/prod-server/deploy")
loader = importlib.machinery.SourceFileLoader("deploy", path)
deploy = importlib.util.module_from_spec(importlib.util.spec_from_loader("deploy", loader))
loader.exec_module(deploy)
settings, disk = deploy.Settings(), os.statvfs(pathlib.Path.home())
free, total = (n * disk.f_frsize / 1e6 for n in (disk.f_bavail, disk.f_blocks))
image = deploy.image(settings)[2] / 1e6
critical = max(deploy.critical_free_gb() * 1000, total * 0.08)
after = free - image - 825
print("room check:", deploy.held(settings) or "no hold")
print(f"free {free:.0f}, image {image:.0f}, cache 825, after {after:.0f}, critical {critical:.0f} MB:",
      "merge" if after > critical else "wait")
PY
```

Figures in decimal MB. 825 is the cache that the full build of 2026-12-21 left (`docker system df`); 0.08 is the monitor's
`critical_percent = 92`. The estimate counts a whole second image and a whole new cache although they share layers,
so it is on the safe side. "wait", or any answer but "no hold", means the merge waits. If AP-57 is on `main` by then,
quote `~/show/agent-percent/infra/prod-server/deploy room` as the room check and keep the estimate.

### What the merge does on the live server

1. The timer takes the merge within ten minutes. `services/runner/lab/` changed, so the deploy asks `held()`, tags the
   present image `:previous` and builds the new one **while the old show runs**. With the present cache only the copy of
   the scripts is new (seconds, estimate).
2. It waits for a running idea (up to 10 minutes), then restarts the show. `show start` builds again and finds the
   deploy's layers in the cache. The stored film stays valid: its name and pins do not include `lab.py`.
3. The page is away for seconds: the show restarts recorded with a warm cache took 5 to 7 s.

**The 180 s of 2026-12-21 were another case.** That deploy did not change `lab/`, so it built nothing beforehand, and
`show start` built in full after the page had stopped, on an emptied cache. Here the deploy's build comes first even
when the cache is empty. AP-57's change to `show` protects later restarts, not this one.

**Undo.** A failed health check rolls back by itself to the last good commit and the `:previous` image. A fault that the
health check does not see is undone by a revert of the merge through a pull request; the deploy takes it like any
merge. Deploying the old commit by hand does not last, because the timer returns to the newest `main`. The results need
no undo: the old code also measures the best again at its start.

### Order of the build

1. `python3 tools/board.py move AP-55 in-progress`, after compliance and the decider.
2. Light: `ways.py`, `far`, the tests, the README, `seen_to_fail_judge.py`; run its light rows.
3. Heavy slot: `groups`; set `USED` from it; `check`; W1 and W2 with `seen_to_fail_judge.py --container`.
4. Build record with the outputs and seconds. The tester needs the heavy slot for `check`; the reviewer does not.
5. After the retro, right before `move done`: the disk command, its output in a record. The merge starts a deploy, which
   is heavy, so no other heavy job runs then.

## Evidence

- Disk command, run 2026-12-21 about 16:16 UTC: no hold; free 5193, total 39957, image 912, critical 3197 MB. The estimate
  is then 5193 - 912 - 825 = **3456 MB, 259 MB above the critical level**. Below 4934 MB free the merge waits.
- `docker system df`: build cache 824.8 MB, nearly all shared with the image. The image carries the tree of today's `lab/`.
- Live history: 119 ideas; 57 of them, numbers 40 to 119, hold both keys, and every one has `left` 99999. Idea 57 died at order
  140 at (1104,-1200), as AP-52 says.
- `deploys.json`: show restarts of 5 and 7 s with a cache, 180 s on 2026-12-21 at 15:00 UTC without one.
- `git diff --stat c5001ea HEAD -- services/runner`: tests and page scripts only, so the ticket's version still holds.

## Decisions and open points

**Checked against the first paragraph of the finish skill.** Limits: the measure stays below 99999 (L5, L6), at most two
searches per judgement (L7), and one container bounded by time, memory and processes. Files read by the new code: the lab
folder and Git by `ways.py`; the judge reads none. `ideas.jsonl` and `best.json` are read by unchanged code; their bad shapes
are AP-52's. No item needs a deploy to be proven. The pass rests on no estimate: the caps replace the unproven longest way,
and the times are only reported. The disk figure is measured again on the day.

**Risks**

- Adding 32 also changes the ways to the blue and red keys and to the exit. `groups` prints those legs.
- "Every group opened" is not always more open: the walker lowers every group that is not a door, also those that the
  game raises, which can make a pit. Such a place would get 99999 though a way exists. It could also raise an error in
  `Walker.open` for a sector without neighbours; AP-52's run with all groups suggests not, and `groups` shows it.
- The disk margin is 259 MB and the free space moves by hundreds of MB. If it is short, the merge waits.
- If the build cache is emptied first, the deploy needs the network and Debian's pinned versions (AP-59). A failed
  build switches nothing: the old show goes on.
- AP-57's branch also changes `test_show.py` and the runner's README, in other places. Whichever merges second merges `main` first.

**Left out:** AP-52's parts B, C and D; flying earlier attempts again; correcting old ideas; the prompt's wording; changes
to the walker, the search, the deploy or `show`; and the disk after the first deploy, which is AP-56's.

**Open questions for the decider**

1. Offset 50000 with the two caps, though the ticket asks only for an offset? Recommended: yes. Without them the order
   rests on a longest way that nobody has measured.
2. Does the merge wait for AP-57? Recommended: no. The deploy builds before it stops the page, and the disk command guards
   the room.
3. Should the model be told that a number of 50000 or more is a way through closed doors? Recommended: not here. With 32
   added it should be rare, and AP-52 rewrites the prompt.
4. What if `groups` finds another group than 32, several, or a leg that loses its way with the new `USED`? Recommended: the
   builder stops and brings the output back to the decider. A leg that only changes its length is recorded.
5. May the estimate count a full second image and a full cache? Recommended: yes. It is stricter than the likely cost, and
   if it blocks the merge for long, the decider may accept a measured figure instead.

**Differences from the ticket and AP-52's plan**

- The ticket says that every attempt since the red key scored the same. It is every attempt that held both keys: 57 of
  the 80 ideas from 40 to 119.
- AP-52's plan has no offset for the fall-back; its decider added it. This plan follows the ticket.
- AP-52's 32, the lengths 6024, 4547 and 3341, and its times are unchecked until the build runs `ways.py`.

## Workflow observations

- The ticket asks for the deploy's room check, but the command for it is only on AP-57's branch, and the monitor's
  `allows-build` answers "allowed" in any clone. A ticket that names a check should name its command on `main`.
