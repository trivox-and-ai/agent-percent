# Runner

**Runs on:** the production server. **Status:** a prototype (AP-18). `show start` runs the lab
(`lab/`, in a container without network), the agent that invents the speedrun (`agent/`) and the page a viewer sees
(`services/web/live/`, listening on the loopback address only; viewers come through the VPN's public-address service, `docs/decisions/2026-12-15-the-first-server.md`); `show` alone lists the other commands. `proof/` is the proof of AP-1.
The lab films each new best attempt once, off-line and without a screen, behind a guard on what the engine is given,
and replays the kept frames only while a page is open (AP-22); `measure` reads what it costs, without changing anything.
A first start, or one after `show forget`, serves the page only once the first film is stored (a few minutes).
`show start` does not build the lab image when the image already carries the lab tree of `HEAD` in its label `agent-percent.lab-tree` (AP-57): a start never depends on the build cache. Another label, none, or the tree `none` builds as before.

When the deploy has installed the page's own unit (AP-24), `show start` restarts that unit instead of starting the page
itself, and `show stop` stops it; while `results/updating` exists the agent ends its idea with "Cut off by an update."
and the page's address is answered by the deploy's stand-in (`infra/prod-server/README.md`).

The speedrun lab: starts and drives the game from code, times attempts by the category's rule, runs batches of route experiments, and keeps the ledger of attempts and records that the overlay, the studio and the website read. Models plan experiments and read summaries; attempts themselves never go through a model.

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
