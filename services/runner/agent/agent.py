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
THINKING = 240  # seconds for one thought of the model, which runs elsewhere; the guard has GUARD
GUARD = 120
# The agent waits for the lab as long as the lab works by its own bounds (see `Agent.wait`), not for a number of seconds.
# STALL is how long the lab may be silent, or make no progress in an attempt: its beat comes every 2 s, and one engine
# run, the longest single step of an attempt, is ended by the lab after 60 s (engine.py).
STALL = 90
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

    def __init__(self, text, why="fault", tokens=None):
        super().__init__(text)
        self.why = why
        self.tokens = tokens  # what a thought cost before it failed: 0 when no model was started, None when unknown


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
        return json.loads(answer.read_text())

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
        while not answer.exists():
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
        return text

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

    def invent(self, idea, question, found):
        self.tell("thinking", about="working out an idea")
        ask = (self.state() + f"\n\nYOUR QUESTION: {question}\nWHAT YOU FOUND:\n{found}\n\nNow one idea. `idea`: what you "
               "try. `reason`: why it should work. `base`: change the best or the last route. `replace_from`, `replace_to`: "
               "the numbers of the orders to replace, both included; to add at the end, use the number after the last order "
               "for both. Orders after replace_to stay. `orders`: the new orders, as many as the way needs, up to 25. "
               "`search_seconds`: 0, or up to 60 to let a script try small changes if a fight or a corner goes wrong. "
               "`x`, `y`: the place the idea is about.")
        problem = ""
        for _ in range(3):
            answer = self.think(idea, ask + problem, IDEA)
            base = self.best if answer["base"] == "best" else self.last
            lines = base["route"].splitlines()
            head, orders = lines[:2], lines[2:]
            first = min(max(1, answer["replace_from"]), len(orders) + 1)
            orders[first - 1:max(first - 1, answer["replace_to"])] = [str(order) for order in answer["orders"][:40]]
            route = "\n".join(head + orders[:200]) + "\n"
            try:
                read_route(route)
                return answer, route, first - 1
            except ValueError as error:
                problem = f"\n\nYour last answer could not be used: {error}. Write the orders exactly as described."
        raise Stop("The agent stops: it could not put its idea into orders.")

    def save(self):
        write(self.notes, "".join(json.dumps(idea) + "\n" for idea in self.ideas))

    def attempt(self, idea, kept):
        """One idea from the question to the result, written into `idea` as it goes."""
        question, found = self.wonder(idea)
        answer, route, changed = self.invent(idea, question, found)
        try:
            place = [coordinate(answer["x"]), coordinate(answer["y"])]
        except ValueError:
            place = None
        idea |= {"idea": shown(answer["idea"]), "reason": shown(answer["reason"]), "place": place}
        self.save()
        self.tell("idea", number=idea["number"], text=idea["idea"], reason=idea["reason"], place=idea["place"])
        result = self.fly(route, changed, max(0, min(60, answer["search_seconds"])))
        if "error" in result:
            idea |= {"result": "It could not be tried.", "failed": True}
            return
        idea |= {"result": f"{verdict(result)} It ended: {result['end']}, reached "
                           f"{[name for name, _ in result['reached']]}, {result['left']} units left.",
                 "better": result["better"], "left": result["left"], "reached": result["reached"],
                 "time": result["time"], "died": result["died"], "tried": result["tried"], "route": result["route"],
                 "versions": self.level["versions"]}
        self.tried = idea
        if result["better"]:
            write(kept, json.dumps(result))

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
            # The idea has its number, and a line in the notes, before the first token is spent on it: however it ends,
            # it is kept with its tokens and how it ended, and its number is never used again.
            idea = {"number": self.next_number(), "end": "open", "tokens": 0, "uncounted": 0, "before": self.best["left"]}
            self.ideas.append(idea)
            self.save()
            try:
                self.attempt(idea, kept)
                idea["end"] = "done"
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
        raise Stop("That was the last idea of this session.", "done")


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
            agent.tell("rest", why=why, text=str(stop) or "The maintainer left.")
        print(str(stop) or "stopped")
    except Exception as error:
        if agent:
            agent.tell("rest", why="fault", text="The agent stopped because of a fault in its program.")
        raise error


if __name__ == "__main__":
    main()
