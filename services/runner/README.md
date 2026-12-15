# Runner

**Runs on:** the production server. **Status:** a prototype (AP-18). `show start` runs the lab
(`lab/`, in a container without network), the agent that invents the speedrun (`agent/`) and the page a viewer sees
(`services/web/live/`, listening on the loopback address only; viewers come through the VPN's public-address service, `docs/decisions/2026-12-15-the-first-server.md`); `show` alone lists the other commands. `proof/` is the proof of AP-1.
The lab films each new best attempt once, off-line and without a screen, behind a guard on what the engine is given,
and replays the kept frames only while a page is open (AP-22); `measure` reads what it costs, without changing anything.
A first start, or one after `show forget`, serves the page only once the first film is stored (a few minutes).

The speedrun lab: starts and drives the game from code, times attempts by the category's rule, runs batches of route experiments, and keeps the ledger of attempts and records that the overlay, the studio and the website read. Models plan experiments and read summaries; attempts themselves never go through a model.
