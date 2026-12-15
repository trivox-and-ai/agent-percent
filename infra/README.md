# `infra/` — deployment

`dev-server/` (development) and `prod-server/` (operations: stream and website) will hold what it takes to build each
space from nothing, on the shared computer now and on its own later (ADR-002), and to deploy to it from the pipeline. Development and production keep
separate credentials; only the pipeline deploys to production.

`prod-server/` holds the show's user service and `show-checkout`, which keeps the public show on its own checkout of
`main` until the deploy command of AP-24 takes its place (AP-41; `prod-server/README.md`). `dev-server/` is empty until
AP-4 decides the hosting.
