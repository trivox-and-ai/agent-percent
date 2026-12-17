"""DoD 3 of AP-25, measured on the page: with nobody connected, both systems show the resting message within a minute.

What runs, all in a scratch folder and all stopped at the end (heavy: run only in the heavy slot):
- a copy of the checkout, its page server on a free loopback port of its own (never the show's port 8018), and one
  headless Chrome that watches the copy's Lab screen (/lab), which asks only for /board and /dev-state: it never asks
  for the story or the picture, so it never counts as a viewer and never keeps the speedrun agent awake (the copy's
  `watched` file is asserted absent at the end);
- a made-up development repository, work folder, markers' folder, usage cache and monitor folder;
- the stand-in session: a shell script named `claude` (so the kernel names the process `claude`) that sleeps, started
  in the work folder in a process group of its own, stopped by its pid file;
- the speedrun agent: the copy's own `services/runner/agent/agent.py --ideas 0`, which asks the lab for its best attempt
  and waits (a stand-in beat keeps the wait alive; no lab, no game and no model run); when the maintainer leaves it gets
  SIGHUP, as from a closed terminal, and writes its own rest event;
- the exporter, the copy's `tools/devstate.py export`, run in a loop every INTERVAL seconds (a stand-in for the user
  timer, which only the follow-up ticket AP-47 installs and measures).

Each run: a stage is begun, the page shows "working" and the agent at work; right after an export ends (the worst
phase) the session and the agent are stopped; the time until the page shows both resting lines is measured. Three runs
at 20 s, each must be under 60 s; one run at 120 s, which must go over 60 s (the broken version).

Run: python3 runs/AP-25/evidence/within_minute.py      prints fixed words and seconds only; exit 1 when a run is wrong
"""
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from page_check import DRIVER, Heavy  # noqa: E402

WORKING = "Development works: AP-900, build (developer)"
AT_WORK = "Speedrun agent: The agent is at work on the speedrun."
RESTING = "Development rests, waiting for a human decision."
AGENT_RESTS = "Speedrun agent: Resting, and waiting for a human decision."
LIMIT = 200  # s a run waits for a line before it gives up


class World:
    def __init__(self, heavy):
        self.heavy, folder = heavy, heavy.folder
        self.repo, self.work, self.marks = folder / "dev", folder / "work", folder / "marks"
        self.cache, self.monitor, self.bin = folder / "cache", folder / "monitor", folder / "bin"
        for made in (self.repo, self.work, self.cache, self.monitor, self.bin):
            made.mkdir()
        git = lambda *a: subprocess.run(["git", "-C", str(self.repo), *a], check=True, capture_output=True)  # noqa
        git("init", "-q", "-b", "main")
        (self.repo / "board" / "in-progress").mkdir(parents=True)
        (self.repo / "board" / "in-progress" / "001-AP-900.md").write_text("---\ntitle: A made-up ticket\n---\n")
        (self.repo / ".claude" / "agents").mkdir(parents=True)
        (self.repo / ".claude" / "agents" / "tester.md").write_text("---\ndescription: Tests a change.\n---\n")
        git("add", "-A")
        git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--no-verify", "-m", "start")
        (self.bin / "claude").write_text("#!/bin/sh\nsleep 3600\n")
        (self.bin / "claude").chmod(0o755)
        self.env = {**os.environ, "AGENT_PERCENT_DEV_REPO": str(self.repo), "AGENT_PERCENT_DEV_WORK": str(self.work),
                    "AGENT_PERCENT_DEV_STATE": str(self.marks), "XDG_CACHE_HOME": str(self.cache),
                    "AGENT_PERCENT_MONITOR_STATE": str(self.monitor)}
        results = heavy.results
        (results / "in").mkdir(exist_ok=True)
        (results / "level.json").write_text(json.dumps({"goals": [], "lines": []}))
        self.exported = threading.Event()
        self.stop = threading.Event()

    def devstate(self, *arguments):
        return subprocess.run([sys.executable, str(self.heavy.tree / "tools" / "devstate.py"), *arguments],
                              env=self.env, capture_output=True, text=True, timeout=30)

    def exporter(self, interval):
        """The stand-in for the user timer: an export every `interval` seconds."""
        while not self.stop.is_set():
            self.devstate("export")
            self.exported.set()
            self.stop.wait(interval)

    def beat(self):
        """The stand-in for the lab's beat, so that the waiting agent does not stop by itself."""
        while not self.stop.is_set():
            (self.heavy.results / "beat.json").write_text(json.dumps({"at": time.time(), "phase": "ready"}))
            self.stop.wait(2)

    def session(self):
        process = subprocess.Popen([str(self.bin / "claude")], cwd=self.work, start_new_session=True)
        (self.heavy.folder / "session.pid").write_text(str(process.pid))
        return process

    def agent(self):
        return subprocess.Popen([sys.executable, str(self.heavy.tree / "services" / "runner" / "agent" / "agent.py"),
                                 "--ideas", "0"], env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def watch(heavy, until, seconds=LIMIT):
    """Watches the Lab until `until(line, op)`; the time of that moment, or None."""
    watcher = subprocess.Popen(["node", str(DRIVER), "watch", str(heavy.devtools), heavy.url(), str(seconds)],
                               stdout=subprocess.PIPE, text=True)
    last = None
    try:
        for row in watcher.stdout:
            seen = last = json.loads(row)
            if until(seen["line"], seen["op"]):
                return seen["t"]
        print(f"  the page still showed: {last['line'] if last else 'nothing'} | {last['op'] if last else ''}",
              flush=True)
        return None
    finally:
        watcher.kill()
        watcher.wait()


def one_run(world, heavy):
    """Seconds from the stop of the session and the agent to the page's two resting lines, or None."""
    world.devstate("begin", "AP-900", "build", "developer")
    session, agent = world.session(), world.agent()
    try:
        if watch(heavy, lambda line, op: line.startswith(WORKING) and op == AT_WORK) is None:
            print("  the page never showed the stage and the agent at work", flush=True)
            return None
        world.exported.clear()
        world.exported.wait(LIMIT)  # the worst phase: right after an export
        os.killpg(int((heavy.folder / "session.pid").read_text()), signal.SIGTERM)  # the maintainer leaves
        agent.send_signal(signal.SIGHUP)  # the terminal of the show is closed
        stopped = time.time()
        session.wait(10)
        agent.wait(30)
        seen = watch(heavy, lambda line, op: line.startswith(RESTING) and op == AGENT_RESTS)
        return None if seen is None else seen - stopped
    finally:
        for process in (session, agent):
            if process.poll() is None:
                process.kill()
                process.wait()
        try:
            os.killpg(session.pid, signal.SIGKILL)  # the script's sleep, if it is still there
        except ProcessLookupError:
            pass


def measure(heavy, world, interval, runs):
    world.stop.clear()
    threads = [threading.Thread(target=world.exporter, args=(interval,), daemon=True),
               threading.Thread(target=world.beat, daemon=True)]
    for thread in threads:
        thread.start()
    try:
        return [one_run(world, heavy) for _ in range(runs)]
    finally:
        world.stop.set()
        for thread in threads:
            thread.join(timeout=interval + 30)


def main(only=None):
    wrong = 0
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        heavy = Heavy(folder)
        try:
            world = World(heavy)
            heavy.start_server()
            heavy.start_chrome()
            plan = ((20, 3, "under"), (120, 1, "over"))
            for interval, runs, must in [step for step in plan if not only or step[0] == only]:
                for number, seconds in enumerate(measure(heavy, world, interval, runs), 1):
                    ok = seconds is not None and (seconds < 60 if must == "under" else seconds > 60)
                    wrong += not ok
                    shown = "never" if seconds is None else f"{seconds:.1f} s"
                    label = "pass" if must == "under" else "failed, as it must" if ok else "NOT CAUGHT"
                    print(f"{label if ok or must == 'over' else 'FAIL'} | exporter every {interval} s, run {number}: "
                          f"both resting lines on the page {shown} after the stop (must be {must} 60 s)", flush=True)
            story = (heavy.results / "story.jsonl").read_text().splitlines()
            rests = [event for event in map(json.loads, story) if event.get("kind") == "rest"]
            whys = [event.get("why") for event in rests]
            own = bool(rests) and set(whys) == {"away"}
            wrong += not own
            print(f"{'pass' if own else 'FAIL'} | the agent's resting lines came from its own rest events: "
                  f"{len(rests)} rest event(s) written by agent.py, with the reasons {whys}")
            awake = (heavy.results / "watched").exists()
            wrong += awake
            print(f"{'FAIL' if awake else 'pass'} | the browser never counted as a viewer: no 'watched' file")
        finally:
            world.stop.set() if "world" in locals() else None
            heavy.stop()
    print(f"{wrong} wrong")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else None))
