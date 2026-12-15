# `infra/` — deployment

`dev-server/` (development) and `prod-server/` (operations: stream and website) will hold what it takes to build each
space from nothing, on the shared computer now and on its own later (ADR-002), and to deploy to it from the pipeline. Empty until AP-4 decides the hosting. Development and production keep
separate credentials; only the pipeline deploys to production.

`monitor/` watches the shared server's disk, memory and load, holds large writes and cleans up what the project owns
(AP-40, `docs/monitoring.md`); its install steps are in `monitor/README.md` until AP-23's setup script takes them over.
