#!/usr/bin/env python3
"""Measures ways on the real level with the lab's own judge, in a throwaway container without network (AP-55).

  ways.py groups                 which switch group the way to the yellow key needs beside the old ones, and the way of each
                                 leg with the old USED, the lab's USED and every group (about 10 minutes; at most an hour)
  ways.py check [--lab FOLDER]   the lab of before AP-55 finds no way past the red door, and this checkout's lab (or the one in
                                 FOLDER) finds ways that get shorter; then the fall-back and no way at all, with the seconds
                                 of each judgement and the peak memory (about 3 minutes; at most 20)

It needs the lab image, which it neither builds nor pulls (--image NAME for another one). It prints numbers and fixed words
only: no path and no text of an error. Exit 0 when all of it holds, 1 when a case failed (a line says FAIL), 2 when it was
not run to its end: no image, no Docker, no Git, the limit of time or memory, a crash.

Outside the container this file starts it; inside, the same text runs from standard input, so that nothing but the lab's
folder is mounted, read-only.
"""
import argparse
import io
import os
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

BEFORE = "c5001ea8b874641dd8ba7480c76ae5dcfce3727c"  # the lab whose judge knew three groups
OLD = [3, 17, 34]
PLACES = [(654, -2928), (944, -1648), (1104, -1200)]
IMAGE = "agent-percent-lab"
LIMITS = {"groups": 3600, "check": 1200}  # seconds


def say(text):
    print(text, flush=True)


# Inside the container

def judged(lab, keeper, place):
    """What the judge says of an attempt that took the blue and the red key and ended at a place, and its seconds."""
    class Attempt:
        time = None
    began = time.monotonic()
    reached, left = keeper.judge(Attempt, [(*lab.GOALS[0][1], 0), (*lab.GOALS[1][1], 0), (*place, 0)])
    if len(reached) != 2:
        raise RuntimeError("the attempt does not hold two keys")
    return left, time.monotonic() - began


def lengths(lab, name):
    keeper, found = lab.Lab(None, None, None, None), []
    for place in PLACES:
        left, seconds = judged(lab, keeper, place)
        say(f"{name}: from {place} to the yellow key: {left} ({seconds:.1f} s)")
        found.append(left)
    return found


def verdict(name, found, holds, wanted):
    say(f"{'ok' if holds else 'FAIL'} {name}: {', '.join(map(str, found))} ({wanted})")
    return holds


def check_old(lab):
    found = lengths(lab, "old lab")
    return verdict("old lab", found, found == [99999] * 3, "99999 three times")


def check_new(lab):
    found = lengths(lab, "lab")
    good = verdict("lab", found, 50000 > found[0] > found[1] > found[2], "below 50000 and shorter each time")
    if good:  # the two forced cases, each with a judge of its own, so that its seconds hold every search it needs
        lab.USED = OLD
        left, seconds = judged(lab, lab.Lab(None, None, None, None), PLACES[0])
        good = verdict("fall-back", [left], 50000 <= left < 99999, f"50000 to 99998, with the old USED; {seconds:.1f} s")
        lab.GOALS = [*lab.GOALS[:2], ("yellow key", (30000, 30000)), lab.GOALS[3]]
        left, seconds = judged(lab, lab.Lab(None, None, None, None), PLACES[0])
        good &= verdict("no way", [left], left == 99999, f"99999, to a goal off the map; {seconds:.1f} s")
    import resource
    say(f"peak memory: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 / 1e6:.0f} MB")
    return good


def groups(lab):
    level, good = lab.Level(lab.WAD, "E1M2"), True
    every = sorted({tag for *_, tag, _, _ in level.lines if tag})

    def length(keys, opened, start, goal):  # the walker goes after its use: it keeps every cell that it looked at
        nonlocal good
        try:
            left, _ = level.walker(keys, opened).way(start, goal)
        except Exception:
            good = False
            return "FAIL, the walker stopped"
        return "no way" if left is None else left
    goals = [(608, 48)] + [place for _, place in lab.GOALS]
    say(f"groups of the level: {every}")
    say(f"from {PLACES[0]} to the yellow key with the blue and the red key:")
    say(f"  {OLD}: {length(('blue', 'red'), OLD, PLACES[0], goals[3])}")
    for tag in every:
        if tag not in OLD:
            say(f"  {OLD} and {tag}: {length(('blue', 'red'), [*OLD, tag], PLACES[0], goals[3])}")
    legs = [("start to blue", (), goals[0], goals[1]), ("blue to red", ("blue",), goals[1], goals[2]),
            ("red to yellow", ("blue", "red"), goals[2], goals[3]),
            ("yellow to exit", ("blue", "red", "yellow"), goals[3], goals[4]),
            ("(976, -2437) to red", ("blue",), (976, -2437), goals[2])]
    for name, keys, start, goal in legs:
        for word, opened in (("old USED", OLD), (f"USED {lab.USED}", lab.USED), ("every group", every)):
            say(f"{name}, {word}: {length(keys, opened, start, goal)}")
    return good


def inside(part):
    """0 when all holds, 1 when a case failed, 3 for a crash, which would otherwise look like a failed case."""
    try:
        sys.path.insert(0, "/lab")
        import lab
        return 0 if {"groups": groups, "old": check_old, "check": check_new}[part](lab) else 1
    except BaseException:
        say("the measurement stopped with an error")
        return 3


# Outside

def command(part, folder, image, seconds, user=()):
    return ["docker", "run", "--rm", "--interactive", "--pull", "never", "--name", f"agent-percent-ways-{os.getpid()}",
            "--network", "none", "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--cpus", "1",
            "--memory", "512m", "--pids-limit", "64", "--read-only", "--tmpfs", "/tmp", *user,
            "--volume", f"{folder}:/lab:ro", image, "timeout", str(seconds), "python3", "-B", "-", "inside", part]


def outcome(code):
    """The exit code for the container's: only 0 and 1 are results."""
    if code in (0, 1):
        return code
    say({124: "not run to its end: the limit of time", 137: "not run to its end: stopped, perhaps by the limit of memory"}
        .get(code, "not run to its end: the container or the measurement failed"))
    return 2


def measure(part, folder, image, seconds):
    rootless = "rootless" in subprocess.run(["docker", "info", "--format", "{{.SecurityOptions}}"], capture_output=True,
                                            text=True).stdout
    # Rootless Docker maps root in the container to the user who runs it; ordinary Docker needs the user named.
    line = command(part, folder, image, seconds, () if rootless else ("--user", f"{os.getuid()}:{os.getgid()}"))
    try:
        return outcome(subprocess.run(line, input=Path(__file__).read_text(encoding="utf-8"), text=True,
                                      stderr=subprocess.DEVNULL).returncode)
    finally:  # gone already by --rm, unless this was interrupted
        subprocess.run(["docker", "rm", "--force", line[line.index("--name") + 1]], capture_output=True)


def old_lab(into):
    """The lab of BEFORE, from Git, in a folder."""
    packed = subprocess.run(["git", "-C", str(Path(__file__).resolve().parents[2]), "archive", BEFORE,
                             "services/runner/lab"], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(packed)) as archive:
        archive.extractall(into, filter="data")
    return Path(into) / "services/runner/lab"


def run(arguments):
    if subprocess.run(["docker", "image", "inspect", arguments.image], capture_output=True).returncode:
        say("not run: the lab image is not there, or Docker does not answer")
        return 2
    folder = arguments.lab.resolve()
    if not (folder / "lab.py").is_file() or ":" in str(folder):
        say("not run: the folder given holds no lab, or has a colon in its name")
        return 2
    end = time.monotonic() + LIMITS[arguments.part]
    if arguments.part == "groups":
        return measure("groups", folder, arguments.image, LIMITS["groups"])
    with tempfile.TemporaryDirectory() as scratch:
        old = measure("old", old_lab(scratch), arguments.image, LIMITS["check"])
    if old == 2:
        return 2
    return max(old, measure("check", folder, arguments.image, max(1, int(end - time.monotonic()))))


def main(words):
    if words[:1] == ["inside"]:
        return inside(words[1])
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("part", choices=sorted(LIMITS))
    parser.add_argument("--lab", type=Path, default=Path(__file__).resolve().parent / "lab", help="another lab folder")
    parser.add_argument("--image", default=IMAGE, help="the lab image")
    arguments = parser.parse_args(words)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(2))  # so that the container and the folder go then too
    try:
        return run(arguments)
    except KeyboardInterrupt:
        say("not run to its end: interrupted")
    except Exception:
        say("not run to its end: Docker, Git or a file failed")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
