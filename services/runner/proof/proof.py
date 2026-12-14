"""Proof for AP-1: a script starts the game, drives it and reads the time. Runs inside the container, see `prove`.

The inputs of an attempt are a demo file: four bytes for each step of 1/35 s. The engine plays it without drawing, and
writes where the player was at each step and, when the level was left, its time. The pilot adds one step, plays the
whole demo again, reads the position and steers towards the next point of the route. The route is written by hand.
"""
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ENGINE = ["/usr/games/dsda-doom", "-iwad", "/usr/share/games/doom/freedoom1.wad", "-nosound", "-nodraw"]
# Demo header: version 1.9, skill (0 is the lowest), episode, map, four switches off, player 1 of 1.
HEADER = bytes([109, 0, 1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0])
END = b"\x80"
FORWARD, USE = 50, 2
GHOST_HEADER, GHOST_STEP = 8, 36
START, START_ANGLE = (-416, 256), 0
LIMIT = 35 * 40  # steps

# (x, y, what to do on reaching it): the next point, or a door or switch that is used there while facing (x, y, "use", to).
ROUTE = [
    (128, 256, "lift"),                       # ride down into the channel
    (675, 256, "go"), (800, 385, "go"),
    (832, 475, "use", (832, 600)),            # first door
    (832, 600, "go"), (620, 1024, "go"),
    (590, 1024, "use", (400, 1024)),          # second door
    (440, 1024, "go"), (300, 1250, "go"), (150, 1480, "go"), (-224, 1470, "go"),
    (-224, 1435, "use", (-224, 1300)),        # third door
    (-224, 1340, "go"), (-340, 1296, "go"),
    (-362, 1296, "use", (-500, 1296)),        # the switch that ends the level
]


def play(steps):
    """Play the steps; return (positions, time in seconds or None when the level was not left)."""
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "run.lmp").write_bytes(HEADER + b"".join(steps) + END)
        done = subprocess.run(ENGINE + ["-fastdemo", "run.lmp", "-export_ghost", "run", "-levelstat"], cwd=folder,
                              capture_output=True, text=True, timeout=60,
                              env=os.environ | {"SDL_VIDEODRIVER": "dummy", "XDG_RUNTIME_DIR": folder})
        if done.returncode:
            raise RuntimeError(f"the engine stopped with code {done.returncode}")
        ghost = Path(folder, "run.gst").read_bytes()[GHOST_HEADER:]
        places = [tuple(value / 65536 for value in struct.unpack_from("<iii", ghost, at))
                  for at in range(0, len(ghost) - GHOST_STEP + 1, GHOST_STEP)]
        stat = Path(folder, "levelstat.txt")
        found = re.search(r"(\d+):(\d+\.\d+)", stat.read_text()) if stat.exists() else None
        return places, int(found[1]) * 60 + float(found[2]) if found else None


def drive(say):
    steps, angle, (x, y), z = [], START_ANGLE, START, 0
    time, target = None, 0
    while time is None and len(steps) < LIMIT and target < len(ROUTE):
        goal = ROUTE[target]
        buttons, forward = 0, FORWARD
        near = math.dist((x, y), goal[:2]) < (20 if goal[2] == "use" else 40)
        if near and (goal[2] != "lift" or z <= -100):
            if goal[2] == "use":
                buttons = USE
            say(f"step {len(steps):4}: at ({x:.0f}, {y:.0f}, {z:.0f}), {goal[2]}")
            target += 1
        elif near:  # on the lift, still going down
            forward = 0
        aim = goal[3] if buttons else ROUTE[min(target, len(ROUTE) - 1)][:2]
        wanted = round(math.degrees(math.atan2(aim[1] - y, aim[0] - x)) * 256 / 360) % 256
        steps.append(bytes([forward, 0, (wanted - angle) % 256, buttons]))
        angle = wanted
        places, time = play(steps)
        if places:
            x, y, z = places[-1]
    # The switch ends the level a step or two after it is pressed.
    for _ in range(35):
        if time is not None:
            break
        steps.append(bytes(4))
        places, time = play(steps)
    return steps, time


def main():
    print("Freedoom: Phase 1, E1M1, lowest skill")
    steps, time = drive(print)
    if time is None:
        print(f"the level was not left after {len(steps)} steps")
        return 1
    print(f"finished in {time:.2f} s, {len(steps)} steps of input")
    again = {play(steps)[1] for _ in range(20)}
    print(f"the same inputs played 20 more times: {sorted(again)} s")
    cut = play(steps[:len(steps) // 2])[1]
    print(f"half of the inputs: {'no time, the level was not left' if cut is None else cut}")
    return 0 if again == {time} and cut is None else 1


if __name__ == "__main__":
    sys.exit(main())
