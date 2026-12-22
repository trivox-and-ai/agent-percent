# Changelog

## Unreleased

- 2026-12-22: the privacy check refuses an IPv6 address written directly after the colon of a key, as in a key and
  its value with no space between; three forms it still does not find are named in `tools/README.md` (AP-72).
- 2026-12-22: the privacy check refuses an IPv6 address written with only two colons, and one followed directly by a
  colon; the first eighth of the IPv6 space, where every slice with a step falls, still passes. The worker script's
  exception holds three more general IPv6 ranges, eleven values in all (AP-67).
- 2026-12-21: the live board's status job reads the pull requests of a repository of any size, and remembers each branch's, so that old branches do not hold up a new one (AP-69).
- 2026-12-21: the lab measures the way past the red door, so an attempt that got nearer to the yellow key is better; before,
  each such attempt scored 99999 (AP-55).
- 2026-12-21: the deploy installs a unit that a merge adds and switches its timer on by itself, in the run after the one that took the merge, and says so when it cannot (AP-68).
- 2026-12-21: the worker install script is public; the privacy check lets its eight general network values pass in that
  file only, and reads every file version under each of its names (AP-66).
- 2026-12-18: the live board shows a ticket in progress or in review from its own pushed branch within minutes, and says so when it cannot (AP-61).
- 2026-12-17: the deploy's snapshot of the results names what it could not copy, and `results-check` is `not-run`, not `ok`, then (AP-53).
- 2026-12-16: `ready` does not count files that came unchanged from `origin/main` after a check (AP-44).
- 2026-12-14: the first game is Freedoom (ADR-003); a script plays its first level by itself (AP-1).
- 2026-12-14: compliance agent, and a scan for private data before every commit, push and text for GitHub (AP-14).
- 2026-12-14: sessions and their agents stop at 80% of a plan limit (AP-17).
- 2026-12-14: two spaces, development and operations; the website belongs to operations (ADR-002).
- 2026-12-14: commits, pushes and merges with a personal email address are refused (AP-15).
- 2026-12-14: independent tester, and merging without asking once reviewer and tester agree (AP-13).
- 2026-12-14: automatic review and retro for every ticket, one file per decision (AP-11).
- 2026-12-14: board tool `tools/board.py` and the first CI check (AP-2).
- 2026-12-14: repository scaffold, always-on rules, workflow and architecture outlines, seed backlog.
