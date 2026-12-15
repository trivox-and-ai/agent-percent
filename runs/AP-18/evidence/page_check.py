"""Proof (b) of AP-18: the page check against the live page server, then seen to fail against broken servers.

Usage: python3 page_check.py <repository> <work folder>. Prints only counts and verdicts, never addresses or names.
"""
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

REPO, WORK = Path(sys.argv[1]), Path(sys.argv[2])
CHECK = REPO / "services" / "web" / "live" / "check.py"
PORT = 18018  # for the broken copies; on loopback only


def run_check(pid, title):
    done = subprocess.run([sys.executable, str(CHECK), str(pid)], capture_output=True, text=True, timeout=120)
    print(f"--- {title}: exit {done.returncode}")
    print(done.stdout.rstrip())
    if done.stderr.strip():
        print("the check itself failed:", done.stderr.strip().splitlines()[-1][:200])


def copy(name, old=None, new=None):
    tree = WORK / name
    if tree.exists():
        shutil.rmtree(tree)
    (tree / "services" / "web" / "live").mkdir(parents=True)
    (tree / "services" / "runner" / "results").mkdir(parents=True)
    (tree / "services" / "runner" / "results" / "agent.log").write_text("inner words\n")
    for part in ("serve.py", "index.html"):
        shutil.copy(REPO / "services" / "web" / "live" / part, tree / "services" / "web" / "live" / part)
    serve = tree / "services" / "web" / "live" / "serve.py"
    text = serve.read_text().replace('ADDRESS, PORT = "127.0.0.1", 8018', f'ADDRESS, PORT = "127.0.0.1", {PORT}')
    if old:
        assert text.count(old) == 1, name
        text = text.replace(old, new)
    serve.write_text(text)
    return serve


def started(serve):
    process = subprocess.Popen([sys.executable, str(serve)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            socket.create_connection(("127.0.0.1", PORT), timeout=1).close()
            return process
        except OSError:
            time.sleep(0.1)
    process.kill()
    raise SystemExit("the copy did not start")


live = int((REPO / "services" / "runner" / "results" / "page.pid").read_text())
run_check(live, "the live page server")

wide = subprocess.Popen([sys.executable, "-c", "import socket, time\ns = socket.socket()\ns.bind(('0.0.0.0', 0))\n"
                         "s.listen()\ntime.sleep(30)"])
time.sleep(1)
try:
    run_check(wide.pid, "broken: a process that listens on every address (it serves nothing)")
finally:
    wide.kill()
    wide.wait()

for name, old, new in [
    ("unchanged copy (control)", None, None),
    ("broken: the host check removed", 'if (self.headers.get("Host") or "").rsplit(":", 1)[0] not in HOSTS:', "if False:"),
    ("broken: a fifth route, any file of the results", "        else:\n            self.send_error(404)",
     '        else:\n            self.answer((self.results / address.path.lstrip("/")).read_bytes(), "text/plain")'),
]:
    process = started(copy("ap18-page", old, new))
    try:
        run_check(process.pid, name)
    finally:
        process.kill()
        process.wait()
shutil.rmtree(WORK / "ap18-page")
