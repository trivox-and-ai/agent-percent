# `infra/` — deployment

`dev-server/` (development) and `prod-server/` (operations: stream and website) will hold what it takes to build each
space from nothing, on the shared computer now and on its own later (ADR-002), and to deploy to it from the pipeline. Development and production keep
separate credentials; only the pipeline deploys to production.

`monitor/` watches the shared server's disk, memory and load, holds large writes and cleans up what the project owns
(AP-40, `docs/monitoring.md`); its install steps are in `monitor/README.md` until AP-23's setup script takes them over.
`prod-server/` holds the show's user units, `show-checkout` (AP-41), which put the public show on its own checkout of
`main`, and `deploy` (AP-24), which a timer runs every five minutes to take each new commit of `main` to the show, check
its health and roll a broken one back; `deploy install` installs it and the monitor (`prod-server/README.md`). `dev-server/` is empty until
AP-4 decides the hosting.

`worker/` (`infra/worker/`) is for the maintainer's worker PCs (`docs/decisions/2026-12-18-worker-pcs.md`): their guide, `worker/README.md`,
the maintainer's and the contract, with the install and uninstall scripts; and the worker pool, `worker/pool.py`
(AP-64), which runs jobs on them over the server's SSH connection, and on the server when no worker answers. The pool's
own notes, choices and checks are in `worker/POOL.md`; it installs nothing and its tests use a stand-in worker.
