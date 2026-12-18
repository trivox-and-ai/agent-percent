"""The page check of AP-25 in a real headless Chrome: the Lab's development block for each state, made up in a scratch
results folder, then each broken version of the page put into the copy (the text it replaces asserted to occur once)
and seen to fail, then the unchanged page again; last, two screenshots of the Lab with made-up state.

Heavy: a page server of a copy of the checkout on a free loopback port of its own (never the show's port 8018) and one
headless Chrome with a profile of its own; both are stopped at the end. No real state is read: the results folder, the
board and the development state are made up.

Run: python3 runs/AP-25/evidence/page_check.py [folder for the screenshots]
Prints one line per case ("pass" or "FAIL" and what the page showed); exit 1 when a case fails as it must not, or a
broken version passes."""
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from mutations import copy_checkout  # noqa: E402

DRIVER = HERE / "browser.mjs"
SHOW_PORT = 8018
NOW = time.time()
SINCE = NOW - 900


def hhmm(seconds):
    return time.strftime("%H:%M", time.gmtime(seconds))


def iso(seconds):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(seconds))


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    assert port != SHOW_PORT
    return port


def wait_for(address, seconds=20):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            with urllib.request.urlopen(address, timeout=2):
                return True
        except OSError:
            time.sleep(0.2)
    return False


MADE_UP_BOARD = {
    "in-progress/001-AP-900.md": ("AP-900", "Task", "in-progress", "A made-up ticket the developer builds"),
    "todo/001-AP-901.md": ("AP-901", "Story", "todo", "A made-up story that waits for its plan"),
    "backlog/001-AP-902.md": ("AP-902", "Bug", "backlog", "A made-up bug in the backlog"),
}


def make_up_board(tree):
    for column in ("backlog", "todo", "in-progress", "in-review", "done", "cancelled"):
        for ticket in (tree / "board" / column).glob("*.md"):
            ticket.unlink()
    readme = tree / "board" / "README.md"  # the made-up keys are above the real next free key
    readme.write_text(re.sub(r"Next free key: AP-[0-9]+", "Next free key: AP-903", readme.read_text()))
    for name, (key, kind, status, title) in MADE_UP_BOARD.items():
        path = tree / "board" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\nkey: {key}\ntitle: {title}\ntype: {kind}\nstatus: {status}\npriority: P2\nepic:\n"
                        f"ui: no\nestimate:\nblocked_by:\nsource: maintainer\ncreated: 2026-12-17\nupdated: 2026-12-17\n"
                        f"---\n\n## Problem\n\nMade up for a screenshot.\n\n## Definition of Done\n\n- [ ] made up\n")


class Heavy:
    """The copy, its page server and one headless Chrome; `stop()` ends both."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.tree = self.folder / "tree"
        copy_checkout(self.tree)
        make_up_board(self.tree)
        self.results = self.tree / "services" / "runner" / "results"
        self.results.mkdir(parents=True, exist_ok=True)
        self.port, self.devtools = free_port(), free_port()
        self.server = self.chrome = None

    def start_server(self):
        env = {**os.environ, "AGENT_PERCENT_PORT": str(self.port)}
        env.pop("AGENT_PERCENT_HOST", None)
        env.pop("AGENT_PERCENT_CV", None)
        self.server = subprocess.Popen([sys.executable, str(self.tree / "services" / "web" / "live" / "serve.py")],
                                       env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not wait_for(f"http://127.0.0.1:{self.port}/lab"):
            raise SystemExit("the copy's page server did not start")

    def stop_server(self):
        if self.server:
            self.server.send_signal(signal.SIGTERM)
            self.server.wait(timeout=10)
            self.server = None

    def start_chrome(self):
        profile = self.folder / "chrome-profile"
        self.chrome = subprocess.Popen(
            ["google-chrome", "--headless=new", f"--remote-debugging-port={self.devtools}", f"--user-data-dir={profile}",
             "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-gpu", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not wait_for(f"http://127.0.0.1:{self.devtools}/json/version"):
            raise SystemExit("the headless Chrome did not start")

    def stop(self):
        self.stop_server()
        if self.chrome:
            self.chrome.terminate()
            try:
                self.chrome.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.chrome.kill()
            self.chrome = None

    def url(self, path="/lab"):
        return f"http://127.0.0.1:{self.port}{path}"

    def browser(self, *arguments, timeout=60):
        done = subprocess.run(["node", str(DRIVER), arguments[0], str(self.devtools), *map(str, arguments[1:])],
                              capture_output=True, text=True, timeout=timeout)
        if done.returncode:
            raise RuntimeError("the browser driver failed: " + done.stderr.strip()[:200])
        return [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]

    def state(self, data, age=0):
        path = self.results / "dev-state.json"
        if data is None:
            path.unlink(missing_ok=True)
            return
        path.write_text(json.dumps(data))
        os.utime(path, (time.time() - age, time.time() - age))


def made_up(state="working", line=None, alarms=(), operational=("thinking", "The agent is at work on the speedrun.")):
    lines = {
        "working": f"Development works: AP-900, build (developer), since {hhmm(SINCE)} UTC.",
        "resting": "Development rests, waiting for a human decision. It works only while the maintainer's session is "
                   "open; there is no autonomous foreman yet.",
        "tokens": f"Development waits for some tokens until {hhmm(NOW + 3600)} UTC.",
        "unknown": "The state of development is not known right now.",
    }
    work = [{"ticket": "AP-900", "title": "A made-up ticket the developer builds", "stage": "build",
             "action": "builds the change, its tests and its documents", "since": iso(SINCE),
             "next": [{"step": "compliance", "if": "built"}], "expected": "compliance"}] if state == "working" else []
    return {"version": 1, "written": iso(time.time()), "state": state, "line": line or lines[state],
            "operational": {"state": operational[0], "line": operational[1]},
            "agents": [{"name": "developer", "role": "Plans and builds a ticket.", "has_file": False,
                        "at_work": bool(work), "work": work}],
            "foreman": False, "alarms": list(alarms), "monitor": "fresh" if alarms else "absent", "refused": 0}


DISK = "disk nearly full: the lab records no new films and builds no images"
MEMORY = "memory low on the server: the show may be slow"
MARKUP = '<img src=x onerror="document.title=1">'
DAY = 86400


def cases():
    """(name, state written, age of the file in s, viewer's clock shift in ms, check of what the page shows)."""
    resting_op = ("resting", "Resting, and waiting for a human decision.")
    stale = made_up()
    return [
        ("working: ticket and stage", made_up(), 0, 0,
         lambda s: s["state"] == "working" and s["line"] == made_up()["line"]
         and s["op"] == "Speedrun agent: The agent is at work on the speedrun."),
        ("resting, waiting for a human decision", made_up("resting", operational=resting_op), 0, 0,
         lambda s: s["state"] == "resting" and s["line"].startswith("Development rests, waiting for a human decision.")
         and s["op"] == "Speedrun agent: Resting, and waiting for a human decision."),
        ("waiting for tokens", made_up("tokens", operational=("tokens", "Waiting for some tokens.")), 0, 0,
         lambda s: s["state"] == "tokens" and s["line"].startswith("Development waits for some tokens until")),
        ("unknown, from the file", made_up("unknown"), 0, 0,
         lambda s: s["state"] == "unknown" and s["line"] == "The state of development is not known right now."),
        ("a file 120 s old: not known, last seen", stale, 120, 0,
         lambda s: s["state"] == "unknown"
         and s["line"] == f"The state of development is not known (last seen {stale['written'][11:16]} UTC)."
         and s["op"] == ""),
        ("a clock step: the file a day in the future", made_up(), -DAY, 0,
         lambda s: s["state"] == "unknown" and s["line"].startswith("The state of development is not known")),
        ("no file at all", None, 0, 0,
         lambda s: s["state"] == "unknown" and s["line"] == "The state of development is not known right now."),
        ("the viewer's clock a day ahead: the same line", made_up(), 0, DAY * 1000,
         lambda s: s["state"] == "working" and s["line"] == made_up()["line"]),
        ("the viewer's clock a day behind: the same line", made_up(), 0, -DAY * 1000,
         lambda s: s["state"] == "working" and s["line"] == made_up()["line"]),
        ("one line per alarm, under the state line", made_up(alarms=[DISK, MEMORY]), 0, 0,
         lambda s: s["alarms"] == [DISK, MEMORY] and s["state"] == "working" and s["line"] == made_up()["line"]),
        ("50 alarm lines in the file: 10 drawn", made_up(alarms=[f"{MEMORY} {n}" for n in range(50)]), 0, 0,
         lambda s: len(s["alarms"]) == 10),
        ("an alarm line with markup is shown as text", made_up(alarms=[MARKUP]), 0, 0,
         lambda s: s["alarms"] == [MARKUP] and s["markup"] == 0),
        ("alarms with the state not known", made_up("unknown", alarms=[DISK]), 0, 0,
         lambda s: s["state"] == "unknown" and s["alarms"] == [DISK]),
    ]


# (name, [(old, new)], the cases that must fail)
BREAKS = [
    ("the page reads a wrong key", [("  let line = fresh ? devText(found.line) : \"\";\n",
                                     "  let line = fresh ? devText(found.lines) : \"\";\n")],
     ["working: ticket and stage"]),
    ("the page decides the age by the viewer's clock",
     [('  const age = answer && typeof answer.age === "number" ? answer.age : null;\n',
       '  const age = found && typeof found.written === "string" ? (Date.now() - Date.parse(found.written)) / 1000 : null;\n')],
     ["the viewer's clock a day ahead: the same line", "the viewer's clock a day behind: the same line"]),
    ("a negative age believed (clock step)", [("age !== null && age >= -5 && age < DEV_STALE", "age !== null && age < DEV_STALE")],
     ["a clock step: the file a day in the future"]),
    ("the stale limit at 900 s", [("const DEV_STALE = 90;", "const DEV_STALE = 900;")],
     ["a file 120 s old: not known, last seen"]),
    ("alarm lines set as markup", [("    item.textContent = text;\n    return item;\n  }));\n}\nasync function devRead()",
                                    "    item.innerHTML = text;\n    return item;\n  }));\n}\nasync function devRead()")],
     ["an alarm line with markup is shown as text"]),
    ("no draw cap", [(".slice(0, DEV_ALARMS)", "")], ["50 alarm lines in the file: 10 drawn"]),
    ("two alarms collapse into one", [("alarms.slice(0, DEV_ALARMS)", "alarms.slice(0, 1)")],
     ["one line per alarm, under the state line"]),
    ("the alarms replace the state line", [('  devId("dev-line").textContent = line;\n',
                                            '  devId("dev-line").textContent = (fresh && found.alarms && found.alarms[0]) || line;\n')],
     ["one line per alarm, under the state line"]),
]


def run_cases(heavy, chosen=None):
    results = {}
    for name, data, age, shift, check in cases():
        if chosen and name not in chosen:
            continue
        heavy.state(data, age)
        seen = heavy.browser("read", heavy.url(), 1500, shift)[0]
        results[name] = (check(seen), seen)
    return results


def main(arguments):
    shots = Path(arguments[0]) if arguments else None
    wrong = 0
    with tempfile.TemporaryDirectory() as folder:
        heavy = Heavy(folder)
        page = heavy.tree / "services" / "web" / "live" / "index.html"
        original = page.read_text()
        try:
            heavy.start_server()
            heavy.start_chrome()
            print("--- the page as built")
            for name, (ok, seen) in run_cases(heavy).items():
                wrong += not ok
                print(f"{'pass' if ok else 'FAIL'} | {name} | {seen['state']} | {seen['line']} | {seen['op']} | "
                      f"{len(seen['alarms'])} alarm line(s)")
            for name, edits, must_fail in BREAKS:
                text = original
                for old, new in edits:
                    assert text.count(old) == 1, f"{name}: the text to replace occurs {text.count(old)} times"
                    text = text.replace(old, new)
                page.write_text(text)  # the server reads index.html on every request
                try:
                    found = run_cases(heavy, must_fail)
                finally:
                    page.write_text(original)
                caught = all(not ok for ok, _ in found.values())
                wrong += not caught
                print(f"--- broken: {name}: {'failed, as it must' if caught else 'NOT CAUGHT'}")
                for case, (ok, seen) in found.items():
                    print(f"{'pass' if ok else 'FAIL'} | {case} | {seen['state']} | {seen['line']} | "
                          f"{len(seen['alarms'])} alarm line(s)")
            print("--- the unchanged page again")
            for name, (ok, seen) in run_cases(heavy).items():
                wrong += not ok
                print(f"{'pass' if ok else 'FAIL'} | {name}")
            if shots:
                heavy.state(made_up(alarms=[DISK]))
                for width, height, mobile in ((1440, 900, 0), (390, 844, 1)):
                    file = shots / f"lab-dev-{width}.png"
                    seen = heavy.browser("shot", heavy.url(), width, height, mobile, file, 2500)[0]
                    ok = seen["scroll"] <= 0
                    wrong += not ok
                    print(f"{'pass' if ok else 'FAIL'} | screenshot {file.name} | horizontal overflow {seen['scroll']} px")
                old = '  section[data-screen="lab"], section[data-screen="cv"] { max-width: 46rem; min-width: 0; }\n'
                assert original.count(old) == 1, "the Lab section's rule occurs more than once"
                page.write_text(original.replace(old, old.replace(" min-width: 0;", "")))
                try:
                    seen = heavy.browser("shot", heavy.url(), 390, 844, 1, Path(folder) / "broken-390.png", 2500)[0]
                finally:
                    page.write_text(original)
                caught = seen["scroll"] > 0
                wrong += not caught
                print(f"--- broken: the Lab section may not shrink below its content: "
                      f"{'failed, as it must' if caught else 'NOT CAUGHT'} | horizontal overflow {seen['scroll']} px at 390")
        finally:
            heavy.stop()
    print(f"{wrong} wrong")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
