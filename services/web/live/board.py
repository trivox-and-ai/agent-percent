"""The answer of the page server to /board: the open tickets in the order they are taken, read from the board tool.

Read-only. The board tool is run as `board.py export --out - --statuses <file>` on the checkout, at most once every CACHE
seconds and one run at a time; its answer is kept. The file is the one infra/prod-server/board-status writes into its
state folder (AP-61): the columns of pushed ticket branches, laid over main's by the board tool, which also decides
whether the file can be used. The answer says where the columns come from: `statuses.source` is `branches` or `main`. The request chooses nothing but `key` (one ticket's texts, a full match of AP-n) and
`done` (only the value 1). Nothing of the request is echoed back, and nothing of the tool's error text is kept.
"""
import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parents[3]  # the checkout this server runs from; never taken from a request
CACHE = 20  # seconds the board tool's answer is kept
TIMEOUT = 10  # seconds one run of the board tool may take
KEY = re.compile(r"AP-[0-9]{1,6}")
FILE = re.compile(r"board/(backlog|todo|in-progress|in-review|done|cancelled)/[0-9]{3}-AP-[0-9]+\.md")
KITCHEN = re.compile(r"runs/AP-[0-9]+")
LINE = ("key", "title", "type", "side", "priority", "status", "rank")
CLOSED = ("done", "cancelled")
SOURCES = ("branches", "main")

_lock = threading.Lock()
_kept = {"data": None, "at": None, "tried": None, "stale": False}


def _log(why):
    print(f"board export failed ({why})", file=sys.stderr)


def statuses_file():
    """The fetcher's file, read where infra/prod-server/board-status writes it (its state_folder())."""
    base = os.environ.get("AGENT_PERCENT_BOARD_STATE")
    if not base:
        base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "agent-percent-board"
    return Path(base) / "columns.json"


def _run():
    """One run of the board tool; its data, or None. The tool's own output on failure is dropped."""
    command = [sys.executable, str(ROOT / "tools" / "board.py"), "--root", str(ROOT), "export", "--out", "-",
               "--statuses", str(statuses_file())]
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT, shell=False,
                              stdin=subprocess.DEVNULL, cwd=str(ROOT))
    except (OSError, subprocess.TimeoutExpired) as error:
        _log("timeout" if isinstance(error, subprocess.TimeoutExpired) else "not started")
        return None
    if done.returncode:
        _log(f"exit {done.returncode}")
        return None
    try:
        data = json.loads(done.stdout)
    except ValueError:
        _log("unreadable")
        return None
    return data if isinstance(data, dict) and isinstance(data.get("tickets"), list) else None


def _export(now):
    """(data, stale): the kept export, refreshed at most every CACHE seconds; stale when the last refresh failed."""
    with _lock:
        if _kept["tried"] is None or now - _kept["tried"] >= CACHE:
            data = _run()
            _kept["tried"] = now
            _kept["stale"] = data is None
            if data is not None:
                _kept["data"], _kept["at"] = data, now
        return _kept["data"], _kept["stale"]


def _line(ticket):
    """The fields of one list line. The request names in blocked_by never leave: they become one flag."""
    refs = ticket.get("open_blockers") or []
    return {"kind": "ticket", **{name: ticket.get(name, "") for name in LINE},
            "blocked_by": [ref for ref in refs if KEY.fullmatch(ref)],
            "blocked_by_request": any(not KEY.fullmatch(ref) for ref in refs),
            "file": ticket["file"] if FILE.fullmatch(ticket.get("file", "")) else "",
            "kitchen": ticket["kitchen"] if KITCHEN.fullmatch(ticket.get("kitchen", "")) else ""}


def board_answer(query, now):
    """(status, answer) for /board?<query>. `now` is a number of seconds on any clock that only goes forward."""
    params = parse_qs(query, keep_blank_values=True)
    keys = params.get("key")
    if keys is not None and (len(keys) != 1 or not KEY.fullmatch(keys[0])):
        return 400, {"error": "bad request"}
    data, stale = _export(now)
    if data is None:
        return 503, {"error": "the board could not be read"}
    tickets = {ticket["key"]: ticket for ticket in data["tickets"]}
    if keys is not None:
        ticket = tickets.get(keys[0])
        if ticket is None:
            return 404, {"error": "not found"}
        return 200, {"key": ticket["key"], "problem": ticket["problem"], "related": ticket["related"],
                     "comments": ticket["comments"], "definition_of_done": ticket["definition_of_done"]}
    shown = [tickets[key] for key in data["queue"] if key in tickets]
    if params.get("done") == ["1"]:
        shown += [ticket for ticket in data["tickets"] if ticket["status"] in CLOSED]
    return 200, {"fetched": _kept["at"], "now": now, "stale": stale, "statuses": _statuses(data),
                 "items": [_line(ticket) for ticket in shown]}


def _statuses(data):
    """Where the columns come from, in the closed words; anything else is main's, which invents no column."""
    found = data.get("statuses") if isinstance(data.get("statuses"), dict) else {}
    age = found.get("age")
    if found.get("source") not in SOURCES:
        return {"source": "main", "age": None}
    return {"source": found["source"], "age": age if isinstance(age, int) and not isinstance(age, bool) else None}
