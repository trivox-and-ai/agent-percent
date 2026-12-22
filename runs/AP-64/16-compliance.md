---
ticket: AP-64
stage: compliance
role: compliance
result: clear
commit: 8b259fc94647034abc3398d83358b0bbbc487493
model: sonnet
tokens_out: total 31685
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Clear. The change adds the worker pool, a stand-in worker, tests, documents and one request to the maintainer. Nothing
private is written to a file in the repository; registry, state, results and orphans stay on the server outside the work
tree. The three notes of the first look were done (retention, redaction of job output, the heavy slot). No licence, term
or money is touched.

## What was done

Read the ticket, `13-compliance-plan.md`, the decider's eleven conditions and the diff `base...HEAD`. Ran
`tools/check_private.py commits base..HEAD`: it printed only the warning that the maintainer's private list is empty, so names and streets are not checked
by it; no pattern hit. Searched all new files for address-shaped text: only documentation ranges and loopback in
`seen_to_fail.py` (a local probe).

- **New places where data is written, sent or shown.** The pool writes to the server's private state and the registry
  folder (default paths under the user's home, outside the tree), and sends only SSH and rsync to registered workers, as the
  decision of 2026-12-18 allows. CI adds a job that runs the tests against the stand-in with no outside call.
- **Output and failure.** Failures end in one fixed line, with no traceback (`pool.py` last handler). The record names
  workers by registry file name only; `POOL.md` says that file name is to be neutral.
- **Secrets.** `submit` refuses env files, credentials folders, `~/.ssh`, key and token shapes, links and pipes. A job
  started on the server gets a fixed small environment (HOME, PATH, LANG), not the pool's own. No secret is passed as an
  argument that I could find.
- **Retention (first-look note 1).** `POOL.md` states that inputs and last state go when a job ends, and that results and
  orphans stay until the caller removes them, why, and the disk cost with AP-57 named.
- **Redaction (note 2).** The one-function rule of condition 4 is in the plan's tests; the build record lists one test and one
  broken version per source. I read the code paths only for grep-level checks, not line by line; the reviewer owns the rest.
- **Heavy slot (note 3).** No decision file was written. `admin/requests/2026-12-22-worker-jobs-and-the-heavy-slot.md` asks
  the maintainer, `STATUS.md` lists it, and until answered `--heavy` jobs start nowhere without `--heavy-slot held`. That is
  the tightening reading; no gate is loosened. `infra/worker/README.md` (the maintainer's guide) is unchanged against its
  base commit.
- **Licences and money.** Standard library, system `ssh`, `rsync`, `flock`, `systemd-run`, `podman` as commands only; no
  new dependency. CI uses the free runner. No account, no spend.

## Evidence

- CI on commit 8b259fc94647034abc3398d83358b0bbbc487493: success (as named in the prompt).
- `python3 tools/check_private.py commits base..HEAD`: only the empty-list warning.
- Grep for non-documentation IPv4 in the new files: none apart from loopback in `runs/AP-64/seen_to_fail.py`.
- `git diff --exit-code 8516277 -- infra/worker/README.md`: empty.

## Decisions and open points

Notes, not blocks:

1. The private list on this server is empty, so `check_private.py` cannot find names or streets. That is a maintainer matter that was there before.
2. Test output on the real workers (AP-65) must not quote a worker's real name; the build already passes this to the `pm`.
3. A stand-in run writes `__pycache__` under `infra/worker/standin/`; it is ignored by Git.

## Workflow observations

- The pool's size (about 1300 lines, 1500 lines of tests) makes a full compliance read impractical; I relied on the
  plan's conditions, grep checks and the reviewer's and tester's own runs.
