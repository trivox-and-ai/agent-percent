# Foreman

**Runs on:** the development server. **Status:** not started.

The dispatcher of the autonomous workflow. It picks the next ticket after the `pm` agent has re-prioritised the board and named it (`docs/workflow.md`, "Choosing the next ticket"), starts `/run <KEY>` in a headless agent session, watches budgets and limits, opens pull requests and runs the deploy stage. It decides nothing inside a stage.

Until the foreman exists, the deploy stage runs by itself: a user timer on the server runs `infra/prod-server/deploy auto` every five minutes (AP-24, `infra/prod-server/README.md`), which takes the newest `main`, checks its health and rolls back by itself. The foreman will start the same command; there is no second path.
