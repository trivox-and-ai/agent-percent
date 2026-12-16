---
ticket: AP-40
stage: compliance-plan
role: compliance
result: clear
commit: 73bce0eb4a47661b1a875e7f8eb949e7efebf413
model: claude-sonnet-5-5
tokens_in:
tokens_out: total 27582
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. The design reads only what every user may read, builds every outgoing text from a closed list of fields, keeps
the ntfy topic outside the repository, and deletes only what the project owns and has not published.
Four points the build must carry through are listed under Decisions; none stops the plan.

## What was done

Read the ticket, `runs/AP-40/01-plan.md`, the ntfy decision and the push request name. Four questions:

1. **What it touches.** Disk, memory and load totals (visible to every user), the project's own folders (by `du`),
   its own container daemon, the show's unit state, a loopback request to the page, and the project's films and
   scratch folders as things it may delete. Of outside data: the ntfy service as a recipient only; nothing is read
   from it. Nothing of the other project beyond totals.
2. **Where it ends up.** Readings and logs: a state folder outside every checkout, capped at 20 MB. The page: a list
   of plain lines (`/alarms`), public. Requests: an outbox, later committed to `admin/requests/` (public). ntfy.sh:
   another company, one POST per change of state, with a kind, a level, one number and a UTC time. The admin session
   brief: plain words. The topic: a mode-600 file in the user's configuration folder, never printed.
3. **Less.** The text builders accept only enumerated fields, so free text cannot reach any channel. History is thinned
   and capped. Costly probes run every 15 minutes at low priority. The build cache clean-up is held back until the
   decider says yes. The topic is kept out of the repository although the decision would allow it (stricter, good).
4. **Failure.** A failed push is retried three times at most and counted; it never stops the run or other channels.
   Probe error text is not put into alarms (the test for it is planned). Deletions are `lstat`ed, checked for root,
   owner and link, and skipped when in doubt.

Licences and terms: standard library only, no new dependency. ntfy.sh use is the maintainer's recorded decision
(no account, no cost). No money is spent.

## Evidence

- The ntfy decision's conditions 2 and 3 are matched by the plan's message rules and its failed-push rule.
- The plan's check table has a seen-to-fail row for private values reaching an alarm, the page file, a request, the
  brief or a message, and for a published film and a file outside the roots being kept.
- The plan writes nothing into a Git checkout at run time.

## Decisions and open points

For the build and the second look:

1. **The monitor's own log.** The plan caps it but does not say what it holds. It must hold no probe error text, host
   name, address or path outside the repository either (the screen may be broadcast). Add the log file to the
   known-test-value check.
2. **Requests committed to `admin/requests/`** come from the outbox; they must pass `tools/check_private.py` before the
   commit, and the "seen again" lines must use the same fixed words.
3. **Deleting scratch folders in `/tmp`.** That filesystem may be shared with the other project. The plan's rule (the
   user's own root, owned by the user, not a link, older than a day) is enough only if the scratch root is a folder
   the project creates and names; the build must not walk `/tmp` itself. The second look will check that.
4. **The public alarm line** ("disk nearly full ...") tells viewers the state of the server. The ticket asks for it and
   the decision accepts a public topic, so this is a note, not a block. The wording must stay level and kind only,
   with no figure beyond what the ntfy message carries.
- The decider's yes for the build cache clean-up is a project-owned deletion and not a compliance matter; the same
  roots and the same checks apply.
- Build cache and images are the project's own on its rootless daemon; the plan's claim that the daemon holds only this
  project's images should be confirmed by the test, not assumed.

## Workflow observations

None for compliance.
