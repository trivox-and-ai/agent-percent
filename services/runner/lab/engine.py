"""One attempt: plays a list of input steps in dsda-doom without a picture and reads back what happened.

An attempt is a demo file, four bytes for each step of 1/35 s. The engine writes where the player was at each step and,
when the level was left, its time. The same steps always give the same result.
"""
import os
import re
import struct
import subprocess
import tempfile
from pathlib import Path

PROGRAM = "/usr/games/dsda-doom"
WAD = "/usr/share/games/doom/freedoom1.wad"
STEPS_PER_SECOND = 35
END = b"\x80"
GHOST_HEADER, GHOST_STEP = 8, 36
FIRST_DYING_FRAME = 7  # of the pictures of the player


def demo(level, steps):
    """A demo file: version 1.9, lowest skill, episode 1, four switches off, player 1 of 1, then the steps."""
    return bytes([109, 0, 1, level, 0, 0, 0, 0, 0, 1, 0, 0, 0]) + b"".join(steps) + END


def level_time(text):
    """Seconds from levelstat.txt, or None."""
    found = re.search(r"(\d+):(\d+\.\d+)", text)
    return round(int(found[1]) * 60 + float(found[2]), 2) if found else None


def play(level, steps, whole=False):
    """Return (place, alive, time), with `whole` (places, time): x, y, z after the last step, and the time or None when the level was not left."""
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "run.lmp").write_bytes(demo(level, steps))
        done = subprocess.run([PROGRAM, "-iwad", WAD, "-nosound", "-nodraw", "-fastdemo", "run.lmp",
                               "-export_ghost", "run", "-levelstat"], cwd=folder, capture_output=True, timeout=60,
                              env=os.environ | {"SDL_VIDEODRIVER": "dummy", "XDG_RUNTIME_DIR": folder})
        if done.returncode:
            raise RuntimeError(f"the engine stopped with code {done.returncode}")
        ghost = Path(folder, "run.gst").read_bytes()[GHOST_HEADER:]
        stat = Path(folder, "levelstat.txt")
        time = level_time(stat.read_text()) if stat.exists() else None
        if whole:
            return [tuple(round(value / 65536) for value in struct.unpack_from("<iii", ghost, at))
                    for at in range(0, len(ghost) - GHOST_STEP + 1, GHOST_STEP)], time
        if len(ghost) < GHOST_STEP:
            return None, True, time
        x, y, z, _, _, frame = struct.unpack_from("<6i", ghost, len(ghost) // GHOST_STEP * GHOST_STEP - GHOST_STEP)
        return (x / 65536, y / 65536, z / 65536), frame & 0x7FFF < FIRST_DYING_FRAME, time
