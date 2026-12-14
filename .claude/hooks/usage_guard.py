#!/usr/bin/env python3
"""PreToolUse hook: stop work at 80% of the plan's 5-hour or weekly limit.

A session reports its usage only once, at its start, so this hook asks for it with one call of the smallest model
whenever the last answer is older than five minutes. The answer is shared by all sessions of this user, because the
limits are. Exit code 2 denies the tool call. When usage cannot be read the call is denied as well.

What it does not stop: a tool call that is already running, an answer that uses no tool, sessions outside this
repository, and somebody who changes this file, its settings or its memory on purpose. Use between two questions is
seen up to five minutes late.

AGENT_PERCENT_USAGE_LIMIT       a lower threshold in percent, to try the guard; it cannot raise the limit
AGENT_PERCENT_USAGE_OVERRIDE=1  set by the maintainer when starting a session: the guard lets everything through
"""
import fcntl
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LIMIT = 80.0
MAX_AGE = 300
PROBE_TIMEOUT = 40  # below the timeout of the hook in settings.json: a hook that times out denies nothing
WINDOWS = {"five_hour": "5-hour", "seven_day": "weekly"}
PROBE = ["claude", "-p", "Reply with: ok", "--model", "haiku", "--max-turns", "1", "--output-format", "stream-json",
         "--verbose", "--strict-mcp-config", "--tools", "", "--no-session-persistence"]


def limit():
    return min(LIMIT, float(os.environ.get("AGENT_PERCENT_USAGE_LIMIT") or LIMIT))


def checked(windows):
    """The windows as {name: (percent, reset time)}; raises when a number is missing or makes no sense."""
    result = {}
    for name in WINDOWS:
        used, reset = windows[name]["utilization"], windows[name]["resetsAt"]
        if isinstance(used, bool) or not 0 <= used <= 10 or reset <= 0:
            raise ValueError(f"{name}: unexpected numbers")
        result[name] = (used * 100, reset)
    return result


def ask():
    """Ask Claude Code for the present usage."""
    with tempfile.TemporaryDirectory() as empty:  # no project there, so no project hook and no project context
        output = subprocess.run(PROBE, cwd=empty, capture_output=True, text=True, timeout=PROBE_TIMEOUT,
                                stdin=subprocess.DEVNULL, env={**os.environ, "AGENT_PERCENT_PROBE": "1"}).stdout
    windows = None
    for line in output.splitlines():
        event = json.loads(line) if line.startswith("{") else {}
        if event.get("type") == "rate_limit_event":
            windows = event["rate_limit_info"]["unifiedWindows"]
    checked(windows)
    return {"asked": time.time(), "windows": windows}


def over(state, now):
    """(name, percent, reset) of the windows at or above the limit that have not been reset since."""
    return [(name, used, reset) for name, (used, reset) in checked(state["windows"]).items()
            if used >= limit() and reset > now]


def current(folder):
    """The last known usage, asked for again when it is too old or a window was reset since."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "usage.json"
    with open(folder / "usage.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # one session asks, the others wait for its answer
        now = time.time()
        try:
            state = json.loads(path.read_text())
            resets = [reset for _, reset in checked(state["windows"]).values()]
            # Within a window usage only grows, so over the limit there is nothing to ask until the reset.
            if over(state, now) or (0 <= now - state["asked"] < MAX_AGE and min(resets) > now):
                return state
        except (OSError, ValueError, KeyError, TypeError):
            pass
        state = ask()
        new = path.with_suffix(".new")
        new.write_text(json.dumps(state))
        new.replace(path)
        return state


def main():
    if os.environ.get("AGENT_PERCENT_PROBE") or os.environ.get("AGENT_PERCENT_USAGE_OVERRIDE") == "1":
        return 0
    try:
        base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
        stopped = over(current(Path(base) / "agent-percent"), time.time())
    except Exception as error:  # any exit code other than 2 would let the call through
        print(f"Paused: the plan usage cannot be read ({type(error).__name__}). Stop here and tell the maintainer. "
              "The maintainer can start a session with AGENT_PERCENT_USAGE_OVERRIDE=1.", file=sys.stderr)
        return 2
    for name, used, reset in stopped:
        print(f"Paused: {used:.0f}% of the {WINDOWS[name]} limit is used, the workflow stops at {limit():.0f}%. It "
              f"resets at {time.strftime('%Y-%m-%d %H:%M %Z', time.localtime(reset))}. Stop here, say so, and do not "
              "look for another way.", file=sys.stderr)
    return 2 if stopped else 0


if __name__ == "__main__":
    sys.exit(main())
