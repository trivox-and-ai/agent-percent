---
ticket: AP-18
stage: build
role: developer
result: done
commit: 6544efea79cebc060bff2e1b44b179298afcf9c3
model: claude-opus-5-5
tokens_out: not measured by the session
started: 2026-12-15
ended: 2026-12-15
---

## Summary

`show open` now prints the address a viewer opens and exits 0 on the server, which has no desktop. It no longer runs
`xdg-open`. The address is `https://` plus the first name in `AGENT_PERCENT_HOST`, or the local address when that is
not set. `show start` prints the same address. A unit check covers both cases and failed against the old code first.
Still to prove: a tester opens the printed address in the headless Chrome on the server.

## What was done

Fourth fix round, as `23-pm.md` "What the developer must change" lists it, items 1 and 2.

- `services/runner/show`: a new `address` function. It splits `AGENT_PERCENT_HOST` on commas and skips empty names,
  as `services/web/live/serve.py` line 21 does. It prints `https://<first name>`, or `http://127.0.0.1:8018` when no
  name is set. `show open` prints that address. It hands the address to `xdg-open` only when `DISPLAY` or
  `WAYLAND_DISPLAY` is set and `xdg-open` exists, and a failure there is ignored. So a server without a desktop prints
  the address and exits 0. `show start` ends with `The show is on: <address>`. The header line for `open` now says
  "print the address at which a viewer opens the page, and hand it to a browser if there is one".
- **The scheme.** The repository names neither the VPN nor the service, and it says nothing about the scheme. So I
  asked the service on this server, and counted the matching lines instead of printing them, because the output
  holds the public name. `tailscale funnel status | grep -o '^https://\|^http://\|proxy http://127.0.0.1:8018' | sort | uniq -c`
  gave `1 https://` and `1 proxy http://127.0.0.1:8018`. The service serves the public name over https and forwards
  to the local address. No environment file was read or printed.
- `services/runner/test_show.py`: a new class `Address`. It runs `sh show open` with `AGENT_PERCENT_HOST`, `DISPLAY`
  and `WAYLAND_DISPLAY` removed from the environment, and expects exit 0 and `http://127.0.0.1:8018`, both when the
  variable is unset and when it is empty. With `agent-percent.example.net`,
  `agent-percent.example.net,other.example.net` and `,agent-percent.example.net`, it expects exit 0 and
  `https://agent-percent.example.net`. The check never touches the results folder or the running show.

**The kind of fault.** The item was written for a desktop computer the project no longer has. `show open` handed a
loopback address to a desktop browser on the same screen. On the headless server that step shows the page to nobody.
As `23-pm.md` says, it is the second AP-18 item overtaken by the move to the server. The pm's record names the search
that would have found it. I ran that search ("desktop", "browser", "this computer") over `board/` and `docs/`,
leaving out `board/done/` and `board/cancelled/`. Results are listed under Evidence. I changed nothing outside this
ticket.

## Evidence

**The check seen to fail.** I added the `Address` class before touching `show`, then ran it against the code at
`023dba4`:

```
$ nice python3 -m unittest services.runner.test_show.Address
AssertionError: Tuples differ: (3, '') != (0, 'https://agent-percent.example.net')
AssertionError: Tuples differ: (3, '') != (0, 'http://127.0.0.1:8018')
FAILED (failures=2)
```

Exit 3 is `xdg-open` with no desktop, the same failure as `19-test.md` row 9.

**After the change:**

```
$ nice python3 services/runner/test_show.py
Ran 53 tests in 15.095s
OK
$ shellcheck services/runner/show     (no output)
$ AGENT_PERCENT_HOST=",,a.example.net,b" sh services/runner/show open
https://a.example.net                 exit 0
$ AGENT_PERCENT_HOST=",," sh services/runner/show open
http://127.0.0.1:8018                 exit 0
```

**The propagation search.** `grep -rn -i "desktop\|browser\|this computer" board/ docs/`, without `board/done/` and
`board/cancelled/`:

| Where | Words | Reading |
|---|---|---|
| `board/backlog/007-AP-5.md:40` | "after the encoder or the desktop is restarted" | The on-air virtual desktop, not a person's computer. It still holds |
| `board/backlog/006-AP-4.md:24` | "how the on-air desktop is produced" | The same on-air desktop. It still holds |
| `board/backlog/006-AP-4.md:27` | "cannot read personal files, the development checkout, its credentials or the real desktop" | Written for the shared personal computer. The server has no "real desktop", so for the pm this needs the same rewording as AP-18 |
| `board/backlog/006-AP-4.md:46` | "instead of a desktop made for the stream" | The on-air picture. It still holds |
| `board/in-review/001-AP-18.md:46,69,87-94` | this ticket | Already reworded by `23-pm.md` |
| `board/in-review/001-AP-18.md:85` | "`services/runner/README.md` still says 'from this computer only'" | That README no longer says it (grep finds nothing), so the comment is history |
| `docs/architecture.md:18,33,47` | "agent desktop (virtual display)", "The desktop on air" | The on-air desktop. It still holds |
| `docs/adr/ADR-002-two-spaces-dev-and-operations.md:26,33` | "agent desktop", "no real desktop" | Line 33 has the same reading as AP-4 line 27. An ADR is superseded, not edited, so this is for the pm or the architect |

Nothing else in `services/`, `README.md` or `STATUS.md` mentions `show open`, `xdg-open` or "in the browser".

## Decisions and open points

- **Still to prove (`23-pm.md` item 3).** A tester runs the clone's `show open` and opens the printed address in the
  headless Chrome on the server. That is the local address when `AGENT_PERCENT_HOST` is unset, or the public name when
  the server can reach it. The tester keeps a screenshot under `runs/AP-18/evidence/`. Only then is the box ticked.
  The box is not ticked here.
- The second open item (ADR-003 timing, versions and pins) is unchanged. `23-pm.md` says the next build or test
  record ticks it with a pointer to `19-test.md` rows 19 to 25. I leave the ticking to the test, as I was told.
- When the public name is set, `show open` prints it to the terminal. That name is public by design, and the stream
  does not exist yet. Before AP-21 announces the page, a terminal on air would show an address not announced yet. AP-5
  or AP-21 should note this.

## Workflow observations

- Asking the public-address service for its scheme took one command, because I counted lines and did not print them.
  Where output may hold a name, counting is the safe way to read it, on air or off.
- The search turned up one more item written for the shared personal computer (AP-4 line 27 and ADR-002 line 33).
  Running the propagation grep when the decision on the first server was made would have caught it, as `23-pm.md`
  says.
