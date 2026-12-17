---
ticket: AP-57
stage: compliance-plan
role: compliance
result: clear
commit: ff4d32bedb27279943a5068f1b225d581b1f0051
model: sonnet
tokens_out: total 27641
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The design touches only disk figures and the project user's rebuildable container data; no personal data, no
credential, no outside data. Nothing is added that needs a licence, and no money is spent.

## What was done

Read the ticket and `01-plan.md`; ran `tools/check_private.py commits base..HEAD` (no findings; the tool warns that
the maintainer's private list is empty, so names and streets are not checked by it; I read the plan for them by eye
and found none).

## Evidence

1. **What it touches.** Free-space figures, the lab image size, the build cache and dangling images of the project
   user's own rootless daemon, thresholds in `thresholds.toml`. Home-folder sizes in the plan are folder names and
   sizes only, no content.
2. **Where it ends up.**
   - `cleanup.log`: kind, count, bytes, no path (existing behaviour, kept).
   - Push: fixed words and one number. Page line: fixed words, no figure.
   - Request outbox and `admin/requests/`: fixed text with measured numbers; the plan's draft names no person,
     address or account.
   - Run record: decimal MB figures and the commands, public by intent, nothing private in them.
   - Nothing goes to another company.
3. **Less.** The plan reads `statvfs` each round and inspects the image at most every 15 minutes. It removes only
   rebuildable data (dangling images, build cache, scratch), never `-a`, volumes, `system prune`, tagged images,
   containers, films, results or run records. Own-daemon guard and the `updating` / lock guard are kept. The old
   agent-tool version is left alone. Nothing public is deleted.
4. **On failure.** A missing or unreadable monitor stays a hold; a short clean-up raises an alarm before a hold; the
   monitor's error output names only the error type (existing line). Checks I and G cover probe text in the body and
   forbidden prune arguments.

## Decisions and open points

Conditions for the build, not blocks:
- Step 3 and the `room` / `make-room` output in the record must list sizes and kinds only; no home path of another
  user and nothing of the other project's files by name.
- `make-room` and `deploy room` must not print a probe's raw text or an environment value, including on an error
  (the stream shows the screen). Add this to check I's scope.
- The maintainer request, if filed, keeps the plan's wording: no account, address or name.
- Licences and platform terms: none added. Money: none; option (b) of the draft request (a larger disk) is the
  maintainer's decision, as written.
- Loosening: the plan lowers no guard; the stricter need is a tightening.

## Workflow observations

None.
