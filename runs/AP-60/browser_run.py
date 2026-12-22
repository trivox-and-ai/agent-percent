"""AP-60's heavy run (condition 11 of runs/AP-60/06-plan-decision.md): the browser checks of
services/runner/lab_table_browser.mjs on a copy of this checkout, served by its own page server on a free loopback
port and read by one headless Chrome with a profile of its own. Both are stopped at the end, by their process.

Order: (1) the copy's real board, unchanged: checks B and D on main's page, then on the change, and the screenshot
lab-1280-board.png (condition 8); (2) a made-up board and a made-up development state: B and D on main's page (the
"seen to fail on the current list"), then every check on the change, then each broken version of the page (the text it
replaces must occur once) with the checks that must fail, then the change again, then lab-1280.png and lab-390.png.

Heavy: run it only in the heavy slot. It never uses the show's port, checkout, results or state folders: the board's
column file is looked for in an empty folder of the run, and the development state is a made-up file in the copy.

Run: python3 -B runs/AP-60/browser_run.py <empty folder for the screenshots> [scratch folder]
Exit 1 when a check fails where it must pass or passes where it must fail."""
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

ROOT = Path(__file__).resolve().parents[2]
DRIVER = "services/runner/lab_table_browser.mjs"
PAGE = "services/web/live/index.html"
SHOW_PORT = 8018

# Made-up tickets: invented titles, keys above every real one, no name of anybody.
LONG = ("Example story with a long title: the map shows every route the agent took today, with the deaths marked and the "
        "fastest way drawn on top too")
FIXTURE = {
    "in-review/001-AP-900.md": ("AP-900", "Task", "Example task: the overlay shows the split times", ""),
    "todo/001-AP-902.md": ("AP-902", "Bug", "Example bug: the clock stops when the picture pauses", ""),
    "todo/002-AP-903.md": ("AP-903", "Story", LONG, "AP-902"),
    "backlog/001-AP-901.md": ("AP-901", "Story", "Example story: the map shows the route taken", ""),
    "backlog/002-AP-904.md": ("AP-904", "Task", "Example task: the replay starts from the best attempt", ""),
}
assert len(LONG) == 140, len(LONG)


def dev_state():
    """A made-up development state in the writer's shape: the backlog ticket AP-901 at build by the developer."""
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    work = [{"ticket": "AP-901", "title": "Example story: the map shows the route taken", "stage": "build",
             "action": "builds the change, its tests and its documents", "since": now,
             "next": [{"step": "compliance", "if": "built"}], "expected": "compliance"}]
    return {"version": 1, "written": now, "state": "working", "line": "Development works: AP-901, build (developer).",
            "operational": {"state": "resting", "line": "Resting, and waiting for a human decision."},
            "agents": [{"name": "developer", "role": "Plans and builds a ticket.", "has_file": False, "at_work": True,
                        "work": work}], "foreman": False, "alarms": [], "monitor": "absent", "refused": 0}


# (name, [(old, new)], checks that must fail)
BREAKS = [
    ("the bar removed", [('  <div id="lab-views"><h3 id="lab-view">Backlog</h3></div>\n', "")], ["A"]),
    ("#board .b-row as a flex row", [("  #board .b-row > td { border-top: 1px solid var(--line); }\n",
                                      "  #board .b-row > td { border-top: 1px solid var(--line); }\n  #board .b-row { display: flex; }\n")],
     ["B"]),
    (".b-wide kept on a phone with nowrap titles",
     [("@media (max-width: 600px) { #board .b-wide { display: none; } ", "@media (max-width: 600px) { "),
      ("                              #board .b-open { white-space: normal; overflow-wrap: anywhere; } }\n",
       "                              #board .b-open { white-space: nowrap; overflow: visible; } }\n")],
     ["D the table's frame does not scroll"]),
    ("the same, and the frame's overflow removed",
     [("@media (max-width: 600px) { #board .b-wide { display: none; } ", "@media (max-width: 600px) { "),
      ("                              #board .b-open { white-space: normal; overflow-wrap: anywhere; } }\n",
       "                              #board .b-open { white-space: nowrap; overflow: visible; } }\n"),
      ("  #board .b-frame { overflow-x: auto; max-width: 100%; margin: 0 0 16px; }\n", "  #board .b-frame { margin: 0 0 16px; }\n")],
     ["D the page does not scroll sideways"]),
    ("Story set to #2e6b36", [("--t-story: #5fcf6f;", "--t-story: #2e6b36;")], ["E"]),
    ("the edge removed", [("  #board .b-row.b-work > td:first-child { box-shadow: inset 4px 0 0 var(--thought); }\n", "")], ["G"]),
]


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


def copy_checkout(target):
    names = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                           capture_output=True, check=True).stdout.split(b"\0")
    for name in filter(None, names):
        source = ROOT / os.fsdecode(name)
        if source.is_file() and not source.is_symlink():
            (target / os.fsdecode(name)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target / os.fsdecode(name))
    subprocess.run(["git", "init", "-q", str(target)], check=True)


def make_up_board(tree):
    for column in ("backlog", "todo", "in-progress", "in-review", "done", "cancelled"):
        for ticket in (tree / "board" / column).glob("*.md"):
            ticket.unlink()
    readme = tree / "board" / "README.md"
    readme.write_text(re.sub(r"Next free key: AP-[0-9]+", "Next free key: AP-905", readme.read_text()))
    for name, (key, kind, title, blocked) in FIXTURE.items():
        path = tree / "board" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\nkey: {key}\ntitle: \"{title}\"\ntype: {kind}\nstatus: {name.split('/')[0]}\npriority: P2\nepic:\n"
                        f"ui: no\nestimate:\nblocked_by: {blocked}\nsource: maintainer\ncreated: 2026-12-22\n"
                        f"updated: 2026-12-22\n---\n\n## Problem\n\nMade up for a screenshot.\n\n## Definition of Done\n\n"
                        f"- [ ] made up\n")
    done = subprocess.run([sys.executable, "-B", str(tree / "tools" / "board.py"), "--root", str(tree), "validate"],
                          capture_output=True, text=True)
    return done.returncode, (done.stdout + done.stderr).strip().splitlines()[-1:]


class Heavy:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.tree = self.folder / "tree"
        copy_checkout(self.tree)
        self.results = self.tree / "services" / "runner" / "results"
        self.results.mkdir(parents=True, exist_ok=True)
        (self.results / "dev-state.json").unlink(missing_ok=True)
        self.columns = self.folder / "board-state"  # empty: the board's own columns, as on a server without the fetcher
        self.columns.mkdir()
        self.port, self.devtools = free_port(), free_port()
        self.server = self.chrome = None
        self.pids = []

    def start_server(self):
        env = {**os.environ, "AGENT_PERCENT_PORT": str(self.port), "AGENT_PERCENT_BOARD_STATE": str(self.columns)}
        for name in ("AGENT_PERCENT_HOST", "AGENT_PERCENT_CV", "AGENT_PERCENT_DEV_REPO", "AGENT_PERCENT_DEV_WORK"):
            env.pop(name, None)
        self.server = subprocess.Popen([sys.executable, "-B", str(self.tree / "services" / "web" / "live" / "serve.py")],
                                       env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        self.pids.append(self.server.pid)
        if not wait_for(f"http://127.0.0.1:{self.port}/lab"):
            raise SystemExit("the copy's page server did not start")

    def stop_server(self):
        if self.server:
            os.killpg(self.server.pid, signal.SIGTERM)
            self.server.wait(timeout=10)
            self.server = None

    def start_chrome(self):
        self.chrome = subprocess.Popen(
            ["google-chrome", "--headless=new", f"--remote-debugging-port={self.devtools}", "--remote-debugging-address=127.0.0.1",
             f"--user-data-dir={self.folder / 'chrome-profile'}", "--no-first-run", "--no-default-browser-check",
             "--disable-extensions", "--disable-gpu", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        self.pids.append(self.chrome.pid)
        if not wait_for(f"http://127.0.0.1:{self.devtools}/json/version"):
            raise SystemExit("the headless Chrome did not start")

    def stop(self):
        self.stop_server()
        if self.chrome:
            os.killpg(self.chrome.pid, signal.SIGTERM)
            try:
                self.chrome.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(self.chrome.pid, signal.SIGKILL)
                self.chrome.wait(timeout=10)
            self.chrome = None

    def left(self):
        """Processes of the run's groups still alive (expected: none)."""
        found = subprocess.run(["ps", "-o", "pid=", "-g", ",".join(map(str, self.pids))], capture_output=True, text=True)
        return found.stdout.split()

    def page(self, text):
        (self.tree / PAGE).write_text(text)  # the page server reads index.html on every request

    def state(self):
        (self.results / "dev-state.json").write_text(json.dumps(dev_state()))  # its age is 0 by the server's clock

    def measure(self):
        done = subprocess.run(["node", str(self.tree / DRIVER), str(self.devtools), str(self.port), "measure"],
                              capture_output=True, text=True, timeout=180)
        if done.returncode:
            raise RuntimeError("the browser driver failed: " + done.stderr.strip()[:200])
        return [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]

    def shot(self, width, file):
        done = subprocess.run(["node", str(self.tree / DRIVER), str(self.devtools), str(self.port), "shot", str(width), str(file)],
                              capture_output=True, text=True, timeout=120)
        if done.returncode:
            raise RuntimeError("the browser driver failed: " + done.stderr.strip()[:200])
        return json.loads(done.stdout.splitlines()[-1])


def show(lines, only=None):
    for line in lines:
        if only is None or line["check"][0] in only:
            print(f"{'pass' if line['ok'] else 'FAIL'} {line['size']} | {line['check']} | {line['detail']}", flush=True)


def picked(lines, names):
    return [line for line in lines if any(line["check"].startswith(name) for name in names)]


def main(arguments):
    shots = Path(arguments[0])
    if not shots.is_dir() or any(shots.iterdir()):
        raise SystemExit("give an empty folder for the screenshots")
    scratch = Path(arguments[1]) if len(arguments) > 1 else None
    wrong, began = 0, time.monotonic()
    with tempfile.TemporaryDirectory(dir=scratch) as folder:
        heavy = Heavy(folder)
        change = (heavy.tree / PAGE).read_text()
        main_page = subprocess.run(["git", "-C", str(ROOT), "show", f"main:{PAGE}"], capture_output=True, text=True,
                                   check=True).stdout
        main_commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "main"], capture_output=True, text=True,
                                     check=True).stdout.strip()
        try:
            heavy.start_chrome()
            heavy.start_server()
            print(f"--- (1) the real board of the copy; main's page is that of {main_commit}", flush=True)
            for name, text, must in (("main's page", main_page, False), ("the change", change, True)):
                heavy.page(text)
                lines = picked(heavy.measure(), ["B", "D"])
                print(f"--- {name}, real board: checks B and D must {'pass' if must else 'fail somewhere'}", flush=True)
                show(lines)
                ok = all(line["ok"] for line in lines) if must else not all(line["ok"] for line in lines)
                wrong += not ok
            print(f"shot {heavy.shot(1280, shots / 'lab-1280-board.png')}", flush=True)
            heavy.stop_server()

            code, said = make_up_board(heavy.tree)
            print(f"--- (2) the made-up board: board.py validate exit {code}: {' '.join(said)}", flush=True)
            wrong += code != 0
            heavy.start_server()
            heavy.page(main_page)
            heavy.state()
            lines = picked(heavy.measure(), ["B", "D"])
            print("--- main's page, made-up board: B and D must fail somewhere (the current list)", flush=True)
            show(lines)
            wrong += all(line["ok"] for line in lines)
            heavy.page(change)
            heavy.state()
            lines = heavy.measure()
            print("--- the change, made-up board: every check must pass", flush=True)
            show(lines)
            wrong += not all(line["ok"] for line in lines)
            for name, edits, must_fail in BREAKS:
                text = change
                for old, new in edits:
                    assert text.count(old) == 1, f"{name}: the text to replace occurs {text.count(old)} times"
                    text = text.replace(old, new)
                heavy.page(text)
                heavy.state()
                try:
                    lines = picked(heavy.measure(), must_fail)
                finally:
                    heavy.page(change)
                caught = any(not line["ok"] for line in lines)
                wrong += not caught
                print(f"--- broken: {name}: {'failed, as it must' if caught else 'NOT CAUGHT'}", flush=True)
                show([line for line in lines if not line["ok"]] or lines)
            heavy.state()
            lines = heavy.measure()
            print("--- the change again: every check must pass", flush=True)
            show(lines)
            wrong += not all(line["ok"] for line in lines)
            for width in (1280, 390):
                heavy.state()
                print(f"shot {heavy.shot(width, shots / f'lab-{width}.png')}", flush=True)
        finally:
            heavy.stop()
            left = heavy.left()
            ports = [port for port in (heavy.port, heavy.devtools) if not free(port)]
            print(f"--- stopped: processes of the run left: {len(left)}; its ports still taken: {len(ports)}", flush=True)
            wrong += bool(left) + bool(ports)
    print(f"{wrong} wrong; {time.monotonic() - began:.0f} s")
    return 1 if wrong else 0


def free(port):
    with socket.socket() as probe:  # a port still listening is taken; one in TIME_WAIT after the run is not
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
