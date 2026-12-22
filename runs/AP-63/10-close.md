---
ticket: AP-63
stage: close
role: coordinator
result: done
commit: b88aa82ca1d71bf6e3073257cf20653e31644427
model: opus
tokens_out:
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Closed after one round of checks. Compliance `clear` (07), review `merge` (08) and test `pass` (09), all on 508b91b, where
CI run 51063922374 succeeded. The live measurement (06) was made by a fresh measuring tester as condition 1 of the decision
orders: the coordinator only pushed, once the run's first poll line was there. The board showed AP-63 in review 325 s after
the commit time of bdceaeb, against the 900 s limit. The instrument paths are unchanged between bdceaeb and 508b91b
(08, 09).

The coordinator's statement that the review asked for: nobody ran the deploy by hand. The deploy of f7b460b was made by the
deploy timer at 2026-12-22T12:20:05Z; the coordinator only read its state file and waited for the line.

All three Definition-of-Done items are ticked; the review and the test each prove them.

## Retro

| # | Kind | Outcome |
|---|---|---|
| 1 | maintainer | request filed (`admin/requests/2026-12-22-measure-before-ci.md`), not applied |
| 2 | fix | on a process branch after this merge, with its own checks |
| 3 | fix | on a process branch after this merge, with its own checks |
| 4 | fix | on a process branch after this merge, with a test seen to fail and its own checks |

The retro also notes that neither the tester nor the reviewer applied a broken version by hand, as condition 7 asked;
both ran the builder's 34. Proposal 3 makes that a `fail` from now on.
