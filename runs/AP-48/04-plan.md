---
ticket: AP-48
stage: plan
role: developer
result: done
commit:
model: sonnet
tokens_out: total 71739
started: 2026-12-16
ended: 2026-12-16
---

## Summary

The fault is a **file that another program reads is published by writing into the final name**. `Path.write_text`
opens the file for writing (which empties it) and then fills it, so for that time the reader sees an empty or half
file. The monitor already does it right once, for `state.json` (`save_state`: a temporary file, then `replace`). The
plan is one small helper in `infra/monitor/monitor.py`, `write_whole(path, text)`, that does what `save_state` does,
used for `alarms-public.json`, for `state.json` (so there is one way to do it, not two) and for the request texts in the
outbox. Every other file is left as it is, each with its reason below. Nothing is added to a service, a unit or a
setting; no number, word or file the page shows changes. Nothing goes to the maintainer.

## What was done

(Plan only; no code written. Read: `monitor.py`, `test_monitor.py`, `seen_to_fail.py`, `README.md`, `01-pm.md`.)

**The kind of fault.** Not "this file", but: *a file is made visible before it is whole.* It needs three things: the
writer uses the final name from the first byte; a second program may open it at any moment; the reader cannot tell a
torn file from a real one. The same fault has a second form: a leftover temporary file that has a name the reader would
pick up (a glob such as `*.md`). The plan covers both, and it does not cover a crash of the machine (see the end).

**Every file the monitor writes, who reads it, and what happens to it.**

| File (folder) | Written by | Read by another program | Today | Decision |
|---|---|---|---|---|
| `alarms-public.json` (state folder) | `round`, line 1157, `write_text` | AP-25's exporter, any time | in place: **the bug** | atomic: `write_whole` |
| `state.json` | `save_state`, tmp + `replace` | the next round (same program, under the lock); `brief`, `file-requests` (a second process, no lock) | atomic, fixed tmp name | moved onto `write_whole`: same behaviour, one code path; test added, since no test shows it today |
| `outbox/<key>.md` | `outbox`, `write_text` | `file_requests` (another command, started by an admin session, not under the lock) reads it, scans it and copies it into `admin/requests/` | in place: a half text could be scanned, copied and filed as the request | atomic: `write_whole`. The tmp name is `<key>.md.tmp`, so `glob("*.md")` never sees it |
| `outbox/<key>.md` "seen again" line | `outbox`, one `open(..., "a")` and one short `write` | same reader | an append of one line; a reader sees the file before or after the line, never half a line in practice (one `write` below the pipe/page size on a local file) | not changed: an append does not empty the file. Recorded as not proven (below) |
| `admin/requests/<date>-server-<key>.md` | `file_requests`, `write_text` | a person's git commit, after the command prints `written` and ends | in place | not changed: the writer is the command the person waits for, and nothing reads it before the command ends; a temporary file in a folder that git tracks is a worse risk (a stray `.tmp` could be committed) than a half file nobody reads |
| `hold` (state folder) and `disk-hold` (the show's results folder) | `write_hold`, `write_text` / `unlink` | AP-22's film writer and AP-24's deploy: **`exists()` only**, never the text | in place | not changed: the reader tests that the file exists, and `write_text` creates it on the first call, so there is no state in which the file exists and means something else. A stray `disk-hold.tmp` in the show's results folder is a cost with no gain |
| `readings.jsonl`, `hourly-*.jsonl`, `*.log` | one line per `open(..., "a")` | the README's `tail -n 60` and a person | appends | not changed: an append never empties the file; a reader that meets a torn last line already drops it (`measure`, `thin` tolerate unreadable lines, AP-40 `12-build.md`) |
| `readings.jsonl` after thinning or trimming; rotated logs | `thin`, `trim_readings`, `log` use tmp + `replace` | same | atomic | not changed (already right) |
| `lock` | `open(..., "a")` | only `flock` | no content | not changed |

So the set that changes is three call sites (`round`, `outbox`, `save_state`) and one new helper; the "why not" for each
other file is in the table, and the build record copies it.

**The helper.** `write_whole(path, text)`: write `path.name + ".tmp"` in the **same folder** (so `replace` is a rename on
one filesystem), then `os.replace`. If the write fails, the temporary file is removed and the error goes on (the round
behaves as it did when `write_text` failed). The name `alarms-public.json.tmp` replaces the `.tmp` that `with_suffix`
gives today (`state.tmp`); a leftover of either is deleted by the existing `cap()` clean-up of `*.tmp`, which
`test_monitor.py` line 1056 already shows. It does not call `fsync` (see the end).

**Merge with AP-24.** The change is one function next to `save_state` (about line 398), one line in `round` (1157) and
one in `outbox` (896), and tests at the end of the test file. AP-24's plan may add a line to `brief` (about line 1165).
These are different places; whichever branch merges second takes the first in. If AP-24 touches `round` or `save_state`,
the second builder re-reads them before the merge.

**What the gate allows, what it does not stop, what covers that.** The change allows a reader to see only a whole file
of `alarms-public.json`, a whole `state.json` and a whole request text. It does not stop a reader that reads the
file twice and mixes the two (a reader's own error) and it does not stop the monitor from writing a file that is whole
and wrong; AP-25's exporter already handles a file that cannot be read (its plan says so) and stays the second line.

## Tests

In `infra/monitor/test_monitor.py`, a new class `Whole(Case)` with the `Box` the other tests use (fake probes, a
temporary state folder). The writing is stopped by replacing `pathlib.Path.write_text` and `write_bytes` for one name
with a function that writes **half** of the text to the path it was given and then raises `OSError`, which is what a
kill in the middle of the write leaves behind. (The monitor's own `lock` keeps two rounds apart, so no thread is
needed.) Each test first writes a whole, different previous file, stops the next write half-way, and asserts: the
previous file is byte for byte unchanged, it parses, and no half file has the final name.

| # | Test | What it shows | The broken version it is seen to fail on |
|---|---|---|---|
| 1 | `test_alarms_public_is_whole_when_the_write_is_stopped` | the file from round one is still whole after a round stopped half-way; the next round writes the new one | mutation in `seen_to_fail.py`: `round` writes `alarms-public.json` with `write_text` again (the code at `main`). Fails: the file is the half text and `json.loads` raises. Also run once by hand against `main`'s `monitor.py` before the build, to show the test fails there |
| 2 | `test_state_json_is_whole_when_the_write_is_stopped` | same for `state.json` | mutation: `write_whole` writes into the final name. Fails the same way. Shows that moving `save_state` to the helper kept the guarantee |
| 3 | `test_a_request_text_is_whole_when_the_write_is_stopped` | an outbox text stopped half-way is not in the outbox under its name | mutation: `outbox` calls `write_text` directly. Fails: a half `.md` is in the outbox |
| 4 | `test_file_requests_never_files_a_half_text` | with a stopped write left in the outbox, `file-requests` writes nothing from it and the file in `admin/requests/` is only whole texts | mutation: the temporary name is `<key>.md` plus a suffix that still ends in `.md` (for example `<key>.part.md`), so the glob picks it up. Fails: a half text is filed |
| 5 | `test_a_stopped_write_leaves_no_temporary_file_for_long` | after the stopped write, one more normal round leaves no `*.tmp` (`write_whole` removes it, or `cap` does) and the next write succeeds | mutation: `write_whole` never removes its temporary file and writes to a name that is not `*.tmp`. Fails: a stray file stays |
| 6 | `test_the_other_files_are_not_changed` | `hold` and `disk-hold` exist after a critical round with the same text as before; `readings.jsonl` still gets one line per round (a guard against the helper being applied too widely) | mutation: `write_hold` goes through `write_whole` and the `.tmp` is left in the show's results folder when the folder is read-only. Fails: the stray file is found there. This one records the "why not" for the marker |

Cases 1 to 5 are added to `seen_to_fail.py` as five mutations, each with the test or tests named as the existing
entries are; case 6's mutation is added the same way. Each test is run against its broken version **before** the helper
is written (RULES 3, "seen to fail"): tests 1, 3 and 4 fail on today's `main`; tests 2 and 5 are first run against the
mutation, because `main` has no helper to test. The existing 1 100 lines of tests must still pass.

`seen_to_fail.py` runs several minutes. The builder runs it **in the background** and reads the result when it ends; the
foreground tool limit is 120 s.

## Evidence

Read, not run:

```
infra/monitor/monitor.py:398   save_state: write_text(.tmp) then replace            (state.json: atomic)
infra/monitor/monitor.py:1157  (self.folder / "alarms-public.json").write_text(...)   (in place)
infra/monitor/monitor.py:896   waiting.write_text(self.request_text(...))             (outbox, in place)
infra/monitor/monitor.py:966   (target / name).write_text(content)                    (admin/requests, in place)
infra/monitor/monitor.py:668   marker.write_text(...)                                (hold markers, in place)
```

## Decisions and open points

- `state.json` moves to the helper although it is not broken. The reason is one way to do it, so that the next file
  copies the helper and not the in-place call. If the builder finds that the move changes the byte content of the file,
  it keeps `save_state` as it is and records why.
- The request text in the outbox is included although the ticket's second item asks only for "every other file the
  monitor writes for another program to read": it is read by `file-requests`, a different program started by an admin
  session. The files not changed have their reason in the table, as that item allows.
- Nothing goes to `admin/requests/`: no money, account, licence doubt, deletion or loosened gate. The change tightens.

## What this cannot prove

- **A machine crash or power loss.** A rename after a write without `fsync` can, on some filesystems, leave a
  zero-length file after a crash. The plan does not add `fsync` (the monitor is cheap on purpose, and the file is
  rewritten every minute). The tests stop the program, not the disk.
- **A real reader at the same time.** The tests simulate the stop with a function that fails half-way; they do not
  run a second process that reads in a loop. The guarantee is the operating system's: `rename` replaces the name
  in one step on one filesystem, and the temporary file is in the same folder. If the state folder were a mount point
  made of two filesystems, `replace` would fail, not tear, and the test for that is not written.
- **That nothing else reads half files.** The table lists what the monitor writes. A future program that reads
  `readings.jsonl` and does not tolerate a torn last line is outside this ticket; AP-25 is the one reader known today.
- **The append cases.** An append of one short line is whole on a local filesystem in practice, not by a promise that
  a test shows.
- **The live show.** Nothing runs on the production side: the check is in a throw-away folder, and AP-46 (the first
  live deploy) is the first time the real state folder is used.
