"""The operational agent: asks a question about what it sees, looks it up, has an idea, tries it and says what it learned.

It thinks with a headless session without tools in an empty folder, on the login of whoever started it. It thinks
only while the maintainer is connected: it runs in the maintainer's terminal and stops when that terminal goes away. The answers are data: only known orders with numbers reach the lab, and every
text goes through the scan for private data before the page can show it. Before each thought the usage guard is asked.
"""
import argparse
import getpass
import json
import math
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "services" / "runner" / "results"
sys.path[:0] = [str(ROOT / "services" / "runner" / "lab"), str(ROOT / "tools")]
from check_private import IP4, IP6, Scan  # noqa: E402
from lab import USED  # noqa: E402  the groups that the judge opens first: one list, the lab's own (AP-52 condition 16)
from pilot import read_route, route_text  # noqa: E402

MODEL = "sonnet"
THINKING = 240  # seconds for one thought of the model, which runs elsewhere; the guard has GUARD
GUARD = 120
# The agent waits for the lab as long as the lab works by its own bounds (see `Agent.wait`), not for a number of seconds.
# STALL is how long the lab may be silent, or make no progress in an attempt: its beat comes every 2 s, and one engine
# run, the longest single step of an attempt, is ended by the lab after 60 s (engine.py).
STALL = 90
FIRST_ROUTE = "level 2\nstart 608 48 270\ngo 608 -300\n"
WITHHELD = "(text withheld)"

# When the agent is stuck, and what it does then (AP-52). Code decides both, never the model; services/runner/README.md
# states every number with its value.
STUCK_IDEAS = 10  # finished ideas in a row without a better attempt
WALL_IDEAS = 5  # of those, at least so many ended with the most keys of them within WALL_RADIUS of one place
WALL_RADIUS = 256  # map units
CELL = 128  # map units: the side of the square that a stop's fingerprint names
MODE_IDEAS = 3  # ideas in one mode of the search, unless one of them ends as an idea of the spell already ended
REFLIES = 3  # earlier attempts that `again` flies once more, without a model, before its first thought
STEP_BACK = 10  # orders before the wall where `back` begins anew; 10 more at each round of the modes
STUCK_CAP = 600  # characters of the STUCK block of a prompt
WAY_CAP = 300  # characters of the way that `around` puts into a prompt
MODES = ("again", "back", "around")
REFUSED = ("died", "stood")  # the stops that the same orders reach again (pilot.py); the others go on when made longer
PLACES = [("the start", (608, 48)), ("the blue key", (1504, -960)), ("the red key", (672, -2960)),
          ("the yellow key", (2272, 768)), ("the exit", (1840, 1248))]
DOING = {"again": "try my attempts that got furthest again", "back": "go back to an earlier point and change the way from there",
         "around": "look on the map for a way around"}
ASKING = {"again": "Your idea changes the attempt that got furthest (given as the LAST ATTEMPT when it is not the best).",
          "back": "Your orders replace the best route from order {cut} on, before the wall: find another way from there.",
          "around": "Use the way around that the map gave (WHAT YOU FOUND), or name another order of the goals."}

TEXT, NUMBER = {"type": "string"}, {"type": "number"}
LOOK = {"type": "object", "additionalProperties": False, "required": ["what", "x", "y"], "properties": {
    "what": {"enum": ["way", "objects", "switches"]}, "x": NUMBER, "y": NUMBER, "to_x": NUMBER, "to_y": NUMBER,
    "keys": {"type": "array", "items": {"enum": ["blue", "red", "yellow"]}},
    "opened": {"type": "array", "items": {"type": "integer"}}}}
WONDER = {"type": "object", "additionalProperties": False, "required": ["lesson", "question", "look"], "properties": {
    "lesson": TEXT, "question": TEXT, "look": {"type": "array", "items": LOOK}}}
IDEA = {"type": "object", "additionalProperties": False,
        "required": ["idea", "reason", "base", "replace_from", "replace_to", "orders", "search_seconds", "x", "y"],
        "properties": {"idea": TEXT, "reason": TEXT, "base": {"enum": ["best", "last"]},
                       "replace_from": {"type": "integer"}, "replace_to": {"type": "integer"},
                       "orders": {"type": "array", "items": TEXT}, "search_seconds": {"type": "integer"},
                       "x": NUMBER, "y": NUMBER}}

RULES = """You are the agent of a live show. People watch you invent a speedrun of the free game Freedoom, level E1M2,
on the lowest difficulty. You start with nothing: first find any way to the exit, then a faster one. The time to reach
is 55.49 s. You cannot see the picture; you know the map, the objects, and how your attempts ended.

The player needs the blue key at (1504, -960), the red key at (672, -2960), the yellow key at (2272, 768), then the exit
switch at (1840, 1248). x grows to the east, y to the north. The start is (608, 48).

You steer with a route, one order on each line:
  go X Y [NEAR]              run there; done when closer than NEAR (40 if left out, 16 is exact). Straight line: no wall,
                             lamp post or barrel may be in between, so use many corners.
  use X Y TO_X TO_Y          go to X Y, look at TO, press use once (doors, switches, lifts; at most 60 units away)
  wait above Z | wait below Z   stand still until the floor you stand on is there (lifts)
  shoot TO_X TO_Y SECONDS    stand still and fire in that direction
Running takes a second for about 550 units, and the player slides on for up to 150 units after it. A door needs about a
second to open; going on at once just pushes until it is open. A key is taken by walking over it.

Work like a curious person: wonder about one thing that can be seen, look it up, try one idea, learn from what happened.
Small ideas that can fail are good. When you were wrong, say so. A player who stands still is blocked by something or
dead; look at what is near. Do not repeat an idea that failed. Random search is a tool for fights and corners only.

Every text is read by people who know nothing about the project: one short plain sentence, at most 20 words, about
things in the game (the lift, the blue door, two imps), no coordinates, no order numbers, no jargon. Speak as "I"."""


class Stop(Exception):
    """The agent has to stop; the text is for the page, `why` says which kind of pause it is."""

    def __init__(self, text, why="fault", tokens=None):
        super().__init__(text)
        self.why = why
        self.tokens = tokens  # what a thought cost before it failed: 0 when no model was started, None when unknown


class GiveUp(Exception):
    """An idea is given up, and the agent goes on with the next one: every route it wrote repeats a known failure."""


def away(*_):
    # The deploy writes results/updating before it stops the show (AP-24): an idea cut off then is kept with this
    # reason, the page tells it, and the next idea reads it in the notes.
    if (RESULTS / "updating").exists():
        raise Stop("Cut off by an update.", "update")
    raise Stop("The maintainer left.", "away")


def usage_left():
    """Ask the usage guard, the same that stops the development sessions."""
    try:
        guard = subprocess.run([sys.executable, str(ROOT / ".claude" / "hooks" / "usage_guard.py")], input="{}",
                               text=True, capture_output=True, timeout=GUARD)
    except subprocess.TimeoutExpired:
        raise Stop("The agent stops: the usage guard did not answer.", tokens=0) from None
    if guard.returncode:
        raise Stop("Its share of tokens for now is used up.", "tokens", tokens=0)


# What the page shows of the agent is a plain sentence: these characters and nothing else. No path, address, mail,
# markup or command can be written with them; what is left to look for are the names of this computer and numbers.
PLAIN = re.compile(r"[A-Za-z0-9 .,;:!?'\"()%+-]*")
# Words that the rules publish anyway: one of them in a text gives nothing away, even when it is also a login name.
KNOWN = set(re.findall(r"[a-z]+", RULES.lower()))
PATH = re.compile(r"(?:^|[^\w.])(?:/|~/?|[A-Za-z]:\\)\w")
MAIL = re.compile(r"\S@\S+\.\w")
COLONS = re.compile(r"[0-9a-f]*:[0-9a-f]*:", re.I)  # two colons with only hex digits between: an IPv6 address, short or long


def squash(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def own_names():
    """The login, the host name and the public name of the page, except words that the rules publish anyway."""
    names = {getpass.getuser(), socket.gethostname(), *os.environ.get("AGENT_PERCENT_HOST", "").split(",")}
    names |= {name.split(".")[0] for name in names}
    return [name for name in names if len(squash(name)) > 2 and name.lower() not in KNOWN]


def leaks(text):
    """What a text must never hold, by kind. The same for the prompt and the page, so that what the page showed can
    always go back into a prompt."""
    found = ["a name of this computer" for name in own_names()
             if (squash(name) in squash(text) if len(squash(name)) >= 6 else
                 re.search(rf"(?<![a-z0-9]){re.escape(name)}(?![a-z0-9])", text, re.I))]
    found += [kind for kind, pattern in (("a path", PATH), ("a mail address", MAIL), ("an address", IP4),
                                         ("an address", IP6), ("an address", COLONS)) if pattern.search(text)]
    return found


def unsafe(prompt):
    """What a prompt must never hold: it goes to another company."""
    return leaks(prompt)


def coordinate(value):
    """A number of the model's answer as a place on the map, or ValueError."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or abs(value) > 32768:
        raise ValueError(f"not a place on the map: {value!r}")
    return round(value)


def think(prompt, schema):
    """One thought: (answer, tokens)."""
    if unsafe(prompt):
        raise Stop("The agent stops: its notes held something that must not leave this computer.", tokens=0)
    usage_left()
    with tempfile.TemporaryDirectory() as empty:
        try:
            done = subprocess.run(["claude", "-p", "--model", MODEL, "--tools", "", "--strict-mcp-config",
                                   "--no-session-persistence", "--system-prompt", RULES, "--output-format", "json",
                                   "--json-schema", json.dumps(schema)], input=prompt, cwd=empty, capture_output=True,
                                  text=True, timeout=THINKING)
        except subprocess.TimeoutExpired:
            raise Stop("The agent stops: a thought took too long.") from None
    tokens = None
    try:
        result = json.loads(done.stdout)
        used = result["usage"]
        tokens = sum(used.get(name, 0) for name in ("input_tokens", "output_tokens", "cache_creation_input_tokens",
                                                    "cache_read_input_tokens"))
        return result["structured_output"], tokens
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Stop("The agent stops: it got no answer to its thought.", tokens=tokens) from None


def shown(text):
    """The text as the page may show it: a plain sentence without anything private, or WITHHELD."""
    text = " ".join(str(text).split())[:240]
    if not PLAIN.fullmatch(text) or leaks(text):
        return WITHHELD
    scan = Scan()
    scan.text("a thought", text)
    return WITHHELD if scan.problems else text


def lines(path):
    """(the whole records of a file of one JSON object on each line, the numbers of the damaged lines)."""
    found, damaged = [], []
    # Only a regular file: a folder would crash the reading and a pipe would block it; either counts as no file.
    try:
        text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    except OSError:
        text = ""
    if text:
        for number, line in enumerate(text.splitlines(), 1):
            try:
                record = json.loads(line)
            except ValueError:
                record = None
            if isinstance(record, dict):
                found.append(record)
            elif line.strip():
                damaged.append(number)
    return found, damaged


def write(path, text):
    """Write a file so that a reader sees the old one or the new one, never a part."""
    new = path.with_suffix(".new")
    new.write_text(text)
    new.rename(path)


# How an attempt ended, in the words of pilot.py and lab.py; the result text of an idea holds the same words.
DIED = re.compile(r"died at order (\d+) \((\w+)\), \((-?\d+), (-?\d+), -?\d+\)")
STOOD = re.compile(r"order (\d+) \((\w+)\) not done at \((-?\d+), (-?\d+), -?\d+\)")
ENDED = {"the level was not left": "ended", "the level is finished": "finished"}
RESULT = re.compile(r"It ended: (.*), reached \[(.*?)\], ")
ANSWER = ("better", "died", "done", "end", "film_seconds", "left", "length", "orders", "place", "reached", "route", "score",
          "time", "times", "tried")  # what the agent reads of the lab's answer to a flight


def numeric(value):
    """A finite number, or None: a bool, a text or None is no number here."""
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else None


def pair(value):
    return [round(value[0]), round(value[1])] if isinstance(value, (list, tuple)) and len(value) >= 2 and all(
        numeric(v) is not None for v in value[:2]) else None


def stop_of(idea):
    """Where and how a finished idea's attempt stopped: {keys, how, order, kind, at, left}, or None when it cannot be
    told (an old wording, a text that does not parse, an idea not tried). Read from the idea's result text, which every
    version of the agent wrote from the lab's `end`; `at` of an end without a place in its words is `end_at`."""
    if idea.get("end") != "done" or not isinstance(idea.get("result"), str):
        return None
    found = RESULT.search(idea["result"])
    if not found:
        return None
    end = found[1]
    reached = idea.get("reached")
    keys = len(reached) if isinstance(reached, list) else len(re.findall(r"'[a-z ]+'", found[2]))
    for how, pattern in (("died", DIED), ("stood", STOOD)):
        words = pattern.fullmatch(end)
        if words:
            return {"keys": keys, "how": how, "order": int(words[1]), "kind": words[2],
                    "at": [int(words[3]), int(words[4])], "left": numeric(idea.get("left"))}
    at = pair(idea.get("end_at"))
    if end in ENDED and at:
        return {"keys": keys, "how": ENDED[end], "order": None, "kind": None, "at": at, "left": numeric(idea.get("left"))}
    return None


def score_of(stop):
    """The lab's order of attempts that did not finish: more keys, then less way left. None without a measure."""
    return None if stop["left"] is None else (stop["keys"], -stop["left"])


def fingerprint(stop):
    return stop and (stop["keys"], stop["how"], stop["kind"], stop["at"][0] // CELL, stop["at"][1] // CELL)


def median(values):
    values = sorted(values)
    return values[len(values) // 2] if values else None


def find_wall(run):
    """The wall of STUCK_IDEAS finished ideas (pairs of idea and stop): at least WALL_IDEAS of the stops with the most
    keys of them lie within WALL_RADIUS of one of those stops. None when there is no such place."""
    stops = [stop for _, stop in run if stop]
    if not stops:
        return None
    keys = max(stop["keys"] for stop in stops)
    stops = [stop for stop in stops if stop["keys"] == keys]
    near = max(([other for other in stops if math.dist(other["at"], stop["at"]) <= WALL_RADIUS] for stop in stops), key=len)
    if len(near) < WALL_IDEAS:
        return None
    scores = [score_of(stop) for stop in near if score_of(stop) is not None]
    return {"keys": keys, "at": [median(s["at"][0] for s in near), median(s["at"][1] for s in near)],
            "order": median(s["order"] for s in near if s["order"] is not None), "top": max(scores, default=None)}


def further(stop, wall):
    """A new place of death: further along by the judge's order than every stop of the wall, and away from it."""
    mine = score_of(stop)
    return math.dist(stop["at"], wall["at"]) > WALL_RADIUS and mine is not None and (wall["top"] is None or mine > wall["top"])


def spell(ideas):
    """(the stuck spell that the history ends in, or None; the ideas that ended a spell, as (number, how)).

    A spell begins when the last STUCK_IDEAS finished ideas have no better attempt and a wall (`find_wall`); it ends
    with a better attempt, a stop with more keys than the wall, or a new place further along (`further`). Ideas that
    were given up count neither way. `since` is the number of the first idea of the spell."""
    run, wall, outs = [], None, []
    for idea in ideas:
        if idea.get("end") != "done":
            continue
        stop = stop_of(idea)
        if idea.get("better") is True:
            if wall:
                outs.append((idea.get("number"), "better"))
            run, wall = [], None
            continue
        if wall and stop and (stop["keys"] > wall["keys"] or further(stop, wall)):
            outs.append((idea.get("number"), "keys" if stop["keys"] > wall["keys"] else "place"))
            run, wall = [(idea, stop)], None
            continue
        run.append((idea, stop))
        if wall is None and len(run) >= STUCK_IDEAS:
            wall = find_wall(run[-STUCK_IDEAS:])
            if wall:
                wall["since"] = run[-STUCK_IDEAS][0].get("number")
                run = run[-STUCK_IDEAS:]
    if wall:
        there = [(idea, stop) for idea, stop in run if stop and stop["keys"] == wall["keys"]
                 and math.dist(stop["at"], wall["at"]) <= WALL_RADIUS]
        wall["there"] = [idea.get("number") for idea, _ in there]
    return wall, outs


def next_step(ideas, wall):
    """The step of the search for the next idea of a spell: 0, 1, 2 ... in the order of MODES, from the whole history,
    so that a new run goes on where the last one stopped. A step lasts MODE_IDEAS ideas, or ends at once with an idea
    that ended the way an earlier idea of the spell ended."""
    moded = [idea for idea in ideas if numeric(idea.get("number")) is not None and idea["number"] >= wall["since"]
             and isinstance(idea.get("step"), int) and not isinstance(idea["step"], bool) and idea.get("end") != "open"]
    if not moded:
        return 0
    last = moded[-1]
    mine = fingerprint(stop_of(last))
    earlier = [fingerprint(stop_of(idea)) for idea in ideas if numeric(idea.get("number")) is not None
               and wall["since"] <= idea["number"] < last["number"]]
    if sum(idea["step"] == last["step"] for idea in moded) >= MODE_IDEAS or (mine and mine in earlier):
        return last["step"] + 1
    return last["step"]


def place_name(at, keys):
    """The wall in plain words from a fixed table: the nearest of the start and the goals, and the next goal."""
    near = min(PLACES, key=lambda place: math.dist(place[1], at))[0]
    goal = PLACES[min(keys, len(PLACES) - 2) + 1][0]
    return f"near {near}" if near == goal else f"near {near}, on the way to {goal}"


def capped(text, most):
    """A text of at most `most` characters, cut at a comma or a space."""
    if len(text) <= most:
        return text
    return text[:most - 4].rsplit(",", 1)[0].rsplit(" ", 1)[0] + " ..."


class Agent:
    def __init__(self, results):
        self.results = results
        self.notes = results / "ideas.jsonl"
        self.ideas, self.damaged = lines(self.notes)
        if self.damaged:
            print(f"ideas.jsonl: damaged lines {self.damaged} skipped", file=sys.stderr, flush=True)
        for number, idea in enumerate(self.ideas, 1):  # written by an earlier version, perhaps with a weaker check
            for field in ("idea", "reason", "lesson", "question", "why"):
                if field in idea:
                    idea[field] = shown(idea[field])
            if not isinstance(idea.get("number"), int) or isinstance(idea["number"], bool):
                idea["number"] = number  # earlier versions numbered ideas by their line
            idea.setdefault("end", "done" if "result" in idea else "abandoned")
        cut = [idea for idea in self.ideas if idea["end"] not in ("done", "abandoned")]
        for idea in cut:  # open when the agent ended without closing it: a power cut, a kill
            idea |= {"end": "abandoned", "why": "Cut off: the agent ended before it could close this idea."}
        if self.recover() or cut:
            self.save()
        self.tried = next((idea for idea in reversed(self.ideas) if idea["end"] == "done"), None)
        self.number = max([int(path.stem) for path in (results / "out").glob("*.json")], default=0)
        self.level = json.loads((results / "level.json").read_text())
        self.best = self.last = None
        # Each start is a run with a number one above the history's: a clock that steps back cannot merge two runs.
        self.run_number = max((idea["run"] for idea in self.ideas if numeric(idea.get("run")) is not None), default=0) + 1
        self.told = None  # the spell and step that the page was last told of
        self.furthest = None  # in `again`: the attempt that got furthest among those flown again
        self.block = ""  # the STUCK block of the idea's prompts

    def recover(self):
        """Ideas that the story names and the notes do not: earlier versions saved an idea only when it was tried to its
        end, so that a number could be told and then used again. They are kept as given up, so that no number is used
        twice. True when one was added."""
        told, _ = lines(self.results / "story.jsonl")
        kept = {idea["number"] for idea in self.ideas}
        lost = {event["number"]: event.get("text", "") for event in told if event.get("kind") == "idea"
                and isinstance(event.get("number"), int) and event["number"] not in kept}
        for number, text in sorted(lost.items()):
            self.ideas.append({"number": number, "idea": shown(text), "end": "abandoned", "tokens": None,
                               "why": "Cut off before it was recorded, by an earlier version of the agent."})
        self.ideas.sort(key=lambda idea: idea["number"])
        return bool(lost)

    def next_number(self):
        return max((idea["number"] for idea in self.ideas), default=0) + 1

    def tell(self, kind, **facts):
        with open(self.results / "story.jsonl", "a", encoding="utf-8") as story:
            story.write(json.dumps({"at": round(time.time(), 2), "kind": kind, **facts}) + "\n")

    def lab(self, **order):
        self.number += 1
        number = self.number
        new = self.results / "in" / f"{number}.new"
        new.write_text(json.dumps({"id": number, **order}))
        new.rename(new.with_suffix(".json"))
        answer = self.results / "out" / f"{number}.json"
        try:
            self.wait(answer)
        except BaseException:  # nobody will read the answer: the lab does not begin the order, or stops it
            (self.results / "in" / f"{number}.withdrawn").touch()
            raise
        # An answer that cannot be read, or of another shape, is an answer with an error: never a crash or a wait.
        try:
            found = json.loads(answer.read_text(encoding="utf-8", errors="replace")) if answer.is_file() else None
        except (OSError, ValueError):
            found = None
        if isinstance(found, dict) and ("error" in found or (all(name in found for name in ANSWER) if order["do"] == "try"
                                                             else isinstance(found.get("found"), list)
                                                             and all(isinstance(line, str) for line in found["found"]))):
            return found
        return {"error": "the answer of the game could not be read"}

    def beat(self):
        try:
            beat = json.loads((self.results / "beat.json").read_text())
        except (OSError, ValueError):
            return None
        return beat if isinstance(beat, dict) and isinstance(beat.get("at"), (int, float)) else None

    def wait(self, answer):
        """Wait for an answer as long as the lab works by its own bounds, however slow the computer is.

        The lab beats every 2 s with what it does. The agent stops waiting when the lab is silent for STALL; in an
        attempt, when the engine runs stop coming for STALL or pass the most that the route can need; in a search, when
        STALL has passed after the end that the order gave it; and when the lab has been idle for STALL with the order
        waiting. A look or a judgement goes over the fixed map, so for those the beat alone counts."""
        began = moved = time.time()
        seen = None
        while not os.path.lexists(answer):  # a link to nowhere is there, and cannot be read
            now, beat = time.time(), self.beat()
            if beat is None or now - beat["at"] > STALL:
                if now - max(began, beat["at"] if beat else 0) > STALL:
                    raise Stop("The agent stops: the game does not answer.")
            else:
                mark = (beat.get("id"), beat.get("phase"), beat.get("runs"))
                if mark != seen:
                    seen, moved = mark, now
                if beat.get("phase") == "search":
                    if now > beat.get("until", 0) + STALL:
                        raise Stop("The agent stops: the game searched longer than it was asked to.")
                elif beat.get("phase") in ("attempt", "waiting"):
                    if now - moved > STALL or beat.get("runs", 0) > beat.get("most", math.inf):
                        raise Stop("The agent stops: the game makes no progress.")
            time.sleep(0.1)

    def fly(self, route, changed=0, search=0):
        order = {"do": "try", "route": route, "changed": changed, "search": search}
        if self.best:  # better means better than the agent's best, which the lab does not know by itself
            order["against"] = self.best["score"]
        result = self.lab(**order)
        if "error" not in result:
            result["film_ends"] = time.time() + 1.5 + result["film_seconds"]
            self.last = result
            if self.best is None or result["better"]:
                self.best = result
        return result

    def describe(self, name, result):
        numbered = "\n".join(f"  {n}: {order}" for n, order in enumerate(result["route"].splitlines()[2:], 1))
        return (f"{name}: {result['done']} of {result['orders']} orders done, ended after {result['length']} s at "
                f"{tuple(result['place'])} (x, y, height): {result['end']}. Reached: {result['reached'] or 'no key yet'}. "
                f"About {result['left']} units of way left to the next goal.\nIts orders:\n{numbered}\nWhen they were done:\n  "
                + "\n  ".join(result["times"]) + "\n")

    def state(self):
        text = self.describe("BEST ATTEMPT", self.best)
        if self.last is not self.best:
            text += "\n" + self.describe("LAST ATTEMPT (not better)", self.last)
        text += "\nDOORS, SWITCHES, LIFTS AND TRIGGERS OF THE LEVEL:\n" + "\n".join(self.level["switches"])
        text += "\n\nYOUR LAST IDEAS:\n" + "\n".join(
            f"- {idea.get('idea', 'An idea without a name.')} Result: {idea['result']} Lesson: {idea.get('lesson', '')}"
            if idea["end"] == "done" else f"- {idea.get('idea', 'An idea without a name.')} Given up: {idea.get('why', '')}"
            for idea in self.ideas[-12:] if idea["end"] != "open")
        return text + ("\n\n" + self.block if self.block else "")

    def think(self, idea, prompt, schema):
        """One thought for an idea; its tokens go into the idea's record at once, also when the thought fails."""
        try:
            answer, tokens = think(prompt, schema)
        except Stop as stop:
            if stop.tokens is None:
                idea["uncounted"] += 1
            else:
                idea["tokens"] += stop.tokens
            raise
        except BaseException:
            idea["uncounted"] += 1
            raise
        idea["tokens"] += tokens
        return answer

    def wonder(self, idea):
        self.tell("thinking", about="looking at how the last attempt ended")
        answer = self.think(idea, self.state() + "\n\nFirst `lesson`: what did the last attempt teach you? (empty before "
                            "the first idea.) Then `question`: what do you wonder about now? Then `look`: one to three "
                            "look-ups that answer it: `way` from x, y to to_x, to_y with the keys you have and the numbers "
                            "of the groups that are opened or lowered by then; `objects` or `switches` around x, y.", WONDER)
        # The viewer sees the end of the attempt first, then what the agent makes of it.
        time.sleep(max(0, min(60, self.last["film_ends"] - time.time())))
        if self.tried and answer["lesson"].strip():  # the lesson belongs to the idea whose attempt it was
            self.tried["lesson"] = shown(answer["lesson"])
            self.save()
            self.tell("lesson", text=self.tried["lesson"], idea=self.tried["number"])
            time.sleep(4)
        question = shown(answer["question"])
        idea["question"] = question
        self.tell("question", text=question)
        found = []
        for look in answer["look"][:3]:
            try:
                at = [coordinate(look["x"]), coordinate(look["y"])]
                order = {"do": "look", "what": look["what"], "at": at}
                if look["what"] == "way":
                    order |= {"to": [coordinate(look.get("to_x", 0)), coordinate(look.get("to_y", 0))],
                              "keys": look.get("keys", []), "opened": look.get("opened", [])}
            except ValueError as error:
                found.append(f"{look}: {error}")
                continue
            self.tell("look", what=look["what"], place=at, to=order.get("to"))
            reply = self.lab(**order)
            found.append(f"{look}: " + "; ".join(reply.get("found", [reply.get("error", "")])))
        return question, "\n".join(found)

    def invent(self, idea, question, found, plan=None):
        self.tell("thinking", about="working out an idea")
        ask = (self.state() + f"\n\nYOUR QUESTION: {question}\nWHAT YOU FOUND:\n{found}\n\nNow one idea. `idea`: what you "
               "try. `reason`: why it should work. `base`: change the best or the last route. `replace_from`, `replace_to`: "
               "the numbers of the orders to replace, both included; to add at the end, use the number after the last order "
               "for both. Orders after replace_to stay. `orders`: the new orders, as many as the way needs, up to 25. "
               "`search_seconds`: 0, or up to 60 to let a script try small changes if a fight or a corner goes wrong. "
               "`x`, `y`: the place the idea is about.")
        problem, same = "", None
        for _ in range(3):
            answer = self.think(idea, ask + problem, IDEA)
            base = self.base(answer, plan)
            lines = base["route"].splitlines()
            head, orders = lines[:2], lines[2:]
            first = min(max(1, answer["replace_from"]), len(orders) + 1)
            last = max(first - 1, answer["replace_to"])
            if plan and plan["mode"] == "back":  # the code sets where the change begins, before the wall; the rest goes
                first = min(plan["cut"], len(orders) + 1)
                last = len(orders)
            orders[first - 1:last] = [str(order) for order in answer["orders"][:40]]
            route = "\n".join(head + orders[:200]) + "\n"
            try:
                read_route(route)
            except ValueError as error:
                problem, same = f"\n\nYour last answer could not be used: {error}. Write the orders exactly as described.", None
                continue
            same = self.repeat(route, max(0, min(60, answer["search_seconds"])))
            if same is None:
                return answer, route, first - 1
            problem = (f"\n\nThis route is the same as idea {same[0]} up to where that one "
                       f"{'died' if same[1] == 'died' else 'stood still'}: it would end there again. Change an order before.")
        if same:
            raise GiveUp(f"Every route it wrote repeated idea {same[0]} up to where that one ended.")
        raise Stop("The agent stops: it could not put its idea into orders.")

    def base(self, answer, plan):
        """The attempt an idea changes: the model's choice, but in `again` the one that got furthest, and in `back` the best."""
        if plan and plan["mode"] == "again" and self.furthest and self.furthest[0] == (plan["wall"]["since"], plan["step"]):
            return self.furthest[1]
        if plan and plan["mode"] == "back":
            return self.best
        return self.best if answer["base"] == "best" else self.last

    def repeat(self, route, seconds):
        """(number, how) of a finished idea whose route has the same orders as this one up to the order at which it died
        or stood, so that this route would stop there again; else None. A list of what is known to fail: a filter of
        cost, not a gate of safety (services/runner/README.md). A route that searches may get through where an idea that
        searched less did not."""
        new = route_text(read_route(route)).splitlines()
        for idea in self.ideas:
            stop = stop_of(idea)
            if not stop or stop["how"] not in REFUSED or not isinstance(idea.get("route"), str):
                continue
            try:
                old = route_text(read_route(idea["route"])).splitlines()
            except ValueError:
                continue
            upto = (stop["order"] or 0) + 2  # the level and the start, then the orders up to the one at which it stopped
            if len(new) >= upto and new[:upto] == old[:upto] and (seconds == 0 or (numeric(idea.get("search")) or 0) >= seconds):
                return idea["number"], stop["how"]
        return None

    def save(self):
        write(self.notes, "".join(json.dumps(idea) + "\n" for idea in self.ideas))

    def attempt(self, idea, kept, plan=None):
        """One idea from the question to the result, written into `idea` as it goes."""
        question, found = self.wonder(idea)
        if plan and plan["mode"] == "around":
            found = "\n".join(part for part in (found, self.around(plan)) if part)
        answer, route, changed = self.invent(idea, question, found, plan)
        try:
            place = [coordinate(answer["x"]), coordinate(answer["y"])]
        except ValueError:
            place = None
        idea |= {"idea": shown(answer["idea"]), "reason": shown(answer["reason"]), "place": place}
        self.save()
        self.tell("idea", number=idea["number"], text=idea["idea"], reason=idea["reason"], place=idea["place"])
        idea["search"] = max(0, min(60, answer["search_seconds"]))
        result = self.fly(route, changed, idea["search"])
        if "error" in result:
            idea |= {"result": "It could not be tried.", "failed": True}
            return
        self.record(idea, result)
        self.tried = idea
        if result["better"]:
            write(kept, json.dumps(result))

    def record(self, idea, result):
        idea |= {"result": f"{verdict(result)} It ended: {result['end']}, reached "
                           f"{[name for name, _ in result['reached']]}, {result['left']} units left.",
                 "better": result["better"], "left": result["left"], "reached": result["reached"],
                 "time": result["time"], "died": result["died"], "tried": result["tried"], "route": result["route"],
                 "end_at": pair(result["place"]), "versions": self.level["versions"]}

    def situation(self, kept):
        """None, or the plan of the next idea while the agent is stuck: {wall, step, mode, depth, cut}. Tells the page
        when a spell begins or its mode changes; at the first idea of `again`, flies the furthest attempts again."""
        self.block = ""
        self.out()
        wall, _ = spell(self.ideas)
        if not wall:
            return None
        plan = self.plan_of(wall, next_step(self.ideas, wall))
        mode, place = plan["mode"], place_name(wall["at"], wall["keys"])
        if self.told != (wall["since"], plan["step"]):
            self.told = (wall["since"], plan["step"])
            self.tell("stuck", text=shown(f"I am stuck {place}: {len(wall['there'])} of my ideas ended there. "
                                          f"Now I {DOING[mode]}."), place=wall["at"], ideas=len(wall["there"]), mode=mode)
        if mode == "again" and not any(idea.get("step") == plan["step"] and idea["number"] >= wall["since"]
                                       for idea in self.ideas):
            self.refly(plan, kept)
            if not spell(self.ideas)[0]:  # an attempt flown again was better
                self.out()
                return None
        self.block = self.stuck_block(plan, place)
        return plan

    def out(self):
        """Tells the page that a spell it was told of has ended."""
        if self.told and not spell(self.ideas)[0]:
            self.told = None
            self.tell("unstuck", text=shown("Out of the wall: I got further."))

    def plan_of(self, wall, step):
        mode = MODES[step % len(MODES)]
        rounds = max(1, (wall["order"] - key_order(self.best)) // STEP_BACK) if wall["order"] else 1
        depth = STEP_BACK * (step // len(MODES) % rounds + 1)
        orders = len(self.best["route"].splitlines()) - 2
        return {"wall": wall, "step": step, "mode": mode, "depth": depth, "cut": max(1, (wall["order"] or orders) - depth)}

    def stuck_block(self, plan, place):
        """The STUCK block of the idea's two prompts, at most STUCK_CAP characters: the numbers of the ideas come last."""
        wall = plan["wall"]
        text = (f"STUCK: you are stuck {place}: {len(wall['there'])} of your ideas ended there. The search now: "
                f"{plan['mode']}. " + ASKING[plan["mode"]].format(cut=plan["cut"]) + " Ideas that ended there: "
                + ", ".join(str(n) for n in wall["there"]) + ".")
        return capped(text, STUCK_CAP)

    def refly(self, plan, kept):
        """`again`: fly once more, without a model, the routes of the REFLIES finished ideas that stopped with the most keys
        and at the highest order, not flown again in this spell. One that the judge finds better is the best: it is
        written to best.json and kept as an idea of its own, with tokens 0, which ends the spell."""
        wall, best = plan["wall"], self.best
        flown = {n for idea in self.ideas if idea["number"] >= wall["since"] and isinstance(idea.get("reflown"), list)
                 for n in idea["reflown"]}
        chosen = sorted((idea for idea in self.ideas if stop_of(idea) and isinstance(idea.get("route"), str)
                         and idea["route"] != best["route"] and idea["number"] not in flown),
                        key=lambda idea: (stop_of(idea)["keys"], stop_of(idea)["order"] or 0, idea["number"]),
                        reverse=True)[:REFLIES]
        plan["reflown"], furthest = [idea["number"] for idea in chosen], None
        for old in chosen:
            self.tell("again", idea=old["number"])
            result = self.fly(old["route"])
            if "error" in result:
                continue
            if furthest is None or (result["score"], result["done"]) > (furthest["score"], furthest["done"]):
                furthest = result
            if result["better"]:
                idea = {"number": self.next_number(), "end": "done", "again": old["number"], "tokens": 0, "uncounted": 0,
                        "run": self.run_number, "idea": shown(f"I fly my attempt of idea {old['number']} again."),
                        "reason": shown("The judge measures it anew."), "place": None}
                self.record(idea, result)
                self.ideas.append(idea)
                self.save()
                self.tell("idea", number=idea["number"], text=idea["idea"], reason=idea["reason"], place=None)
                self.tell("result", number=idea["number"], end="done", why=None, better=True, died=result["died"],
                          time=result["time"], failed=False, tokens=0, uncounted=0)
                write(kept, json.dumps(result))  # the attempt flown again is the best now
                self.tried = idea
                break
        if furthest:
            self.last = furthest
            self.furthest = ((wall["since"], plan["step"]), furthest)

    def around(self, plan):
        """`around`: a way from before the wall to the next goal, from the map: with the groups of USED opened first, as
        the judge measures, and with every group only when there is none. Its words, at most WAY_CAP characters."""
        wall, best = plan["wall"], self.best
        start = wall["at"]
        for line in best.get("times", []):
            found = re.match(r"(\d+): .* at \((-?\d+), (-?\d+)\)$", line)
            if found and wall["order"] and int(found[1]) == wall["order"] - 1:
                start = [int(found[2]), int(found[3])]
        keys = [name.split()[0] for name, _ in best["reached"] if name.endswith("key")]
        goal = list(PLACES[min(len(keys), len(PLACES) - 2) + 1][1])
        every = sorted({int(group) for line in self.level.get("switches", []) if isinstance(line, str)
                        for group in re.findall(r"group (\d+)", line)})
        for opened in (list(USED), every):
            self.tell("look", what="way", place=start, to=goal)
            reply = self.lab(do="look", what="way", at=start, to=goal, keys=keys, opened=opened)
            found = reply.get("found") or []
            if found and found[0].startswith("a way of"):
                which = "the doors that the way needs" if opened == list(USED) else "every door"
                return capped(f"A WAY AROUND, from the map with {which} opened: {found[0]}", WAY_CAP)
        return "A WAY AROUND: the map shows none from before the wall."

    def totals(self):
        """What this run cost and gave, for its `rest` event, so that the tokens of each run are in its record."""
        mine = [idea for idea in self.ideas if idea.get("run") == self.run_number]
        numbers = {idea["number"] for idea in mine}
        modes = []
        for idea in mine:
            if idea.get("mode") in MODES and idea["mode"] not in modes[-1:]:
                modes.append(idea["mode"])
        return {"tokens": sum(numeric(idea.get("tokens")) or 0 for idea in mine),
                "uncounted": sum(numeric(idea.get("uncounted")) or 0 for idea in mine), "ideas": len(mine),
                "better": sum(idea.get("better") is True for idea in mine),
                "new_places": sum(how == "place" and n in numbers for n, how in spell(self.ideas)[1]),
                "stuck": sum("step" in idea for idea in mine), "modes": modes}

    def run(self, limit):
        kept = self.results / "best.json"
        start = FIRST_ROUTE
        try:  # only a regular file: a folder or a pipe counts as no best, and a damaged one as the first route
            if kept.is_file():
                start = json.loads(kept.read_text(encoding="utf-8", errors="replace"))["route"]
                read_route(start)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            print("best.json is damaged; the agent begins with the first route", file=sys.stderr, flush=True)
            start = FIRST_ROUTE
        self.tell("start", ideas=len(self.ideas), thinking=bool(limit))
        if self.damaged:
            self.tell("damaged", file="ideas.jsonl", lines=self.damaged)
        if "error" in self.fly(start):
            raise Stop("The agent stops: the game does not start.")
        if not limit:  # only the best attempt, again and again
            raise Stop("Nobody is connected.", "away")
        for _ in range(limit):
            plan = self.situation(kept)
            # The idea has its number, and a line in the notes, before the first token is spent on it: however it ends,
            # it is kept with its tokens and how it ended, and its number is never used again.
            idea = {"number": self.next_number(), "end": "open", "tokens": 0, "uncounted": 0, "before": self.best["left"],
                    "run": self.run_number}
            if plan:
                idea |= {"step": plan["step"], "mode": plan["mode"], "depth": plan["depth"]}
                if "reflown" in plan:
                    idea["reflown"] = plan["reflown"]
            self.ideas.append(idea)
            self.save()
            try:
                self.attempt(idea, kept, plan)
                idea["end"] = "done"
            except GiveUp as given:  # no attempt, and the next idea follows
                idea |= {"end": "abandoned", "why": str(given)}
            except BaseException as stop:
                idea["end"] = "abandoned"
                idea["why"] = (str(stop) if isinstance(stop, Stop) else "The maintainer left."
                               if isinstance(stop, KeyboardInterrupt) else "A fault in the program of the agent.")
                raise
            finally:
                self.save()
                self.tell("result", number=idea["number"], end=idea["end"], why=idea.get("why"),
                          better=idea.get("better", False), died=idea.get("died", False), time=idea.get("time"),
                          failed=idea.get("failed", False),
                          tokens=idea["tokens"], uncounted=idea["uncounted"])
                self.out()
        raise Stop("That was the last idea of this session.", "done")


def key_order(result):
    """The number of the order during which an attempt took its last key: `back` steps back no further than that."""
    keys = [at for name, at in result.get("reached", []) if name.endswith("key")]
    for line in result.get("times", []) if keys else []:
        found = re.match(r"(\d+): .* done at ([0-9.]+) s", line)
        if found and float(found[2]) >= keys[-1]:
            return int(found[1])
    return 0


def verdict(result):
    """What an attempt came to, in the words of the Definition of Done: further, or faster, or neither."""
    if result["time"] is not None:
        return f"Finished in {result['time']:.2f} s" + ("." if result["better"] else ", not faster than the best.")
    if result["better"]:
        return "Got further than ever, then died." if result["died"] else "Got further than ever, without finishing."
    return "Died, no further than before." if result["died"] else "Got no further."


def ideas(text):
    """How many ideas: a whole number from 0 to 100."""
    if not re.fullmatch(r"[0-9]{1,3}", text) or int(text) > 100:
        raise argparse.ArgumentTypeError("a whole number from 0 to 100")
    return int(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ideas", type=ideas, default=15, help="stop after so many ideas (default 15); 0 only shows the best")
    agent = None
    for name in ("SIGHUP", "SIGTERM"):  # the terminal is closed, or the connection is lost
        signal.signal(getattr(signal, name), away)
    try:
        arguments = parser.parse_args()
        agent = Agent(RESULTS)
        agent.run(arguments.ideas)
    except (Stop, KeyboardInterrupt) as stop:
        why = getattr(stop, "why", "away")
        if agent:
            agent.tell("rest", why=why, text=str(stop) or "The maintainer left.", **agent.totals())
        print(str(stop) or "stopped")
    except Exception as error:
        if agent:
            agent.tell("rest", why="fault", text="The agent stopped because of a fault in its program.", **agent.totals())
        raise error


if __name__ == "__main__":
    main()
