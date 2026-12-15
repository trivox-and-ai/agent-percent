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
from pilot import read_route  # noqa: E402

MODEL = "sonnet"
FIRST_ROUTE = "level 2\nstart 608 48 270\ngo 608 -300\n"
WITHHELD = "(text withheld)"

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

    def __init__(self, text, why="fault"):
        super().__init__(text)
        self.why = why


def away(*_):
    raise Stop("The maintainer left.", "away")


def usage_left():
    """Ask the usage guard, the same that stops the development sessions."""
    guard = subprocess.run([sys.executable, str(ROOT / ".claude" / "hooks" / "usage_guard.py")], input="{}", text=True,
                           capture_output=True, timeout=120)
    if guard.returncode:
        raise Stop("Its share of tokens for now is used up.", "tokens")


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
        raise Stop("The agent stops: its notes held something that must not leave this computer.")
    usage_left()
    with tempfile.TemporaryDirectory() as empty:
        done = subprocess.run(["claude", "-p", "--model", MODEL, "--tools", "", "--strict-mcp-config",
                               "--no-session-persistence", "--system-prompt", RULES, "--output-format", "json",
                               "--json-schema", json.dumps(schema)], input=prompt, cwd=empty, capture_output=True,
                              text=True, timeout=240)
    try:
        result = json.loads(done.stdout)
        used = result["usage"]
        tokens = sum(used.get(name, 0) for name in ("input_tokens", "output_tokens", "cache_creation_input_tokens",
                                                    "cache_read_input_tokens"))
        return result["structured_output"], tokens
    except (ValueError, KeyError, TypeError):
        raise Stop("The agent stops: it got no answer to its thought.") from None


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
    if path.exists():
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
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


class Agent:
    def __init__(self, results):
        self.results = results
        self.notes = results / "ideas.jsonl"
        self.ideas, self.damaged = lines(self.notes)
        if self.damaged:
            print(f"ideas.jsonl: damaged lines {self.damaged} skipped", file=sys.stderr, flush=True)
        for idea in self.ideas:  # written by an earlier version, perhaps with a weaker check
            for field in ("idea", "reason", "lesson", "question"):
                if field in idea:
                    idea[field] = shown(idea[field])
        self.number = max([int(path.stem) for path in (results / "out").glob("*.json")], default=0)
        self.level = json.loads((results / "level.json").read_text())
        self.best = self.last = None

    def tell(self, kind, **facts):
        with open(self.results / "story.jsonl", "a", encoding="utf-8") as story:
            story.write(json.dumps({"at": round(time.time(), 2), "kind": kind, **facts}) + "\n")

    def lab(self, **order):
        self.number += 1
        new = self.results / "in" / f"{self.number}.new"
        new.write_text(json.dumps({"id": self.number, **order}))
        new.rename(new.with_suffix(".json"))
        answer, end = self.results / "out" / f"{self.number}.json", time.time() + 400
        while not answer.exists():
            if time.time() > end:
                raise Stop("The agent stops: the game does not answer.")
            time.sleep(0.1)
        return json.loads(answer.read_text())

    def fly(self, route, changed=0, search=0):
        result = self.lab(do="try", route=route, changed=changed, search=search)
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
            f"- {idea['idea']} Result: {idea['result']} Lesson: {idea.get('lesson', '')}" for idea in self.ideas[-12:])
        return text

    def wonder(self):
        self.tell("thinking", about="looking at how the last attempt ended")
        answer, tokens = think(self.state() + "\n\nFirst `lesson`: what did the last attempt teach you? (empty before the "
                               "first idea.) Then `question`: what do you wonder about now? Then `look`: one to three "
                               "look-ups that answer it: `way` from x, y to to_x, to_y with the keys you have and the "
                               "numbers of the groups that are opened or lowered by then; `objects` or `switches` around "
                               "x, y.", WONDER)
        # The viewer sees the end of the attempt first, then what the agent makes of it.
        time.sleep(max(0, min(60, self.last["film_ends"] - time.time())))
        if self.ideas and answer["lesson"].strip():
            self.ideas[-1]["lesson"] = shown(answer["lesson"])
            self.save()
            self.tell("lesson", text=self.ideas[-1]["lesson"], idea=len(self.ideas))
            time.sleep(4)
        question = shown(answer["question"])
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
        return question, "\n".join(found), tokens

    def invent(self, question, found):
        self.tell("thinking", about="working out an idea")
        ask = (self.state() + f"\n\nYOUR QUESTION: {question}\nWHAT YOU FOUND:\n{found}\n\nNow one idea. `idea`: what you "
               "try. `reason`: why it should work. `base`: change the best or the last route. `replace_from`, `replace_to`: "
               "the numbers of the orders to replace, both included; to add at the end, use the number after the last order "
               "for both. Orders after replace_to stay. `orders`: the new orders, as many as the way needs, up to 25. "
               "`search_seconds`: 0, or up to 60 to let a script try small changes if a fight or a corner goes wrong. "
               "`x`, `y`: the place the idea is about.")
        problem, spent = "", 0
        for _ in range(3):
            answer, tokens = think(ask + problem, IDEA)
            spent += tokens
            base = self.best if answer["base"] == "best" else self.last
            lines = base["route"].splitlines()
            head, orders = lines[:2], lines[2:]
            first = min(max(1, answer["replace_from"]), len(orders) + 1)
            orders[first - 1:max(first - 1, answer["replace_to"])] = [str(order) for order in answer["orders"][:40]]
            route = "\n".join(head + orders[:200]) + "\n"
            try:
                read_route(route)
                return answer, route, first - 1, spent
            except ValueError as error:
                problem = f"\n\nYour last answer could not be used: {error}. Write the orders exactly as described."
        raise Stop("The agent stops: it could not put its idea into orders.")

    def save(self):
        write(self.notes, "".join(json.dumps(idea) + "\n" for idea in self.ideas))

    def run(self, limit):
        kept = self.results / "best.json"
        try:
            start = json.loads(kept.read_text())["route"]
            read_route(start)
        except FileNotFoundError:
            start = FIRST_ROUTE
        except (ValueError, KeyError, TypeError):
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
            question, found, spent = self.wonder()
            answer, route, changed, tokens = self.invent(question, found)
            try:
                place = [coordinate(answer["x"]), coordinate(answer["y"])]
            except ValueError:
                place = None
            idea = {"idea": shown(answer["idea"]), "reason": shown(answer["reason"]), "question": question,
                    "tokens": spent + tokens, "place": place, "before": self.best["left"]}
            self.tell("idea", number=len(self.ideas) + 1, text=idea["idea"], reason=idea["reason"], place=idea["place"])
            result = self.fly(route, changed, max(0, min(60, answer["search_seconds"])))
            if "error" in result:
                idea["result"] = "It could not be tried."
            else:
                idea |= {"result": f"{'Better' if result['better'] else 'Not better'}: {result['end']}, reached "
                                   f"{[name for name, _ in result['reached']]}, {result['left']} units left.",
                         "better": result["better"], "left": result["left"], "reached": result["reached"],
                         "time": result["time"], "died": result["died"], "tried": result["tried"], "route": result["route"],
                         "versions": self.level["versions"]}
                if result["better"]:
                    write(kept, json.dumps(result))
            self.ideas.append(idea)
            self.save()
        raise Stop("That was the last idea of this session.", "done")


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
            agent.tell("rest", why=why, text=str(stop) or "The maintainer left.")
        print(str(stop) or "stopped")
    except Exception as error:
        if agent:
            agent.tell("rest", why="fault", text="The agent stopped because of a fault in its program.")
        raise error


if __name__ == "__main__":
    main()
