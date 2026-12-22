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
and dashes.
