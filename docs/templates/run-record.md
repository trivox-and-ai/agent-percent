---
ticket: AP-n
stage:                # product-review | architecture | design | test-intent | plan | compliance-plan | plan-decision | decision | build | compliance | review | test | deploy | close | retro
role:
result:               # compliance: clear | block; review: merge | change | park; test: pass | fail; decider: approved | approved-with-conditions | sent-back; others: done | fail | blocked | skipped
commit:               # compliance, review and test only: the full hash that was checked
model:
tokens_out:
started:
ended:
---

## Summary

(three lines at most; the next stage may stop reading here)

## What was done

## Evidence

(commands and their output, files, links; a claim without evidence is not a result; before handing the
record over, run `python3 tools/check_private.py files` (any agent may run it: the check reads the private list
itself, and no hook refuses the command) and describe a refused value in words, never quote it)

## Decisions and open points

## Workflow observations

(what in the process cost time or went wrong; input for the retro)
