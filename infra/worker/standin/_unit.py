"""The stand-in unit's supervisor (AP-64), started by the stand-in `systemd-run` in a session of its own: runs the
command in another session, writes the unit book entry, kills the command's group at RuntimeMaxSec (SIGKILL, so no EXIT
is written) and forgets the unit when the command ends (`--collect`)."""
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import _world as W  # noqa: E402

hostdir = Path(sys.argv[1])
spec = json.loads(sys.argv[2])
settings = W.settings(hostdir)
env = {"HOME": str(hostdir / "home"), "PATH": f"{W.HERE}:/usr/bin:/bin", **spec["env"]}
child = subprocess.Popen(spec["command"], cwd=spec["workdir"], env=env, start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
W.remember(hostdir.parent, child.pid)
entry = hostdir / "units" / f"{spec['unit']}.json"
entry.write_text(json.dumps({"supervisor": os.getpid(), "supervisor_start": W.start_of(os.getpid()),
                             "child": child.pid, "properties": spec["properties"], "env": sorted(spec["env"])}))
try:
    child.wait(timeout=None if settings["stuck"] else spec["runtime"])
except subprocess.TimeoutExpired:
    try:
        os.killpg(child.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    child.wait()
    W.bump(hostdir / "runtime-kills")
if spec["collect"]:
    entry.unlink(missing_ok=True)
else:
    entry.write_text(json.dumps({"state": "inactive"}))
