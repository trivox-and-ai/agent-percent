---
ticket: AP-54
stage: plan
role: planner
result: done
commit: 022d441a156dc7d16cf390bbbd74caeef9e38fba
model: opus
tokens_out: total 114544
started: 2026-12-17
ended: 2026-12-17
---

## Summary

AP-54 adds no code. A session writes the maintainer's CV into a new private folder on the server and points the live
page at it. Then the result is checked with counts only. The work has five steps:

1. **Fill (light).** Write `cv.json` and `email.txt` with the file tool straight into a new folder (mode 700) outside
   every repository. Shell commands get the folder only through a variable read from a file, never as typed text. The
   only output read is `cv.py check`'s, which gives counts.
2. **Point the page at it (heavy, a few seconds).** Replace the one `AGENT_PERCENT_CV` line in `~/show.env` with a
   script that prints only `added` or `replaced`. Run `deploy install` again, as the prod README asks after any change
   to that file. Restart `agent-percent-page` while holding the deploy's own lock. Then run `deploy health`.
3. **Check (light).** The live page's `/cv/text` gives `ready`, its counts, and the email flag. `cv.py check` runs on
   the folder that the running page's own environment names, and the two sets of counts must match. The picture must be
   the same bytes as the folder's address drawn by `cv.py`. A leak scan looks for the address, the folder path, the
   folder's name and every long CV string in the tree, the records and the branch's commit messages. It prints counts
   only.
4. **Record.** One line of evidence per Definition-of-Done item, with counts and verdicts only.
5. **Seen to fail.** Seven checks, each broken once against a made-up folder, a made-up settings file, a scratch lock
   and a throwaway clone.

**Who may act.** This account may do every step. `~/show.env` and the page's user unit belong to this Unix user. No
hook covers them: `show_checkout.py` guards only the show's clone, and `private_data.py` guards only the private list and
`gh`. No case in `RULES.md` §4 applies either. If the permission check refuses the write to `~/show.env` anyway, the
ticket files the request below and waits (decision condition 10).

## What was done

I read `CLAUDE.md` and `RULES.md`, including §1 and §6 with the heavy-slot line. I read the ticket, AP-33's plan
decision (condition 10 in full) and AP-33's build record (the format, the allow-list and the checker). I read
`services/web/live/cv.py` in ranges (`folder`, `read`, `build`, `content`, `email`, `main`), the three CV decisions of
2026-12-15, `docs/decisions/2026-12-16-one-heavy-build-light-beside.md`, `infra/prod-server/README.md` (show settings,
deploy, install, AP-43 checks), the page's unit and socket files, `deploy`'s `lock()` and `main()`, the private-data
hook's header and the CV test classes of `services/runner/test_show.py`. I counted (0 or 1, no value) whether two
settings are in this shell's environment. `DOCKER_HOST` is there, so `.bashrc` loads `~/show.env` into the session's
shells. `AGENT_PERCENT_CV` is not there yet.

I did not open, list or name the maintainer's private CV folder. I read no environment file. I did not touch the live
show.

## The plan

The two files go into a **new folder** made for the page, not into the specification's folder. That way the page
process can never reach the specification, even if `cv.py` changes later. The session picks the folder: under the home
directory, outside `~/work`, `~/show` and the specification's folder, with a name that says nothing about its content.
This record and every later one call it "the CV folder" and never give its name.

**Before step 1 (precondition, light).** Nothing is broadcast. No stream account exists yet (`STATUS.md`, open items),
and `services/broadcast/` has only its README. The session confirms this with
`systemctl --user list-units 'agent-percent-broadcast*' --no-legend | wc -l`, which must print `0`. If anything is on
air, the fill does not start.

### Step 1: write the folder (light; the fill session)

1. Read the specification and its answers file with the file-reading tool, as the maintainer allowed
   (`docs/decisions/2026-12-15-cv-content-stays-local.md`, condition 2). Never name that folder in a shell command; a
   guard refuses it.
2. With the file-writing tool, write one line, the absolute path of the new CV folder, to the file `cv-where` in the
   session's scratchpad. The scratchpad is outside every repository and is cleared on reboot. This file holds a path,
   not content. Step 3.6 deletes it.
3. Create the folder from that file in one shell command that prints only a word:

       read -r d < "$SCRATCH/cv-where"; install -d -m 700 "$d" && test -O "$d" && echo made

4. Write `cv.json` and `email.txt` straight into the CV folder with the file-writing tool. Use no shell `echo`, no
   heredoc and no copy through a clone or a scratch file. The content then lives only in the folder and in the session's
   history, which the maintainer allowed. Afterwards, in one command that prints nothing:

       read -r d < "$SCRATCH/cv-where"; chmod 600 "$d/cv.json" "$d/email.txt"

5. **What goes in** (condition 10; the answers in the specification bind):
   - The text is the maintainer's own words, from the parts the specification marks for the CV. The session may split
     it across the fields of the format: `name`, `headline`, the optional `approach`, `summary`, and `sections` with
     `entries`. It may cut a text that is over a field's cap in `cv.py` at a sentence boundary. It may not reword,
     summarise, add or reorder beyond what the specification lays out. A part the specification does not have is left
     out. `approach` is optional and is not invented.
   - Contact is the LinkedIn link, the GitHub link and the email address. The two links are already fixed in the page's
     markup. `email.txt` holds the one address. `cv.json` has no field for contact, a phone or a picture, so none can be
     added.
   - Left out: the phone number, pictures, a home address, a date of birth, family, and anything the specification
     does not put on the CV. The CV is in English only. The specification's answers also name projects and sites that
     must not appear; the session follows the answers file and leaves them out. If the specification asks to show a
     fact that this list or a decision forbids, the session files an admin request and does not decide it.
6. Check, reading only this output:

       read -r d < "$SCRATCH/cv-where"; python3 services/web/live/cv.py check "$d"

   It must print `cv.json: good (N sections, M entries)` and `email.txt: good`. A fault line names a kind and a place,
   never a value. The session fixes the file at that place with the file-editing tool and runs the check again.
   - **A string the rules refuse** (a phone form or an email form inside ordinary text, such as a version number with
     seven parts) is left out, not reworded around the rule. The record gives the count and the kind. If a refused
     string is one the CV needs, that is the trigger AP-33's decision names for revisiting the allow-list. The record
     says so for the decider and the CV goes up without that string.

### Step 2: point the live page at the folder (heavy; marked steps, written for the agent's shell)

The page's unit reads `~/show.env` (`EnvironmentFile=%h/show.env` in `agent-percent-page.service`). Nothing below
displays that file, and none of these command lines carries a value.

1. Set the line with a script that keeps every other byte and the file's mode. It writes through a temporary file in
   the same folder and renames it over the original. The file is never shown:

       python3 - "$SCRATCH/cv-where" "$HOME/show.env" <<'EOF'
       import os, sys, tempfile
       where = open(sys.argv[1]).read().strip()
       target = sys.argv[2]
       assert os.path.isabs(where) and "\n" not in where and os.path.isdir(where)
       old = open(target).read().splitlines(keepends=True)
       keep = [line for line in old if not line.startswith("AGENT_PERCENT_CV=")]
       if keep and not keep[-1].endswith("\n"):
           keep[-1] += "\n"
       mode = os.stat(target).st_mode & 0o777
       fd, temp = tempfile.mkstemp(dir=os.path.dirname(target))
       with os.fdopen(fd, "w") as out:
           out.write("".join(keep) + f"AGENT_PERCENT_CV={where}\n")
       os.chmod(temp, mode)
       os.replace(temp, target)
       print("replaced" if len(keep) < len(old) else "added")
       EOF

   The build writes this script with the file-writing tool into the scratchpad and runs it by its path, so that the
   seen-to-fail run (step 5, row S) tests the same text.
2. As the prod README asks after any change to `~/show.env`:
   `~/show/agent-percent/infra/prod-server/deploy install`. It copies three other values, restarts nothing and prints
   nothing private.
3. Restart the page while holding the deploy's lock, so that the restart cannot fall inside a deploy. `deploy` takes the
   same file with `flock(2)`. A held lock refuses the restart:

       test ! -e "$HOME/show/agent-percent/services/runner/results/updating" && flock -n "$HOME/.local/state/agent-percent-deploy/lock" systemctl --user restart agent-percent-page.service; echo "exit $?"

   The socket unit keeps the port during the restart, so a request that comes in waits and is not refused. The show and
   the lab are not touched. If the command exits non-zero, wait for the running deploy and try again. Never remove the
   marker or the lock.
4. `~/show/agent-percent/infra/prod-server/deploy health` must print four `pass` (it prints parts and verdicts only).

**Heavy or light.** Steps 2.2 to 2.4 change the live service the way the deploy's *page* group does. The heavy list in
`docs/decisions/2026-12-16-one-heavy-build-light-beside.md` names "deploys", so step 2 runs only when the agent was
told it holds the heavy slot. Its load is one Python process restarting for a few seconds, so the slot is held for
about a minute. Steps 1, 3, 4 and 5 start no container, show or browser. They are light.

### Step 3: check it on the server (light; counts only)

1. **The page answers `ready`.** This prints the state, the email flag, the number of sections and the number of
   entries, and nothing else:

       curl -s -H 'Host: 127.0.0.1' http://127.0.0.1:8018/cv/text | python3 -c 'import json,sys; a=json.load(sys.stdin); s=a.get("cv",{}).get("sections",[]); print(a["state"], a["email"], len(s), sum(len(x.get("entries",[])) for x in s))'

   Expected: `ready True N M`, with the N and M of step 1.6.
2. **`cv.py check` on the folder the page really uses.** A small script, kept in the scratchpad and run by its path,
   reads `AGENT_PERCENT_CV` from `/proc/<MainPID>/environ` of `agent-percent-page`, the same way
   `services/web/live/check.py` reads the host name. It puts the value into its own environment, never on a command
   line or a screen, and calls `cv.main(["check"])`. Expected: `cv.json: good (N sections, M entries)` and
   `email.txt: good`, with the same N and M as 3.1. If the page has no such setting, the script prints `no setting`.
3. **The picture is the folder's address.** The same script fetches `/cv/email.png` and compares its bytes with
   `cv.png(address)`, where the address is read from the folder in-process. It prints `picture: same` or
   `picture: differs` and the HTTP code. It never prints the address.
4. **Nothing leaked (DoD item 3).** A leak scan, also a scratchpad script run by its path. Its needles are the address,
   the folder's absolute path, the folder's last name and every `cv.json` string of 40 or more characters. Short CV
   strings (a heading such as "Skills") would match ordinary text, so they are not needles. It searches:
   - every tracked file of the branch;
   - `runs/AP-54/`;
   - every commit message and diff in `git log origin/main..HEAD`;
   - the text of every command this session ran in a shell, taken from the session's own transcript. It counts
     needles found in that text and prints only the count.

   It prints `needles: K; hits: 0` or, for each hit, the repository path and the kind of needle ("address", "folder
   path", "folder name", "a CV string"), never the value. Expected: `hits: 0` everywhere. It also runs
   `python3 tools/check_private.py files` and `python3 tools/check_private.py commits origin/main..HEAD`; both must exit
   0.
5. `infra/prod-server/public-check` must print `200`, so the page still answers under its public name, which is never
   printed.
6. Remove the scratchpad's `cv-where` and the scratch scripts (`rm` by their names, which hold no value). The setting
   in `~/show.env` is from now on the only record of where the folder is.

The maintainer's look at `/cv` in a browser is welcome. It does not gate the ticket (decision, question 1).

### Step 4: the record (`runs/AP-54/04-build.md`)

The record carries counts, verdicts and commands. It holds no content, no value, no folder name and no path under the
home directory.

- **DoD 1 (the CV shows the specification; contact is links and email; no phone, no pictures).** It gives:
  - the counts of sections and entries in the specification's CV part next to those in `cv.json`;
  - how many strings were cut at a sentence boundary, and how many were left out, by kind (refused by the rules, not
    for the CV);
  - `state ready, email True`;
  - `picture: same`;
  - that `cv.json` cannot hold a phone or a picture (the allow-list in `cv.py`);
  - the number of `img` elements the CV makes, which is 1, from AP-33's tests;
  - that the specification's answers were followed, stated as a fact and never quoting them.
- **DoD 2 (the live page reads the folder).** The two lines of `cv.py check` from step 3.2, the line of step 3.1, and
  that the counts are equal.
- **DoD 3 (no leak).** The leak scan's lines from step 3.4 and the exit codes of `check_private.py`. It lists every
  command of steps 1 to 3 as written, with `$d`, `$SCRATCH` and `$HOME` in place of values. It says how the
  terminal was kept clean: each output was a word, a count or a verdict; no stream was on air (the precondition's
  `0`); content went only through the file tools.
- **Seen to fail.** The table of step 5, one row per check, with the line that failed.

No screenshot of the real CV is taken for the repository. AP-33's screenshots used made-up content and stay the
screen's visual evidence.

### Step 5: every check seen to fail (light; made-up data only)

Every case uses a made-up folder in the scratchpad. It is built from `GOOD_CV` and `FAKE_EMAIL` of
`services/runner/test_show.py`, imported and written by a script, never typed. It uses a page server of its own on a
free port, started in-process the way the class `CvServer` starts one (a thread, no container, no show, never 8018), a
made-up settings file and a scratch lock. No case touches `~/show.env`, port 8018 or the real CV folder. No record
quotes a made-up value, because AP-33's tree check reads `runs/`.

| Row | Check | Good run | Broken run, which must fail |
|---|---|---|---|
| C | `cv.py check` (1.6, 3.2) | made-up folder: `good (3 sections, 2 entries)`, `email.txt: good`, exit 0 | an unknown key added: a fault line with a place, exit 1; `email.txt` removed: `email.txt: missing`, exit 1 |
| P | `/cv/text` counts (3.1) | own page server with the setting on the folder: `ready True 3 2` | the setting unset: `none False 0 0`; one bad field: `none False 0 0` |
| E | page environment read (3.2) | own page server process with the setting: the same lines as row C | a process without the setting: `no setting`, exit 1 |
| I | picture equals the folder (3.3) | `picture: same` | the page's folder holds a second made-up address: `picture: differs` |
| L | leak scan (3.4) | a throwaway clone (`git clone -q --local` into the scratchpad) with needles from the made-up folder: `hits: 0` | one made-up long CV string planted in a file of the clone: 1 hit, kind "a CV string"; the made-up folder's name in a commit message there: 1 hit, kind "folder name"; the made-up address in a command text fed to it: count 1 |
| S | the setting script (2.1) | a made-up settings file of three lines, mode 600, with an old `AGENT_PERCENT_CV` line: prints `replaced`; one such line after it; every other line equal byte for byte; mode still 600 | the script with its filter line removed (append only): two such lines, so the count check fails; a target without a final newline: the next line stays separate |
| K | the restart under the lock (2.3) | a scratch lock file, not held: `flock -n <scratch lock> true` exits 0 | the scratch lock held by a background `flock`: exits 1, and the command after it does not run |

Two checks that are not commands of their own are covered elsewhere:

- **Health (2.4)** is `deploy health`. AP-24's tests saw it fail.
- **The tests ignore the new setting.** Once the setting is in `~/show.env`, `.bashrc` puts it into every new
  development shell. Run AP-33's CV classes (`CvFolder` and `CvServer` of `test_show.py`; they start no container) with
  `AGENT_PERCENT_CV` set to a second made-up folder that holds a different CV. They must pass, because each test sets
  or clears the setting itself. Broken version: in a scratch copy of `test_show.py`, drop the clearing line of
  `test_without_the_setting_the_folder_or_the_address_there_is_a_neutral_answer_and_no_picture`. That test must then
  fail with the setting present.

Steps 5 and 3.4's scripts run before step 2 touches anything live. Step 1 may run before or after them.

## Documents the build also touches

- `STATUS.md`: AP-54's line, done. The private list stays open; once it exists, the maintainer's email address and
  name go into it (`docs/decisions/2026-12-15-cv-content-stays-local.md`, condition 4).
- `infra/prod-server/README.md`: one sentence after the `AGENT_PERCENT_CV` paragraph. Because `.bashrc` loads
  `~/show.env`, the setting is in every shell of this user. A page server started by hand for screenshots must set
  `AGENT_PERCENT_CV` itself, to a made-up folder, or it shows the real CV.
- Nothing in `services/`. The ticket needs no code.

## Risks and what would make me revisit this

- **The setting reaches every development shell** through `.bashrc`. A test that does not set or clear it would read
  the real CV, and an assertion diff could print it. The tests row of step 5 checks the CV classes. A page server
  started by hand inherits it too, which is why the README gets the sentence above. If the decider prefers the setting
  only in the page's unit, a drop-in at
  `~/.config/systemd/user/agent-percent-page.service.d/cv.conf` keeps it out of the shells. That departs from the README
  and the ticket, so it is not taken here.
- **The rules refuse a needed string.** That is the trigger in AP-33's decision. The CV goes up without the string, and
  the record flags it for the decider.
- **A deploy at the same moment.** The lock covers it. The next deploy of a page change restarts the page with the same
  file, so the setting holds.
- **Contact values in the session's history.** The maintainer allowed this ("fine to have them in session history").
  The history is not in the repository.

## For the decider (open choices, with the one taken)

1. **Where the setting lives:** `~/show.env` (taken; the README and ticket say so) or a unit drop-in (keeps it out of
   shells).
2. **Heavy slot for step 2:** taken as heavy, because the heavy list names deploys and this is the deploy's page group.
   Light by load would also be defensible.
3. **A folder of its own** (taken) or the specification's folder. A folder of its own keeps the specification away
   from the page process.

## For the maintainer

Nothing blocks. If the permission check refuses the write to `~/show.env`, the ticket files
`admin/requests/2026-12-17-cv-page-setting.md` and waits:

> **What:** add one line `AGENT_PERCENT_CV=<the CV folder>` to `~/show.env` on the server, then run
> `~/show/agent-percent/infra/prod-server/deploy install` and `systemctl --user restart agent-percent-page.service`.
> **Why:** AP-54 filled the CV folder, and `cv.py check` says both files are good. The live page learns the folder only
> from this setting. **Who:** the maintainer, or a session the maintainer allows to change that file. **Where is the
> value:** the session that filled the folder gives it in the admin dialogue, not in this repository. **Check:**
> `/cv/text` answers `ready`; the ticket's record gives counts only.

## Blockers

None. AP-33 is merged (`022d441`). The deploy and the page's own unit are installed (AP-46).
