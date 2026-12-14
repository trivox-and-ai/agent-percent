# `runs/` — the kitchen

`runs/<KEY>/` holds everything the stages of one ticket produce:

| File | What |
|---|---|
| `NN-<stage>.md` | the run record of a stage, from `docs/templates/run-record.md` |
| `thread.md` | the append-only conversation between stages |
| `decisions.md` | the decider's records |
| `test-plan.md` | part 1 intent (before the build), part 2 exact cases (after it) |
| `evidence/` | screenshots, logs, command output |
| `retro.md` | the supervisor's assessment and what became of each proposal |

The board says what is done; the kitchen says how. It is public with the rest of the repository, so a record
is written as evidence a stranger can follow: a summary first, then what was done and the proof.

Large media (recordings, renders) never goes here; link it.
