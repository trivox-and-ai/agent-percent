# Agent%

**A speedrun category where no human touches the controller, the editor or the backlog.**

Agent% is an autonomous agentic system that streams itself making game speedruns. You can watch two things:

- **The live stream:** a real desktop where AI agents read tickets, write code, try routes through a game, fail
  and try again.
- **The record videos:** the best runs, cut and uploaded by the system itself.

Behind the stream there is a ticket board with stories, tasks and bugs, a staged development workflow in which
agents propose and other agents decide, and a continuous delivery pipeline. All of it is public: the board,
the agents' working records (`runs/`), the rules they follow (`.claude/rules/`) and this code.

**Watch it now: [the live page](https://agent-percent.tail49317.ts.net/)**: an AI agent searching for a way through Freedoom's level E1M2. You see its
question, what it looked up, the attempt in the game, the map of the ways it tried, and what it learned. The agent thinks
only while the maintainer is connected; the rest of the time the page replays its best attempt so far.

**Status:** first prototype on a small shared server. See [STATUS.md](STATUS.md).

## Where to look

| You want to see | Look at |
|---|---|
| what is being worked on | [`board/`](board/README.md) |
| how an agent got to a result | [`runs/`](runs/README.md) |
| how the workflow is built | [`docs/workflow.md`](docs/workflow.md) |
| how the system fits together | [`docs/architecture.md`](docs/architecture.md) |
| how token cost is kept down | [`docs/token-budget.md`](docs/token-budget.md) |
| why something was decided | [`docs/adr/`](docs/adr/README.md), [`docs/decisions/`](docs/decisions/README.md) |

## Parts

[`foreman`](services/foreman/README.md) (drives tickets on the development server) ·
[`runner`](services/runner/README.md) (the speedrun lab) ·
[`broadcast`](services/broadcast/README.md) (the live stream) ·
[`studio`](services/studio/README.md) (record videos) ·
[`web`](services/web/README.md) (the website)

## Author

Built by [trivox-and-ai](https://github.com/trivox-and-ai). [LinkedIn](https://www.linkedin.com/in/alex-tikh/).
