#!/usr/bin/env python3
"""PreToolUse hook: no session changes a file in the show's own checkout (AP-41).

The public show runs from its own clone of main (infra/prod-server/show-checkout, default ~/show/agent-percent);
only that script and the running show write there. An Edit, Write or NotebookEdit whose path lies in it is denied:
under the default place (or AGENT_PERCENT_SHOW_CHECKOUT), or under any clone marked `agent-percent.checkout=show`.
The path is resolved first, so `..` and symbolic links do not lead past it.

Exit code 2 denies the call. An event or a path that cannot be read (not JSON, not a string, a NUL byte in it) is
denied too: a guard that cannot tell does not allow. It does not see a file written by a shell command or another program; such a change is
refused at the show's next start (services/runner/guard) and by show-checkout, and the real wall is a separate
operational user (AP-23).
"""
import json
import os
import sys
from pathlib import Path


def default_place():
    return os.environ.get("AGENT_PERCENT_SHOW_CHECKOUT") or os.path.expanduser("~/show/agent-percent")


def marked(folder):
    """Whether folder/.git/config holds the mark `[agent-percent] checkout = show`."""
    try:
        lines = (folder / ".git" / "config").read_text(errors="replace").splitlines()
    except OSError:
        return False
    section = None
    for line in lines:
        line = line.split("#")[0].split(";")[0].strip()
        if line.startswith("["):
            section = line.strip("[]").strip().lower()
        elif section == "agent-percent" and "=" in line:
            key, value = (part.strip() for part in line.split("=", 1))
            if key.lower() == "checkout" and value.strip('"') == "show":
                return True
    return False


def in_show_checkout(path, cwd):
    """Whether the path, resolved through `..` and symbolic links, lies in the show's checkout."""
    path = Path(os.path.expanduser(path))
    if not path.is_absolute():
        path = Path(cwd) / path
    resolved = Path(os.path.realpath(path))
    place = Path(os.path.realpath(default_place()))
    if resolved == place or place in resolved.parents:
        return True
    return any(marked(folder) for folder in (resolved, *resolved.parents))


UNREADABLE = "Denied: the hook that keeps edits out of the show's own checkout could not read this call's path."


def main():
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        print(UNREADABLE, file=sys.stderr)
        return 2
    if not isinstance(event, dict) or not isinstance(event.get("tool_input", {}), dict):
        print(UNREADABLE, file=sys.stderr)
        return 2
    given = event.get("tool_input", {})
    keys = [key for key in ("file_path", "notebook_path") if key in given]
    if not keys:
        return 0
    path, cwd = given[keys[0]], event.get("cwd") or os.getcwd()
    try:
        if not isinstance(path, str) or not path or not isinstance(cwd, str):
            raise ValueError
        inside = in_show_checkout(path, cwd)
    except (ValueError, OSError, RuntimeError):
        print(UNREADABLE, file=sys.stderr)
        return 2
    if inside:
        print("Denied: this file is in the show's own checkout, where no session works. Change it on a branch of a "
              "development checkout; it reaches the show through main and infra/prod-server/show-checkout.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
