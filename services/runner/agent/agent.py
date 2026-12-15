"""The operational agent: asks a question about what it sees, looks it up, has an idea, tries it and says what it learned.

It thinks with a headless session without tools in an empty folder, on the login of whoever started it. It thinks
only while the maintainer is connected: it runs in the maintainer's terminal and stops when that terminal goes away. The answers are data: only known orders with numbers reach the lab, and every
text goes through the scan for private data before the page can show it. Before each thought the usage guard is asked.
"""
import argparse
import getpass
import json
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
from check_private import Scan  # noqa: E402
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


def unsafe(prompt):
    """What a prompt must never hold: it goes to another company."""
    own = [re.escape(word) for word in (getpass.getuser(), socket.gethostname()) if len(word) > 2]
    patterns = [r"/(home|root|tmp|Users)\b", r"\b\d{1,3}(\.\d{1,3}){3}\b", r"\S@\S+\.\w", *(rf"\b{word}\b" for word in own)]
    return [pattern for pattern in patterns if re.search(pattern, prompt, re.I)]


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
    """The text as the page may show it."""
    scan = Scan()
    text = " ".join(str(text).split())[:240]
    scan.text("a thought", text)
    return WITHHELD if scan.problems else text


class Agent:
    def __init__(self, results):
        self.results = results
        self.notes = results / "ideas.jsonl"
        self.ideas = [json.loads(line) for line in self.notes.read_text().splitlines()] if self.notes.exists() else []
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
            at = [round(look["x"]), round(look["y"])]
            order = {"do": "look", "what": look["what"], "at": at}
            if look["what"] == "way":
                order |= {"to": [round(look.get("to_x", 0)), round(look.get("to_y", 0))], "keys": look.get("keys", []),
                          "opened": look.get("opened", [])}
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
        new = self.notes.with_suffix(".new")
        new.write_text("".join(json.dumps(idea) + "\n" for idea in self.ideas))
        new.rename(self.notes)

    def run(self, limit):
        kept = self.results / "best.json"
        start = json.loads(kept.read_text())["route"] if kept.exists() else FIRST_ROUTE
        self.tell("start", ideas=len(self.ideas), thinking=bool(limit))
        if "error" in self.fly(start):
            raise Stop("The agent stops: the game does not start.")
        if not limit:  # only the best attempt, again and again
            raise Stop("Nobody is connected.", "away")
        for _ in range(limit):
            question, found, spent = self.wonder()
            answer, route, changed, tokens = self.invent(question, found)
            idea = {"idea": shown(answer["idea"]), "reason": shown(answer["reason"]), "question": question,
                    "tokens": spent + tokens, "place": [round(answer["x"]), round(answer["y"])], "before": self.best["left"]}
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
                    kept.write_text(json.dumps(result))
            self.ideas.append(idea)
            self.save()
        raise Stop("That was the last idea of this session.", "done")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ideas", type=int, default=15, help="stop after so many ideas (default 15); 0 only shows the best")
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
