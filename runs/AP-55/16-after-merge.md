---
ticket: AP-55
stage: after-merge
role: coordinator
result: deployed
commit: a0e387e3be8ac0e72dbf2da54d49432a08cb8f85
model: opus
tokens_out:
started: 2026-12-22
ended: 2026-12-22
---

## Summary

Pull request #67 merged as `a0e387e` on 2026-12-22 after the maintainer allowed the merge in the admin dialogue (the
session's tool check holds merges in this repository for a person's word). The automatic deploy took it the same morning:
result `deployed`, page and show restarted once, all four health checks passed, no rollback.

## Evidence

The disk command of the plan (`06-plan.md`), run again just before the merge with an 825 MB cache:

```text
room check: no hold
free 5115, image 912, cache 825, after 3378, critical 3197 MB: merge
```

The deploy's own line for `a0e387e`, from its state file, fields as written:

```text
result deployed; restarted page, show; rollback none; health a pass, b pass, c pass, d pass;
free_mb 5125; image_mb 912; started 2026-12-22T10:40:05Z; ended 2026-12-22T10:42:57Z
```

No other heavy job ran between the merge and the end of this deploy.

## Next

The next plan of the lab reads the live results for attempts with `left` 99999 past the red door (the pm's item from the
retro); none should appear after this deploy unless a place really has no way with every group opened.
