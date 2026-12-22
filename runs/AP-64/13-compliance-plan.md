---
ticket: AP-64
stage: compliance-plan
role: compliance
result: clear
commit: 38087108fbb42adf3bdc629263edc1a95132ed6c
model: sonnet
tokens_out: total 37544
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The plan (`runs/AP-64/12-plan.md`) touches the worker registry (host, user, key path), job folders and results. All of it stays on the server's private state or on the maintainer's own workers. Nothing goes to a file in the repository, to the stream or to another company.
Output and failures are redacted by one function, and the tests use only documentation address ranges.
Three notes for the build and the decider; none is a block.

## What was done

Read the ticket, the plan and the guide's contract as the plan quotes it. No registry file, key, credential or environment file was opened. No container, browser or show was started.

1. **What the design touches.**
   - The registry files: host, user and key path of each worker. The pool never reads key content.
   - Job inputs that agents build, and results and logs that come back from a worker. That is data from outside.
   - Its own record, `pool.json` and `events.jsonl`.
   - Nothing from viewers, web pages or games.
2. **Where it ends up.**
   - Registry, state, results and orphans are in `~/.config/agent-percent/workers/` and `~/.local/state/agent-percent/pool/`, outside the work tree.
   - A state folder inside a Git work tree that does not ignore it is refused.
   - The only outbound traffic is SSH and rsync to registered workers, which the decision of 2026-12-18 allows. Item 12 is checked by an audit hook, an argv scan and a planted-probe test.
   - A job gets no environment variable. Item 13 is checked with a planted token in the pool's own environment.
   - Every printed or stored line passes one redaction function: hosts, `user@host`, key paths and address patterns become the worker's name or `<address>`.
   - The record holds names only.
   - Tests assert at the end of each test that no address-shaped text is in the output or the state.
   - CI uses documentation ranges only, with no outside call.
3. **Less, or shorter.**
   - The pool is standard library only and adds no dependency.
   - A job is refused at `submit` if it holds an env file, a key name, a `credentials` path, a private-key line, a token shape, a link or a pipe. If `tools/check_private.py` is missing, the pool refuses to ship (deny by default).
   - The worker's job folder is removed after counting, and the cache has a 20 % budget.
4. **Failure.**
   - A Python error is printed as one fixed line with no traceback.
   - SSH and rsync messages are never printed raw.
   - A half-finished run leaves the record, and `pool.json.prev` is the fallback.
   - A mismatched pull keeps the worker folder, and the orphan sweep keeps the data in `orphans/` before removal.
   - A lost worker is sent nothing but `ap-worker-info`.

Licences, terms and money:
- Nothing is added except system `ssh`, `rsync` and `flock`, and the standard library. CI uses a free GitHub runner.
- No money is spent, no account is made and no credential is created.
- The workers are lent by the maintainer, and the pool follows the guide.

## Evidence

- `git rev-parse HEAD` in the clone gives the commit above. No CI run was named in the prompt.
- Files read: the ticket, `runs/AP-64/12-plan.md` and `docs/templates/run-record.md`. `grep` on `docs/decisions/2026-12-16-one-heavy-build-light-beside.md` for its revisit line.
- `python3 tools/check_private.py files` takes no path argument here, so it was not run on the plan. The plan holds no address, token or key. It cites the documentation ranges only.

## Decisions and open points

Notes for the build (the second look will check each one):

1. **Retention on the server.** `results/`, `orphans/` and `jobs/<id>/last/` have no stated age limit, and the server's disk is nearly full (AP-57). Nothing private leaves, but data is kept longer than needed. The build should state a keep time or a prune rule in `POOL.md`, or record why it has none.
2. **Redaction must cover job output.** Item 15 names SSH, rsync and Python errors. Anything `run` or `status` echoes from a job's `log.txt` or a worker's stderr must go through the same function. The second look will check it.
3. **The heavy-slot proposal (question 1).** The decision of 2026-12-16 was itself a loosening that went to the maintainer. If the decider decides "worker jobs do not hold the slot" without a request, that is the kind of rule loosening RULES section 4 reserves for the maintainer. The plan already says that on doubt a request is filed and agents treat worker jobs as heavy, and the code does not change. That is the right course and I do not block on it. If the decision file is written, it must say what the maintainer approved.

## Workflow observations

- The prompt asked to run `check_private.py` on the record, but the `files` subcommand takes no path in this clone.
