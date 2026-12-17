---
ticket: AP-33
stage: review
role: reviewer
result: merge
commit: 2282a81e1f303754f9f38948916489159d305543
model: sonnet
tokens_out: total 30354
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Round 3, limited to Definition-of-Done item 12 (laptop and phone reading, screenshot with made-up values in `runs/AP-33/`). Both screenshots exist, show what the build record asked for, and were taken on code that has not changed since. Item 12 is proven; no blocking finding.

## What was done

- `git diff 05302c7 HEAD --stat`: only `board/in-review/001-AP-33.md`, `runs/AP-33/07-compliance.md`, `08-review.md`, `09-test.md`, `cv-1366.png`, `cv-390.png`. No file outside `board/` and `runs/` changed, so the code the tester ran is the code at this commit.
- Read both PNGs as images; read `09-test.md` and the build record section "What the screenshots must show".

## Evidence

Item 12, "It can be read on a laptop and on a phone; a screenshot made with made-up values is in `runs/AP-33/`":

- `cv-1366.png` (1351 px wide image): name as the heading, headline under it, "How I work" with paragraph, two points and the sentence with a working "Agentic Lab" link, two summary paragraphs, "Experience" entry (bold title, quiet line with company and years, paragraph, two points), "Skills", "Education", "Contact" with GitHub and LinkedIn links and the address drawn as a picture that reads whole. No mailto link, no address as text, no selection painting. Content is a left column about 750 px wide; readable.
- `cv-390.png` (1170 px, scale 3, so 390 CSS px): one column, nav buttons wrap to a centred row, every heading visible, the long unbroken word wraps over four lines inside the column, the address picture fits the column width and is legible, footer wraps. No sideways overflow visible.
- Tester record 09-test.md rows B1 to B5 report `scrollWidth` 1351 <= 1366 and 390 = 390, and a deliberately broken `min-width: 600px` makes the check fail (620 > 390), so the check was seen to fail.
- Made-up content: the person, employer and address are visibly invented; the two public links are the maintainer's own, as allowed. I do not repeat the address here; the tester's grep found no made-up value in text files of `runs/AP-33/`.
- Not done by me: no browser, container or show (no heavy slot). I rely on the tester's measurements for the scroll widths; the images agree with them.

## Findings

Blocking: none.

Notes:
1. `cv-1366.png`: the header nav sits within about 850 px and the content column within about 760 px at a 1366 px window, leaving the right side empty. This is the site's existing layout, not something this ticket changed; item 12 asks only that it can be read.
2. `09-test.md` B4: a 58-character address shrinks to roughly a sixth of the column on a phone (small but readable); the build record named this as the format's limit. The screenshot shows the shorter case only.

## Decisions and open points

Item 12 proven. Items 1 to 11 were settled in rounds 1 and 2 and the tester's pass; the code has not changed since, so those verdicts stand. Verdict: merge.

## Workflow observations

The screenshot step waited two rounds for a heavy-slot run; naming the exact folder and the screenshot list in the build record let the tester do it in one pass.
