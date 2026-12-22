# Runner

**Runs on:** the production server. **Status:** a prototype (AP-18). `show start` runs the lab
(`lab/`, in a container without network), the agent that invents the speedrun (`agent/`) and the page a viewer sees
(`services/web/live/`, listening on the loopback address only; viewers come through the VPN's public-address service, `docs/decisions/2026-12-15-the-first-server.md`); `show` alone lists the other commands. `proof/` is the proof of AP-1.
The lab films each new best attempt once, off-line and without a screen, behind a guard on what the engine is given,
and replays the kept frames only while a page is open (AP-22); `measure` reads what it costs, without changing anything.
A first start, or one after `show forget`, serves the page only once the first film is stored (a few minutes).
When the deploy has installed the page's own unit (AP-24), `show start` restarts that unit instead of starting the page
itself, and `show stop` stops it; while `results/updating` exists the agent ends its idea with "Cut off by an update."
and the page's address is answered by the deploy's stand-in (`infra/prod-server/README.md`).

The speedrun lab: starts and drives the game from code, times attempts by the category's rule, runs batches of route experiments, and keeps the ledger of attempts and records that the overlay, the studio and the website read. Models plan experiments and read summaries; attempts themselves never go through a model.

**How far an attempt got (AP-55).** An attempt is judged by the keys it took and then by `left`, the length in map units of
the way that a walking player still has to the next goal; less is better. `lab/lab.py` measures it in up to two steps:

- with the switch groups that the way needs opened, `USED = [3, 17, 32, 34]`: `left` is the length, at most 49999;
- with no such way, once more with every group of the level opened, plus the offset `CLOSED = 50000`: `left` is 50000 to
  99998, so a way through doors that were not opened never beats a real one. A `left` of 53341 is such a way of 3341 units;
- `NO_WAY = 99999` means that there is no way even with every group opened. Opening every group can also cut a way, because
  a group that is not a door is lowered: from the start to the blue key there is a way with `USED` and none with all.

Lengths beyond a cap count as the cap. `python3 services/runner/ways.py groups` finds the groups on the real level, and
`python3 services/runner/ways.py check` compares the judge with the one before AP-55; each runs in a throwaway container
without network, from the lab image that is there, and never touches the public lab. The agent measures its best attempt
again at every start, so a change of the measure needs no change to `best.json`. `seen_to_fail_judge.py` holds the broken
versions of these checks.

**When the agent is stuck, and what it does then (AP-52).** Code decides both from `results/ideas.jsonl` before every
idea, never the model (`agent/agent.py`):

- **Stuck** when the last `STUCK_IDEAS = 10` finished ideas brought no better attempt, and at least `WALL_IDEAS = 5` of
  them ended, with the most keys of the ten, within `WALL_RADIUS = 256` map units of one place: the wall. Ideas that were
  given up count neither way. 10 is above the 7 ideas in a row without a better one seen in normal progress.
- **Out of the wall** with a better attempt, a stop with more keys than the wall, or a new place of death: more than 256
  units from the wall and further along by the judge's order (`[keys, -left]`), so a `left` in a higher band is never
  further. Ideas recorded before AP-55's deploy carry the old measure's `left`.
- **The search while stuck** goes through three modes, `MODE_IDEAS = 3` ideas each; a mode ends at once when an idea ends
  as an idea of the spell already ended (the same keys, the same kind of end and order, in the same square of
  `CELL = 128` units). `again` first flies once more, without a model, the `REFLIES = 3` finished attempts that got
  furthest (one the judge finds better becomes the best, in `best.json`, and an idea of its own with 0 tokens), then
  changes the one that got furthest. `back` replaces the best route from `STEP_BACK = 10` orders before the wall on, 10
  more at each round, back to the order of the last key taken. `around` asks the map for a way from before the wall to
  the next goal, with the lab's `USED` first and every group only when there is none, and gives at most `WAY_CAP = 300`
  characters of it to the model. The modes are counted over the whole history, so a new run goes on where the last
  one stopped. The prompts get a `STUCK` block of at most `STUCK_CAP = 600` characters; the page says in one line under
  the goals where the agent is stuck and what it tries now (story events `stuck` and `unstuck`), and the map rings the
  place.
- **No repeats.** Before a route is flown, it is compared with every finished idea that died or stood still: when its
  orders up to that order are the same, the lab would stop it there again, so the model is asked once more; when all
  three answers repeat, the idea is given up without an attempt. A route that ran out of orders, did not leave the level
  or finished is never a reason to refuse, and a route that asks for a longer search than the idea it repeats is flown,
  since the search is random. This is a list of what is known to fail, on purpose: it filters cost and is no gate of
  safety, a repeat it misses costs one idea and no harm, and the two exceptions keep it from refusing a route that could
  get through.
- **The cost of a run.** Each idea has `run`, the number of its start (one above the largest in the history, not a
  time), and the `rest` event at the end of a run carries that run's `tokens`, `uncounted`, `ideas`, `better`,
  `new_places`, `stuck` (ideas made while stuck) and `modes`.

**Where the public show runs from (AP-41).** The public show (page port 8018, lab container `agent-percent-lab`) runs only
from the show's own checkout of `main` (`infra/prod-server/README.md`). `guard` refuses `show start` and `show think`
anywhere else, in plain words: from a development checkout or a worktree, with a local change (ignored files such as
`results/` do not count), or at a commit that is not on `origin/main` (an older one is allowed, for a rollback).
`show check` prints the verdict and starts nothing. `show stop` and `show forget` always stop what their own checkout
started, but remove the public lab only from the show's checkout; elsewhere they leave it running and say so. A test
show beside the public one runs from any checkout when both `AGENT_PERCENT_PORT` (not 8018) and `LAB_NAME` (not
`agent-percent-lab`) are set; with only one of them it is refused, since it could take the public page or remove the
public lab. Each is taken in one strict form only, and any other spelling is refused: the port as digits
without a leading zero (`serve.py` reads it the same way), the lab as `agent-percent-lab-` and lowercase letters, digits
and dashes. A test show's films stay in its checkout's `services/runner/results/`, and `show forget` only renames that
folder. Whoever ran the test show deletes that folder and every `results-*` beside it once its record has the counts,
and the record says so. A clone made only for the run is deleted whole (AP-52 retro).
