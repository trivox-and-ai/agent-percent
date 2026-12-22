"""The stand-in worker's shared part (AP-64). Not a test and not run by itself: `ssh`, `systemd-run`, `systemctl`,
`ap-worker-info`, `podman` and `nproc` beside it import it. Notes: infra/worker/POOL.md, "The stand-in".

A stand-in world is a folder: `<world>/<host>/` for each stand-in worker, holding `settings.json` (optional), `home/`
(the worker user's home), `units/` (the unit book) and a few counters; `<world>/log.jsonl` logs every command and
`<world>/pids/` names every process the stand-in started. The world is `AGENT_PERCENT_STANDIN` when set, else the folder
`world` beside the registry folder `AGENT_PERCENT_WORKERS`. Hosts must be in the documentation ranges.
"""
import ipaddress
import json
import os
import time
from pathlib import Path

GIB = 1 << 30
HERE = Path(__file__).resolve().parent
DOCUMENTATION = [ipaddress.ip_network(net) for net in ("192.0.2.0/24", "2001:db8::/32")]
DEFAULTS = {
    "mode": "answer",        # answer | silent | timeout | refused | hostkey | garbage
    "disabled": False,       # ap-worker-info says enabled: false
    "full": False,           # ap-worker-info says 1 GiB free
    "slow": False,           # the maintainer is at the desk, and ap-worker-info pauses 1 s between its two writes
    "cut": None,             # seconds after which every SSH connection still open is cut (exit 255); the one that
                             # starts a job (its command names run.sh) is held open until then and always cut
    "stuck": False,          # systemctl is-active says active for ever, and RuntimeMaxSec is not enforced
    "corrupt": False,        # after a sha256sum listing, one byte is added to the job's first file
    "rsync_refused": False,  # SSH refuses the key for rsync's connections only
    "hostkey_for": None,     # the address the host-key message names (default: the host)
    "garbage": "this is not JSON",
    "garbage_hex": None,     # garbage given as bytes (hex), for output that is not UTF-8
    "enabled_raw": None,     # the JSON text written for state.enabled instead of true or false
    "vanish": False,         # after a sha256sum listing, the job's last file is removed
    "stderr_says": None,     # any other remote command prints this on stderr and fails
    "name": "standin",       # worker.name in ap-worker-info
    "cpus": 6,
    "memory_max": "16G",
    "disk_size": 200 * GIB,
    "disk_free": 150 * GIB,
    "mem_available": 12 * GIB,
    "pause": 0.3,
    "padding": 0,            # bytes of padding added to ap-worker-info's output
    "podman_images": 0,      # bytes of images podman reports
}


def world():
    if os.environ.get("AGENT_PERCENT_STANDIN"):
        return Path(os.environ["AGENT_PERCENT_STANDIN"])
    if os.environ.get("AGENT_PERCENT_WORKERS"):
        return Path(os.environ["AGENT_PERCENT_WORKERS"]).absolute().parent / "world"
    return None


def documentation(host):
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    return any(address in net for net in DOCUMENTATION)


def host_dir():
    """The host folder of a worker-side stand-in, from its HOME (`<world>/<host>/home`)."""
    return Path(os.environ["HOME"]).parent


def settings(hostdir):
    value = dict(DEFAULTS)
    try:
        value.update(json.loads((hostdir / "settings.json").read_text()))
    except FileNotFoundError:
        pass
    return value


def log(where, entry):
    """Appends one line to `<world>/log.jsonl`."""
    entry = {"time": time.time(), "pid": os.getpid(), **entry}
    with open(where / "log.jsonl", "a") as out:
        out.write(json.dumps(entry) + "\n")


def remember(where, pid):
    """Names a started process, so the tests can show that none is left."""
    (where / "pids").mkdir(exist_ok=True)
    (where / "pids" / str(pid)).write_text(str(start_of(pid)))


def start_of(pid):
    """The start time of a live process in clock ticks, or None when it is gone or a zombie."""
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    except (OSError, IndexError):
        return None
    return None if fields[0] in "ZX" else int(fields[19])


def bump(path):
    """Adds one to a counter file."""
    try:
        count = int(path.read_text())
    except (FileNotFoundError, ValueError):
        count = 0
    path.write_text(str(count + 1))
