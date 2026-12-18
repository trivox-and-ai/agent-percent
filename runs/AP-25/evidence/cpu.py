"""The exporter's CPU cost (plan of AP-25, "measured now"): `tools/devstate.py export` of a copy of the checkout run every
20 s for 10 minutes, as the user timer would, against the development repository of this checkout and the real /proc.
The file goes to the copy's results folder, never to the show's. A figure for the record, not a gate (condition 10).

Run: python3 runs/AP-25/evidence/cpu.py [minutes]    prints the number of exports and CPU seconds only."""
import os
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from mutations import CHECKOUT, copy_checkout  # noqa: E402


def main(arguments):
    minutes = float(arguments[0]) if arguments else 10
    with tempfile.TemporaryDirectory() as folder:
        tree = Path(folder) / "tree"
        copy_checkout(tree)
        env = {**os.environ, "AGENT_PERCENT_DEV_REPO": str(CHECKOUT), "AGENT_PERCENT_DEV_WORK": str(CHECKOUT.parent),
               "AGENT_PERCENT_DEV_STATE": str(Path(folder) / "marks")}
        started, runs, slowest = time.monotonic(), 0, 0.0
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        while time.monotonic() - started < minutes * 60:
            one = time.monotonic()
            done = subprocess.run([sys.executable, str(tree / "tools" / "devstate.py"), "export"], env=env,
                                  capture_output=True, timeout=30)
            slowest = max(slowest, time.monotonic() - one)
            runs += done.returncode == 0
            time.sleep(max(0.0, 20 - (time.monotonic() - one)))
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        cpu = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
        wall = time.monotonic() - started
    print(f"{runs} exports in {wall:.0f} s; CPU {cpu:.2f} s in all, {cpu / max(runs, 1):.3f} s each; "
          f"{100 * cpu / wall:.2f} % of one core; slowest export {slowest:.2f} s")


if __name__ == "__main__":
    main(sys.argv[1:])
