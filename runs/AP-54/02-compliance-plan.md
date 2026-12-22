---
ticket: AP-54
stage: compliance-plan
role: compliance
result: clear
commit: 29aeeee96ab96d11c107c35f7596f71d0509a64c
model: sonnet
tokens_out: total 31007
started: 2026-12-17
ended: 2026-12-17
---

## Summary

Clear. The plan keeps the CV, the contact values and the CV folder's name out of the repository, the records, commit
messages and the terminal. It uses file tools for content and prints only words, counts and verdicts. It adds no code,
no dependency, no licence and no cost.

## What was done

I read the ticket, `runs/AP-54/01-plan.md`, condition 10 of `runs/AP-33/03-plan-decision.md`, the decision on phone and
pictures, and the fault and `check` output paths of `services/web/live/cv.py`. I ran
`python3 tools/check_private.py files`. It reported that the private list is missing or empty, so names are not checked
(see the notes). I did not open, list or name the maintainer's private CV folder and read no environment file.

## The four questions

1. **What it touches.** The CV text and the email address (both public by decision, once on the page), a new CV folder
   outside every repository, one settings line in the server's private settings file, and the live page service.
2. **Where each ends up.**
   - CV text and email go only into the new folder (mode 700, files 600) and the session's history, which the maintainer
     allowed. They then reach the public page, as the ticket intends, with the address as an image and no phone, no
     pictures.
   - The folder's path goes only into the scratchpad's `cv-where` file (deleted in step 3.6) and the settings file. The
     record names neither the path nor the folder.
   - Nothing goes to the repository, a commit, a log or a stream. The precondition checks that nothing is on air.
   - No other company receives anything.
3. **Less.** The plan uses a folder of its own, so the page process cannot reach the specification. It takes only what
   the specification marks for the CV, leaves out the listed facts and files a request for any doubtful one. The leak
   scan's needles are held in memory and printed as counts. This is the least the ticket allows.
4. **Failure.**
   - `cv.py check` fault lines give a kind and a place, never a value (verified in `cv.py`).
   - The settings script writes a temporary file and renames it, keeps the mode, and prints one word.
   - A refused write to the settings file leads to an admin request, not a workaround.
   - The restart is refused while a deploy holds the lock.
   - The scratch scripts and `cv-where` are removed at the end. If the run stops half-way, they stay in the cleared-on-reboot
     scratchpad. They hold a path and no CV content, so this is acceptable.

## Licences, terms, money

Nothing is added, and nothing is rented or spent.

## Asks for the build and its second look

- **Output.** In every shell command, let only `check`, the counts and the verdict lines be printed. Do not run
  `python3 -c` or a parser in a way that can print a field on error. The curl and parse in step 3.1 should print only the
  four values even when the answer is not JSON (a parse error must not echo the body).
- **Shell loading.** After step 2, `.bashrc` puts the real CV setting into every shell. Run the step-5 test row and the
  README sentence as planned. Any test run after step 2 must have been seen to pass with the setting set, so an
  assertion diff cannot print the real CV.
- **Leak scan.** It must also cover the build's commit messages and the pull request text, and the scan's own output must
  be kept to counts. The scan script must not write the needles to a file.
- **Record.** `04-build.md` holds counts only, in line with the plan. Do not give the folder's path or its last name,
  even as an example.

## Decisions and open points

- The unit drop-in against the setting in `~/show.env` is the decider's choice. Either is clear for compliance.
- The private list is still empty, so the scan cannot catch the maintainer's name or phone anywhere. The plan's leak scan
  for the address and CV strings makes up for this only in part. This is a note and not a block: it was there before and
  is not made worse (`STATUS.md` open item).

## Workflow observations

None.
