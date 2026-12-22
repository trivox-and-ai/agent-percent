#!/usr/bin/env python3
"""The development system's state as one public file, for the page and the Agentic Lab (AP-25).

    devstate.py begin KEY STAGE ROLE   a stage of a ticket starts: one small marker in the private state folder
    devstate.py end KEY STAGE          the stage ends (a run record that names the stage also ends it)
    devstate.py export                 write dev-state.json into the markers folder, which the page reads

Only `export` writes the file: `begin` and `end` only mark, and the page shows a mark at the next export, which a user
timer runs every 20 s from the show's checkout (AP-82). No model is called and nothing is sent anywhere.

What it reads, all as data: the stage markers; the run records in the development repository's Git (a commit after a
marker's start that adds `runs/<KEY>/*.md` with that stage in its frontmatter ends it); the board titles and the agent
files of that repository; whether a development session of this user is open (from /proc: yes, no or unreadable leaves
the scan); the usage guard's memory, judged with the guard's own `checked()` and `over()` and never by asking for usage;
the last event of the speedrun agent's story (kind and `why` only); and the open alarms of the resource monitor, each of
which must be one of the sentences the monitor itself can write.

What it writes holds enums, ticket keys, times, fixed sentences and checked text only. Text from an input (a title, a
role) must be plain words without a name of this computer, a path, an address or anything the private-data scan finds,
else it is replaced by "(hidden)" and counted in `refused`; the whole file is scanned once more before it is published,
and on any finding the file says only "not known". Its output on the terminal is fixed words: never an input value, a
path or an exception's text.

It runs from the show's own checkout of main, never from the development repository, which may stand on a branch nobody
has reviewed. The file it writes, dev-state.json, goes into its markers folder. Nothing is written into the show's
results folder, which the deploy compares after a restart; the story and the monitor code are only read from the show's
checkout. The development repository and the folder of the development sessions are given by settings of the user
unit:

    AGENT_PERCENT_DEV_REPO   the development repository (Git, board, agent files are read from it)
    AGENT_PERCENT_DEV_WORK   the folder the development sessions work in
    AGENT_PERCENT_DEV_STATE  the markers folder (default: the user's state folder, agent-percent-dev); the page's
                             /dev-state finds the same folder by the same rule
"""
import fcntl
import getpass
import importlib.util
import json
import os
import re
import socket
import stat
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKOUT = HERE.parent
RESULTS = CHECKOUT / "services" / "runner" / "results"
MONITOR = CHECKOUT / "infra" / "monitor" / "monitor.py"
GUARD = CHECKOUT / ".claude" / "hooks" / "usage_guard.py"
PUBLIC_WORDS = [CHECKOUT / "CLAUDE.md", CHECKOUT / "docs" / "workflow.md", CHECKOUT / ".claude" / "rules" / "RULES.md"]
sys.path.insert(0, str(HERE))
import check_private  # noqa: E402

NAME = "dev-state.json"
TEMPORARY = ".dev-state.json.devstate-"  # a temporary file of this exporter; only names of this form are ever removed
VERSION = 1
FILE_MOST = 64 * 1024        # the published file; the route refuses a larger one too
ALARM_FILE_MOST = 64 * 1024  # the monitor's public file
MARKER_MOST = 2048           # one marker file
MARKERS_MOST = 50            # marker files read in one export
MARKER_HOURS = 6             # a marker with no record after this long is dropped
COMMITS_MOST = 500           # commits examined for records in one export
AGENTS_MOST = 50
ALARMS_MOST = 10
TEXT_MOST = 120
FRESH = 300                  # the monitor's own "has not run" limit (`brief` in monitor.py)
AHEAD = 60                   # a monitor time this far in the future is not believed
LEFTOVERS_MOST = 5
PROC_READ = 4096

KEY = re.compile(r"AP-[1-9][0-9]{0,4}")
STAGES = ("product-review", "architecture", "design", "test-intent", "plan", "compliance-plan", "plan-decision",
          "decision", "build", "compliance", "review", "test", "retro", "close", "deploy")
ROLES = ("pm", "architect", "designer", "tester", "developer", "decider", "planner", "compliance", "reviewer",
         "supervisor", "foreman", "coordinator")
AGENT_NAME = re.compile(r"[a-z][a-z0-9-]{0,30}")
PLAIN = re.compile(r"[A-Za-z0-9 .,;:!?'\"()%+-]*")  # the speedrun agent's rule for what the page shows (agent.py)
PATH = re.compile(r"(?:^|[^\w.])(?:/|~/?|[A-Za-z]:\\)\w")
MAIL = re.compile(r"\S@\S+\.\w")
COLONS = re.compile(r"[0-9a-f]*:[0-9a-f]*:", re.I)
HIDDEN = "(hidden)"

# The rows of the workflow table (docs/workflow.md) and the stage their run record names; None: the row leaves no record.
WORKFLOW = {
    "Intake": None,
    "Product review": "product-review",
    "Architecture": "architecture",
    "Design": "design",
    "Test intent": "test-intent",
    "Plan": "plan",
    "Compliance, first look": "compliance-plan",
    "Build": "build",
    "Compliance, second look": "compliance",
    "Review": "review",
    "Test": "test",
    "Deploy": "deploy",
    "Close": "close",
    "Retro": "retro",
}
# Records of the decider's half of a row: the row it belongs to.
DECIDED = {"plan-decision": "Plan", "decision": "Plan"}

# For each stage: what the agent does, in one line; the possible next steps, each with the verdict that leads there; the
# step expected when all goes well. A step is a stage, or "park" or "done". After the test the order is the one that
# really happens (the finish skill, docs/workflow.md): retro, close, the merge, then the deploy (AP-62).
STEPS = {
    "product-review": ("reviews the ticket as a product: accepts, splits, ranks or parks it",
                       [("plan", "accepted"), ("architecture", "structure changes"), ("design", "something is seen"),
                        ("park", "parked")], "plan"),
    "architecture": ("sets out the options for the structure, for the decider to pick",
                     [("plan", "decided"), ("design", "something is seen")], "plan"),
    "design": ("designs what the viewer will see, for the decider to pick", [("plan", "decided")], "plan"),
    "test-intent": ("writes what each item of the Definition of Done must prove", [("plan", "written")], "plan"),
    "plan": ("writes the implementation plan", [("compliance-plan", "written")], "compliance-plan"),
    "compliance-plan": ("checks the plan for anything private, outside or licensed",
                        [("plan-decision", "clear"), ("plan", "block")], "plan-decision"),
    "plan-decision": ("decides on the plan and writes down why",
                      [("build", "approved"), ("plan", "sent back"), ("park", "parked")], "build"),
    "decision": ("decides on another agent's proposal and writes down why",
                 [("build", "approved"), ("plan", "sent back")], "build"),
    "build": ("builds the change, its tests and its documents", [("compliance", "built")], "compliance"),
    "compliance": ("checks the finished change for anything private, outside or licensed",
                   [("review", "clear"), ("build", "block")], "review"),
    "review": ("reviews the change against its Definition of Done",
               [("test", "merge"), ("build", "change"), ("park", "park")], "test"),
    "test": ("tests the change with its own cases", [("retro", "pass"), ("build", "fail")], "retro"),
    "retro": ("writes the retro and proposes changes to the process", [("close", "written")], "close"),
    "close": ("moves the ticket to done once compliance, review, test and the retro agree; the merge follows",
              [("deploy", "merged")], "deploy"),
    "deploy": ("takes the merged change to the live show", [("done", "live and healthy"), ("build", "rolled back")],
               "done"),
}
# Roles that run a stage but have no agent file; they are listed always.
ROLE_WORDS = {
    "developer": "Plans and builds a ticket.",
    "decider": "Decides on another agent's proposal and records why.",
    "architect": "Sets out options with pros and cons for the structure.",
    "designer": "Designs what the viewer sees.",
    "planner": "Plans a ticket.",
    "foreman": "Takes the next ticket and drives it through the stages.",
    "coordinator": "Runs the finish skill's close and merge; never writes a verdict.",
}
ALWAYS = ("developer", "decider")
SPEEDRUN = ("speedrun-agent", "Plays Freedoom on the live screen: it has an idea, a script tries it in the game, it "
            "learns from the result.")

LINES = {
    "tokens": "Development waits for some tokens until {} UTC.",
    "working": "Development works: {}, {} ({}), since {} UTC.",
    "away": "Development rests, waiting for a human decision. It works only while the maintainer's session is open; "
            "there is no autonomous foreman yet.",
    "idle": "Development rests: the maintainer's session is open and no stage is running. There is no autonomous "
            "foreman yet.",
    "unknown": "The state of development is not known right now.",
}
OPERATIONAL = {  # the speedrun agent's state from the last event of its story, in the page's own sentences
    "away": ("resting", "Resting, and waiting for a human decision."),
    "done": ("resting", "Out of ideas for today. Waiting for a human decision."),
    "update": ("resting", "Paused while the show is updated."),
    "tokens": ("tokens", "Waiting for some tokens."),
    "fault": ("fault", "Something went wrong, and the agent stopped."),
    "thinking": ("thinking", "The agent is at work on the speedrun."),
    "unknown": ("unknown", "The state of the speedrun agent is not known right now."),
}
MONITOR_SILENT = "The resource monitor has not reported lately: alarms may be missing."


# ---------------------------------------------------------------------------------------------------------- helpers

def iso(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def hhmm(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%H:%M")


def read_capped(path, most):
    """The bytes of a regular file that is no link, or None when it is larger than `most`. Raises OSError."""
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise OSError("not a regular file")
        data = os.read(descriptor, most + 1)
    finally:
        os.close(descriptor)
    return None if len(data) > most else data


def squash(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def known_words():
    """Words the project's public documents use: a login or host name that is one of them gives nothing away."""
    words = set()
    for path in PUBLIC_WORDS:
        try:
            words |= set(re.findall(r"[a-z]+", path.read_text(encoding="utf-8").lower()))
        except OSError:
            pass
    return words


def own_names():
    """The login, the host name and the public name of the page, but words the public documents use anyway."""
    names = {getpass.getuser(), socket.gethostname(), *os.environ.get("AGENT_PERCENT_HOST", "").split(",")}
    names |= {name.split(".")[0] for name in names}
    known = known_words()
    return [name for name in names if len(squash(name)) > 2 and name.lower() not in known]


class Filter:
    """Decides whether a text may be published; counts what it refuses. Every text field passes `text()`, and the
    whole file passes `whole()`; `seen` records both, so a test can show that the scan ran on them."""

    def __init__(self):
        self.names = own_names()
        self.scan = check_private.Scan()
        self.refused = 0
        self.seen = []

    def findings(self, text, field=True):
        """The kinds of private things in a text. A field is also refused for the shapes of a path, a mail address and
        an address that agent.py refuses; the whole file is not, as its times hold colons and its JSON quotes."""
        self.scan.problems = []
        self.scan.text("a value", text)
        found = list(self.scan.problems)
        found += ["a name of this computer" for name in self.names
                  if (squash(name) in squash(text) if len(squash(name)) >= 6 else
                      re.search(rf"(?<![a-z0-9]){re.escape(name)}(?![a-z0-9])", text, re.I))]
        if field:
            found += [kind for kind, pattern in (("a path", PATH), ("a mail address", MAIL),
                                                 ("an address", check_private.IP4), ("an address", check_private.IP6),
                                                 ("an address", COLONS)) if pattern.search(text)]
        return found

    def text(self, value):
        """The value as one plain line of at most TEXT_MOST characters, or HIDDEN (counted)."""
        line = " ".join(str(value).split())
        if len(line) > TEXT_MOST:
            line = line[:TEXT_MOST - 3].rstrip() + "..."
        self.seen.append(("field", line))
        if not line or not PLAIN.fullmatch(line) or self.findings(line):
            self.refused += 1
            return HIDDEN
        return line

    def whole(self, data):
        self.seen.append(("whole", data))
        return not self.findings(data, field=False)


# ---------------------------------------------------------------------------------------------------------- inputs

def marker_folder():
    given = os.environ.get("AGENT_PERCENT_DEV_STATE")
    if given:
        return Path(given)
    return Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "agent-percent-dev"


def usage_folder():
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "agent-percent"


def load(name, path):
    """A module of this checkout, loaded by its path under a name of its own."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def session(proc, work, uid):
    """True when a development session of this user is open: a process named `claude`, not started with -p or --print,
    whose working folder is inside `work`. None when that cannot be told. No path, number or argument is kept."""
    if not work:
        return None
    work = os.path.realpath(work)
    try:
        entries = os.listdir(proc)
    except OSError:
        return None
    for entry in entries:
        if not entry.isdigit():
            continue
        folder = os.path.join(proc, entry)
        try:
            if os.stat(folder).st_uid != uid:
                continue
            with open(os.path.join(folder, "comm"), "rb") as comm:
                if comm.read(64).strip() != b"claude":
                    continue
        except (FileNotFoundError, ProcessLookupError, NotADirectoryError):
            continue  # it ended meanwhile
        except OSError:
            return None
        try:
            with open(os.path.join(folder, "cmdline"), "rb") as command:
                arguments = command.read(PROC_READ).split(b"\0")
            cwd = os.readlink(os.path.join(folder, "cwd"))
        except (FileNotFoundError, ProcessLookupError):
            continue  # it ended meanwhile, or it is a zombie
        except OSError:
            return None
        if b"-p" in arguments or b"--print" in arguments:
            continue
        if cwd == work or cwd.startswith(work.rstrip("/") + "/"):
            return True
    return False


def own_file(name):
    """The exporter's own file and temporaries, which share the markers folder and are never read as markers."""
    return name == NAME or name.startswith(TEMPORARY)


def markers(folder, now, counts):
    """The open stage markers [{key, stage, role, since}], oldest first; None when the folder cannot be read."""
    try:
        names = sorted(entry.name for entry in os.scandir(folder)
                       if entry.name.endswith(".json") and not own_file(entry.name))
    except FileNotFoundError:
        return []
    except OSError:
        return None
    counts["markers_over"] = max(0, len(names) - MARKERS_MOST)
    found = []
    for name in names[:MARKERS_MOST]:
        path = folder / name
        try:
            data = read_capped(path, MARKER_MOST)
            marker = json.loads(data) if data is not None else None
        except (OSError, ValueError):
            marker = None
        if not (isinstance(marker, dict) and set(marker) == {"key", "stage", "role", "since"}
                and isinstance(marker["key"], str) and KEY.fullmatch(marker["key"])
                and marker["stage"] in STAGES and marker["role"] in ROLES
                and isinstance(marker["since"], (int, float)) and not isinstance(marker["since"], bool)
                and marker["since"] <= now + AHEAD):
            counts["markers_refused"] += 1
            continue
        if now - marker["since"] > MARKER_HOURS * 3600:
            counts["markers_dropped"] += 1
            try:
                path.unlink()
            except OSError:
                pass
            continue
        found.append(marker)
    return sorted(found, key=lambda marker: marker["since"])


def git(repo, *args, data=None):
    done = subprocess.run(["git", "-C", str(repo), *args], input=data, capture_output=True, timeout=10,
                          env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0"})
    if done.returncode:
        raise OSError("git failed")
    return done.stdout


RECORD = re.compile(r"runs/(AP-[0-9]+)/[^/]+\.md")
STAGE_LINE = re.compile(rb"^stage:[ \t]*([a-z-]+)[ \t]*$", re.M)


def ended(repo, open_markers, counts):
    """The (key, stage) pairs of the markers that a run record has ended: a commit at or after the marker's start, on
    any local branch, that added `runs/<KEY>/*.md` whose frontmatter `stage:` is the marker's stage. Raises OSError."""
    if not open_markers:
        return set()
    keys = {marker["key"] for marker in open_markers}
    oldest = int(min(marker["since"] for marker in open_markers))
    log = git(repo, "log", "--all", "--diff-filter=A", "--name-only", "-z", f"--since=@{oldest - 1}",
              f"--max-count={COMMITS_MOST + 1}", "--format=%x01%H %ct", "--", "runs")
    commits = [part for part in log.split(b"\x01") if part.strip(b"\0\n")]
    counts["commits_over"] = max(0, len(commits) - COMMITS_MOST)
    wanted = []
    for part in commits[:COMMITS_MOST]:
        head, _, names = part.partition(b"\0")
        sha, _, when = head.decode("ascii", "replace").strip().partition(" ")
        if not re.fullmatch(r"[0-9a-f]{40}", sha) or not when.isdigit():
            continue
        for name in names.split(b"\0"):
            found = RECORD.fullmatch(name.strip(b"\n").decode("utf-8", "replace"))
            if found and found[1] in keys:
                wanted.append((sha, int(when), found[1], found[0]))
    if not wanted:
        return set()
    data = git(repo, "cat-file", "--batch", data="".join(f"{sha}:{path}\n" for sha, _, _, path in wanted).encode())
    records, start = [], 0
    for sha, when, key, _ in wanted:
        end = data.index(b"\n", start)
        head = data[start:end].split()
        if len(head) != 3 or head[1] != b"blob":
            start = end + 1
            continue
        size = int(head[2])
        body, start = data[end + 1:end + 1 + size], end + size + 2
        stage = STAGE_LINE.search(body[:4096])
        if stage:
            records.append((key, stage[1].decode("ascii", "replace"), when))
    closed = set()
    for marker in open_markers:
        for key, stage, when in records:
            if key == marker["key"] and stage == marker["stage"] and when >= int(marker["since"]):
                closed.add((key, stage))
    return closed


def title_of(repo, key):
    """The board title of a ticket, unfiltered; None when there is none."""
    for path in sorted((repo / "board").glob(f"*/[0-9][0-9][0-9]-{key}.md")):
        try:
            data = read_capped(path, 16384) or b""
        except OSError:
            return None
        found = re.search(rb"^title:[ \t]*(.*)$", data, re.M)
        return found[1].decode("utf-8", "replace").strip() if found else None
    return None


def agent_files(repo, counts):
    """[(name, role)] of the agent files, unfiltered; raises OSError when the folder cannot be read."""
    folder = repo / ".claude" / "agents"
    try:
        paths = sorted(path for path in folder.iterdir() if path.suffix == ".md")
    except FileNotFoundError:
        return []
    counts["agents_over"] = max(0, len(paths) - AGENTS_MOST)
    found = []
    for path in paths[:AGENTS_MOST]:
        if not AGENT_NAME.fullmatch(path.stem):
            counts["agents_refused"] += 1
            continue
        try:
            data = read_capped(path, 16384)
        except OSError:
            data = None
        described = re.search(rb"^description:[ \t]*(.*)$", data or b"", re.M)
        text = described[1].decode("utf-8", "replace").strip() if described else ""
        first = re.match(r"(.+?[.!?])(?:\s|$)", text)
        found.append((path.stem, first[1] if first else text))
    return found


def usage(folder, now, guard):
    """("over", reset) / ("fine", None) / ("unknown", None), from the guard's memory, judged by the guard's own rules."""
    try:
        data = read_capped(folder / "usage.json", 65536)
    except FileNotFoundError:
        return "fine", None
    except OSError:
        return "unknown", None
    try:
        stopped = guard.over(json.loads(data), now)
    except (TypeError, ValueError, KeyError, AttributeError):
        return "unknown", None
    if stopped:
        return "over", max(reset for _, _, reset in stopped)
    return "fine", None


def operational(results):
    """(state, line) of the speedrun agent, from the last whole event of its story; its own text is never read out."""
    try:
        with open(results / "story.jsonl", "rb") as story:
            size = story.seek(0, 2)
            story.seek(max(0, size - 65536))
            tail = story.read()
    except FileNotFoundError:
        return OPERATIONAL["unknown"]
    except OSError:
        return OPERATIONAL["unknown"]
    for line in reversed(tail.split(b"\n")):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            if event.get("kind") == "rest":
                return OPERATIONAL.get(event.get("why") if event.get("why") in OPERATIONAL else "fault")
            return OPERATIONAL["thinking"]
    return OPERATIONAL["unknown"]


def allowed_lines(counts):
    """Every sentence the monitor of this checkout can publish, from its own `public_line`."""
    try:
        monitor = load("devstate_monitor", MONITOR)
        return {monitor.public_line({"kind": kind, "level": level, "held": held, "human": human})
                for kind in ("disk", "memory", "load", "lab", "page") for level in ("warning", "critical")
                for held in (False, True) for human in (False, True)}
    except Exception:
        counts["refused"] += 1
        return set()


def monitor_folder():
    base = os.environ.get("AGENT_PERCENT_MONITOR_STATE")
    if base:
        return Path(base)
    return Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "agent-percent-monitor"


def alarms(folder, now, allowed, counts):
    """(monitor, lines): `absent`, `fresh`, `stale` or `damaged`, and the lines to publish."""
    try:
        data = read_capped(folder / "alarms-public.json", ALARM_FILE_MOST)
    except FileNotFoundError:
        return "absent", []
    except OSError:
        data = None
    try:
        public = json.loads(data) if data is not None else None
    except (ValueError, RecursionError):
        public = None
    if not (isinstance(public, dict) and isinstance(public.get("at"), str) and isinstance(public.get("lines"), list)
            and all(isinstance(line, str) for line in public["lines"])):
        counts["refused"] += 1
        return "damaged", [MONITOR_SILENT]
    try:
        at = datetime.strptime(public["at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        at = None
    if at is None or now - at > FRESH or at - now > AHEAD:
        return "stale", [MONITOR_SILENT]
    lines = []
    for line in public["lines"]:
        if line not in allowed:
            counts["refused"] += 1
        elif line not in lines:
            if len(lines) == ALARMS_MOST:
                counts["refused"] += 1
            else:
                lines.append(line)
    return "fresh", lines


# ---------------------------------------------------------------------------------------------------------- the state

def state(now=None, results=RESULTS, repo=None, work=None, proc="/proc", uid=None, marks=None, cache=None,
          monitor=None, guard=None, check=None):
    """The public state as a dict. Every argument left out is taken from the settings, as on the server."""
    now = time.time() if now is None else now
    repo = Path(repo) if repo is not None else (Path(os.environ["AGENT_PERCENT_DEV_REPO"])
                                                if os.environ.get("AGENT_PERCENT_DEV_REPO") else None)
    work = work if work is not None else os.environ.get("AGENT_PERCENT_DEV_WORK")
    uid = os.getuid() if uid is None else uid
    marks = Path(marks) if marks is not None else marker_folder()
    cache = Path(cache) if cache is not None else usage_folder()
    monitor = Path(monitor) if monitor is not None else monitor_folder()
    check = check or Filter()
    counts = {"refused": 0, "markers_over": 0, "markers_refused": 0, "markers_dropped": 0, "commits_over": 0,
              "agents_over": 0, "agents_refused": 0}
    unknown = repo is None or not (repo / ".git").exists()

    if guard is None:
        try:
            guard = load("devstate_usage_guard", GUARD)
        except Exception:
            guard = None
    tokens, reset = usage(cache, now, guard) if guard else ("unknown", None)
    alive = session(proc, work, uid)
    open_markers = markers(marks, now, counts)
    unknown = unknown or tokens == "unknown" or alive is None or open_markers is None
    if not unknown and alive and open_markers:
        try:
            done = ended(repo, open_markers, counts)
            open_markers = [marker for marker in open_markers if (marker["key"], marker["stage"]) not in done]
        except (OSError, ValueError, subprocess.SubprocessError):
            unknown = True
    working = [] if unknown or not alive else open_markers

    titles = {}
    for marker in working:
        if marker["key"] not in titles:
            title = title_of(repo, marker["key"])
            titles[marker["key"]] = check.text(title) if title else ""
    work_of = {}
    for marker in working:
        action, steps, expected = STEPS[marker["stage"]]
        work_of.setdefault(marker["role"], []).append({
            "ticket": marker["key"], "title": titles[marker["key"]], "stage": marker["stage"], "action": action,
            "since": iso(marker["since"]), "next": [{"step": step, "if": verdict} for step, verdict in steps],
            "expected": expected})

    agents = []
    if repo is not None and not unknown:
        try:
            files = agent_files(repo, counts)
        except OSError:
            files, unknown = [], True
        for name, role in files:
            agents.append({"name": name, "role": check.text(role) if role else HIDDEN, "has_file": True})
    listed = {agent["name"] for agent in agents}
    for role in [*ALWAYS, *sorted(work_of)]:
        if role not in listed:
            listed.add(role)
            agents.append({"name": role, "role": ROLE_WORDS.get(role, "Runs a stage of the workflow."),
                           "has_file": False})
    for agent in agents:
        agent["work"] = work_of.get(agent["name"], [])
        agent["at_work"] = bool(agent["work"])
    op_state, op_line = operational(results)
    agents.append({"name": SPEEDRUN[0], "role": SPEEDRUN[1], "has_file": False, "at_work": op_state == "thinking",
                   "work": []})

    if tokens == "over":
        main, line = "tokens", LINES["tokens"].format(hhmm(reset))
    elif unknown:
        main, line = "unknown", LINES["unknown"]
    elif working:
        first = working[0]
        main, line = "working", LINES["working"].format(first["key"], first["stage"], first["role"],
                                                        hhmm(first["since"]))
    else:
        main, line = "resting", LINES["idle"] if alive else LINES["away"]

    watch, lines = alarms(monitor, now, allowed_lines(counts), counts)
    refused = check.refused + sum(counts[name] for name in counts)
    return {"version": VERSION, "written": iso(now), "state": main, "line": line,
            "operational": {"state": op_state, "line": op_line}, "agents": agents, "foreman": False,
            "alarms": lines, "monitor": watch, "refused": refused}


def not_known(now, refused):
    return {"version": VERSION, "written": iso(now), "state": "unknown", "line": LINES["unknown"],
            "operational": {"state": "unknown", "line": OPERATIONAL["unknown"][1]}, "agents": [], "foreman": False,
            "alarms": [], "monitor": "absent", "refused": refused}


def publish(found, folder=None, check=None, now=None):
    """Write the state into `folder`, the folder written into (default: the markers folder), through a temporary file
    and a rename; a file with any finding, or too large, says only "not known". Only leftover temporaries of this
    exporter are removed there. Returns the bytes written."""
    check = check or Filter()
    now = time.time() if now is None else now
    folder = Path(folder) if folder is not None else marker_folder()
    data = json.dumps(found, indent=1).encode()
    if len(data) > FILE_MOST or not check.whole(data.decode()):
        data = json.dumps(not_known(now, found.get("refused", 0) + 1), indent=1).encode()
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    for leftover in sorted(folder.glob(TEMPORARY + "*"))[:LEFTOVERS_MOST]:
        try:
            leftover.unlink()
        except OSError:
            pass
    temporary = folder / f"{TEMPORARY}{os.getpid()}"
    try:
        temporary.write_bytes(data)
        os.replace(temporary, folder / NAME)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
    return data


def export(results=RESULTS, **given):
    """One export, one at a time: a kernel lock on a file in the markers folder, released when the process ends. It
    reads the story from `results` and writes the file into the markers folder, never into `results`."""
    folder = Path(given["marks"]) if given.get("marks") is not None else marker_folder()
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    with open(folder / "export.lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return None
        check = given.pop("check", None) or Filter()
        return publish(state(results=results, check=check, **given), folder, check, given.get("now"))


# ---------------------------------------------------------------------------------------------------------- commands

def begin(key, stage, role, folder=None, now=None):
    if not (KEY.fullmatch(key) and stage in STAGES and role in ROLES):
        return False
    folder = Path(folder) if folder else marker_folder()
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = folder / f"{key}.{stage}.json"
    new = folder / f".{key}.{stage}.new"
    new.write_text(json.dumps({"key": key, "stage": stage, "role": role, "since": round(now or time.time(), 1)}))
    os.replace(new, path)
    return True


def end(key, stage, folder=None):
    if not (KEY.fullmatch(key) and stage in STAGES):
        return False
    folder = Path(folder) if folder else marker_folder()
    (folder / f"{key}.{stage}.json").unlink(missing_ok=True)
    return True


USAGE = "usage: devstate.py begin KEY STAGE ROLE | end KEY STAGE | export"


def main(arguments):
    """Prints fixed words only: never an argument, a path or an exception's text (the terminal is on the stream).
    `begin` and `end` only mark: a session may run them from any checkout, a branch included, and the page's file is
    written only by `export` from the show's checkout (AP-82)."""
    command = arguments[0] if arguments else ""
    try:
        if command == "begin" and len(arguments) == 4:
            if not begin(*arguments[1:]):
                print("refused: the key, stage or role is not one the workflow knows; nothing was marked",
                      file=sys.stderr)
                return 2
            return 0
        elif command == "end" and len(arguments) == 3:
            if not end(*arguments[1:]):
                print("refused: the key or stage is not one the workflow knows; nothing was changed", file=sys.stderr)
                return 2
            return 0
        elif command != "export" or len(arguments) != 1:
            print(USAGE, file=sys.stderr)
            return 2
    except Exception as error:
        print(f"the marker could not be written ({type(error).__name__}); the stage goes on", file=sys.stderr)
        return 1
    try:
        if export() is None:
            print("another export is running; this one ends", file=sys.stderr)
    except Exception as error:
        print(f"the export failed ({type(error).__name__})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
