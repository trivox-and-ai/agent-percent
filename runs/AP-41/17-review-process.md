---
ticket: AP-41
stage: review
role: reviewer
result: change
commit: eb169fd270bdcef445455745d5cd7b83c630179d
model: claude-sonnet-5-5
tokens_out: total 26364
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Retro proposals 1-4 are applied as written and nothing is loosened. The CV wording fix is applied in RULES.md and
CLAUDE.md, but `services/web/README.md` still says the page shows a phone number, against the decision. One blocking finding.

## What was done

Compared `git diff base...HEAD -- . ':!runs'` (5 files) with `runs/AP-41/retro.md` and
`docs/decisions/2026-12-15-cv-no-phone-no-images.md`. No Definition of Done: this is a process change.

| Source | Result |
|---|---|
| Proposal 1 (finish skill, plan names a pre-merge check per item) | Text identical to the retro, placed after the named sentence. Tightens. |
| Proposal 2 (reviewer step 2, procedures proven only when run) | Text identical, placed after "name the run it needs." Tightens. |
| Proposal 3 (finish skill, branch starts from main) | Text identical, placed after the named sentence. Tightens. |
| Proposal 4 (pm: clone path, shell returns to main tree) | Applied to the `new` line and the `validate` line, with the sentence added once. The `rank` and `move` lines keep the bare `tools/board.py` (note 1). |
| Decision: email and LinkedIn, no phone, new decision file | RULES.md and CLAUDE.md match items 1 and 2. CLAUDE.md names GitHub and LinkedIn as public links, as before. |
| Decision propagated (rule 7) | Not complete: see finding 1. |

## Evidence

- `git diff base...HEAD --stat`: 5 files, 16 insertions, 9 deletions; no `runs/` changes at that commit besides this record.
- `grep -niE "phone|cv-contact"` over non-run documents: `STATUS.md` 36-38 is consistent (the phone stays on the private list, as the decision says). `tools/README.md` is about the scan and is fine. `services/web/README.md` line 5 still reads "an email address and a phone number only as images ... (`docs/decisions/2026-12-15-cv-contact-details.md`)".
- Loosening check: no guard, hook, gate or rule was weakened; the only rule text that changed is the CV exception, which now shows less (no phone), as the maintainer's decision says.
- Nothing private in the diff.

## Decisions and open points

Changed files that need no item: none; all five belong to a proposal or to the wording fix.

## Findings

1. **Blocking.** `services/web/README.md` line 5: still says the CV may show a phone number and links the superseded
   decision. Rule 7 requires every surface to follow a decision. Seen with grep above. Fix: say email as an image, no phone, and link `2026-12-15-cv-no-phone-no-images.md`; bump `last_updated` if it has frontmatter.
2. Note. `.claude/agents/pm.md` lines 18 and 20: `rank` and `move` still use bare `tools/board.py`, so the same wrong-tree risk remains for them. The retro proposal named only `new` and `validate`, so this is as written; consider extending.

## Workflow observations

None.
