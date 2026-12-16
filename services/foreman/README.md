# Foreman

**Runs on:** the development server. **Status:** not started.

The dispatcher of the autonomous workflow. It picks the next ticket after the `pm` agent has re-prioritised the board and named it (`docs/workflow.md`, "Choosing the next ticket"), starts `/run <KEY>` in a headless agent session, watches budgets and limits, opens pull requests and runs the deploy stage. It decides nothing inside a stage.
