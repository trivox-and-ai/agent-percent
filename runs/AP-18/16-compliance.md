---
ticket: AP-18
stage: compliance
role: compliance
result: clear
commit: 20704870b7c0c14d6aa5e24cd9e332a668d0b544
model:
tokens_in:
tokens_out: total 28677
started: 2026-12-15
ended: 2026-12-15
---

## Summary

Clear. What came after 03c741c (fix round 3, its records and the second live run) only tightens limits and adds records; nothing new leaves the computer.
The private-value check ran with an empty private list, so names and the like were checked by reading only.

## What was done

- `python3 tools/check_private.py commits base..HEAD`: no finding; it warned that the maintainer's private list is missing or empty, so names, streets and the like were not pattern-checked.
- Read the diff of the services after 03c741c (agent, lab, pilot, film, search, `show`, page and server) and the new records.
- Looked at the screenshot of the second live run: the game picture (Freedoom, with its notice and licence link), the map, the idea list; no person, no address, no key or log line.
- Searched the new records and evidence for home paths, addresses, mail-like text, hosts: none.

## Evidence

- `show`: the lab's limits are checked as plain numbers, default one processor and 1 GB, more only with `LAB_RAISE=yes`; "0 = no limit" is refused. The lab stays without network, all capabilities dropped. Tightening only.
- `serve.py`: the number of pictures sent at once can be lowered by a setting, never raised above 40. Tightening. The page still binds to the local address.
- `agent.py`: the usage guard and the model call now have timeouts; a failed thought records its tokens and how the idea ended; notes holding something that must not leave the computer stop the agent (the check from earlier rounds is kept). The model runs without tools, in an empty directory, as before.
- New data written: a heartbeat file of the lab (`beat.json`, times and counts only, removed by `stop`) and per-idea token counts in `ideas.jsonl`, both local and not published. The records and evidence in `runs/AP-18/` hold counts, times and the page picture only.
- No new dependency, service, licence or money; the subscription use is as in the earlier looks.
- The first looks' asks (07 and 12): nothing in this part reverses them.

## Decisions and open points

- Notes, not blocks: the idea texts on the page are written by a model from the game's state and are shown as text; this existed before and is not made worse. The maintainer should fill the private list so the check can look for names (`tools/check_private.py install`).
- The footage shows the project's notice and the page's title does not say "Doom"; no sound is added.

## Workflow observations

- The empty private list makes the pattern check weaker than it looks; it is worth a ticket or an admin request if there is none.
