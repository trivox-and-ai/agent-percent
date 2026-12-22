"""Runs the pool under a Python audit hook (AP-64 tests): every process it starts and every socket it opens is written,
one JSON line each, to the file named by AP_POOL_AUDIT. Usage: python3 -B audit_run.py <pool.py> <arguments>..."""
import json
import os
import runpy
import sys

LOG = os.environ["AP_POOL_AUDIT"]


def hook(event, args):
    if event == "subprocess.Popen":
        entry = {"event": "popen", "argv": [os.fsdecode(a) for a in (args[1] or [args[0]])]}
    elif event in ("socket.connect", "socket.getaddrinfo", "socket.bind"):
        entry = {"event": event}
    else:
        return
    with open(LOG, "a") as out:
        out.write(json.dumps(entry) + "\n")


sys.addaudithook(hook)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
