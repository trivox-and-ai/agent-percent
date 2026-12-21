---
ticket: AP-68
stage: build
role: coordinator
result: done
commit: 24555573a10c4625a99c7fa9c61e1eeabd7fb3a3
model: opus
tokens_in:
tokens_out:
started: 2026-12-21
ended: 2026-12-21
---

## Summary

The four proposals of `retro.md`, on a branch of their own after AP-68's merge (2455557).

1. `.claude/agents/reviewer.md`: the reviewer reads the build record's open points and answers each one left to it.
2. `infra/prod-server/deploy`: `infra/worker/` is on the list of paths that restart nothing. Those files are for worker
   PCs; nothing that runs on this server reads them. Every unlisted path still restarts the show.
3. `infra/prod-server/seen_to_fail_deploy.py`: `--part <i>/<n>`. A part that makes no sense, and now also a name that
   matches nothing, ends with 2 instead of a run of no mutation that looks like a pass.
4. `STATUS.md` and a comment on AP-12: the time of CI's `deploy` job.

## Evidence

- Proposal 2: `seen_to_fail_deploy.py "a worker script" "L2: an unlisted"` on 2026-12-21: the unchanged copy passes, both
  broken versions fail (`FAILED (failures=1)`), 2 mutations, 0 not caught, 20 s.
- Proposal 3: the parts of 1, 2, 3 and 7 together give each of the 178 mutations exactly once; nine senseless argument
  lists are refused.

## Decisions and open points

- **For the reviewer to answer**, carried over from `04-build.md`: a commit on the failed list that a person deploys again
  by hand, and that passes, gets its new timer only with the next merge, and the run does not say so. The approved plan has
  it, U24 tests it and `infra/prod-server/README.md` states it. Is that acceptable as it is, or is it a bug to file?
- The full `test_deploy.py` was not run by hand here; CI runs it on this commit.
