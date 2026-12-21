---
ticket: AP-66
stage: compliance-plan
role: compliance
result: clear
commit: 0b3d4171c05247033aa07a4b15443f6c0f22a920
model: sonnet
tokens_out: total 37251
started: 2026-12-21
ended: 2026-12-21
---

## Summary

Clear. The script was read whole: no name, contact, host name, key or address of the maintainer's machines. The plan
allows eight general values in one path and nothing more. Conditions for the second look are listed below.

## What was done

Read the ticket, the answered request (option b, condition: no personal details), `runs/AP-66/01-plan.md`, and the
whole of `install-worker.sh` from the maintainer's inbox on this server (about 250 lines). Its sha256 equals the one the
plan fixes for item 1. Addresses are not quoted here.

## Answers to the four questions

1. **What the design touches.** One public file, the script, and the check's own code (a path and eight values). No
   credential, no viewer data, no outside service, no money, no new dependency.
2. **Where it ends up.** The script goes into `infra/worker/` in history and on the website (public, by the maintainer's
   decision). The values also appear in the check, written in pieces, in the installed hook copy. No log, stream or
   third party gets anything new.
3. **Less?** The exception is the narrowest form that was offered: one exact path, eight exact whole-word values, only the
   "IP address" finding, off by default for every other caller. Hashes were rejected for being unreviewable; that is sound.
4. **Failure.** An old installed copy fails closed (refuses, never lets more through). A malformed list of changes is
   `Refused`. A broken list in the check shows twice in the pull request (pinned by tests 31a, 31b). Checks printing a
   finding show the place and kind, which must not echo the value; build must keep that.

## The script, read whole

- **Names, contacts:** none. The only account named is the generic `apworker` default; the account comment is the
  project name. No email, no phone, no person.
- **Host names, addresses of the maintainer's machines:** none. No worker address, no server address, no `*.ts.net`
  name. The orchestrator's addresses are a required argument, not written in the file.
- **Keys:** none. It reads a public key file given at run time and refuses a private one.
- **Addresses present:** the general private and special ranges in the firewall sets, and the VPN product's two
  fixed, publicly documented DNS addresses. They are the same eight values the plan lists. They are not the
  maintainer's own network; they tell a reader which VPN product is used, which the answered request already names and
  the maintainer accepted.
- **Other facts a reader learns:** the PC runs an Arch-family Linux with btrfs and Timeshift, and is "the maintainer's own
  PC" (a generic phrase). That is a platform detail, not personal data. No home path of a person, no path with a user name.
- **Outside services named:** a package manager and one request to a public code host as a connectivity test. No terms
  or licence issue.
- **Licence:** the file is the maintainer's own; the repository's own licence applies. No third-party code is copied in.
- The script runs commands as root on someone's PC; publishing it gives no secret to an attacker, since access rests
  on the key kept elsewhere and on the VPN rule.
- Not checked by this agent: the maintainer's private list (not opened, and the plan notes it is missing on this server).
  The maintainer is the one who knows whether a private value appears as a plain word; the reading found no name-like word.

## Conditions for the second look

1. The record there must again state the whole-script reading, and `cmp`/sha256 must still match.
2. The check's messages for the exception path must not print the address itself (name place and kind).
3. Plan step 3 changes the shared hooks folder before the merge. Accepted: the effect is only this one rule, and an old
   copy fails closed; the build record must say that it was done and how to undo.
4. The tightening ticket for two-colon IPv6 forms goes to the `pm` as a note, not here.

## Decisions and open points

For the decider: the three points of the plan are acceptable to compliance. (1) Readable pieces: yes. (2) Shared hooks
now: yes, with the note above. (3) Reading every name in a range: yes; the time cost (4.5 s on eight commits) is small.
No licence, platform-term or money doubt arises. Nothing for the maintainer.

## Evidence

- sha256 of the script in the inbox: matches the plan's value (checked on 2026-12-21).
- A search of the script for email forms, home paths, `.ts.net` names, key bodies and phone forms found nothing.
- The clone is at the commit named above; `infra/worker/` holds the guide and the uninstall script, not the install script.
- No CI run was named in the prompt for this look.

## Workflow observations

The request text said the script holds "no address ... apart from these lines"; the reading agrees. The plan's check
that the private list was empty on this server means this record is the only reading for names; that was expected.
