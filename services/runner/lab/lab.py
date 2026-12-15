"""The lab: takes orders from the agent as files, tries them in the game, films them and writes the story.

/results/in/<n>.json    an order: look something up, or try a route
/results/out/<n>.json   the answer
/results/story.jsonl    what the page shows, one event for each line
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from engine import STEPS_PER_SECOND, WAD, play
from film import Projector, start_screen
from level import Level
from pilot import fly, order_text, read_route, route_text
from search import search

GOALS = [("blue key", (1504, -960)), ("red key", (672, -2960)), ("yellow key", (2272, 768)), ("exit", (1840, 1200))]
USED = [3, 17, 34]  # switches that the way needs; for measuring how far it still is
RESULTS = Path(os.environ.get("RESULTS", "/results"))
WORKERS = max(1, (os.cpu_count() or 2) - 2)


class Story:
    def __init__(self, path):
        self.path = path

    def tell(self, kind, **facts):
        with open(self.path, "a", encoding="utf-8") as story:
            story.write(json.dumps({"at": round(time.time(), 2), "kind": kind, **facts}) + "\n")


def route_version(text):
    """The version of a route: the first 12 hex digits of the SHA-256 of its text as the lab reads it."""
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def write(path, text):
    """Write a file so that a reader sees the old one or the new one, never a part."""
    new = path.with_name(path.name + ".new")
    new.write_text(text)
    new.rename(path)


class Lab:
    def __init__(self, story, projector, versions):
        self.story, self.projector, self.versions = story, projector, versions
        self.level = Level(WAD, "E1M2")
        self.ways = {}
        self.known = {}  # the orders of a route that was flown: the attempt
        self.best = None

    def judge(self, attempt, places):
        """Which goals were reached and when, and how far it still is to the next one."""
        reached, at = [], 0
        for name, (x, y) in GOALS[:-1]:
            at = next((i for i in range(at, len(places)) if abs(places[i][0] - x) < 36 and abs(places[i][1] - y) < 36), None)
            if at is None:
                break
            reached.append([name, round(at / STEPS_PER_SECOND, 2)])
        if attempt.time is not None:
            reached.append(["exit", attempt.time])
            return reached, 0
        keys = frozenset(name.split()[0] for name, _ in reached)
        if keys not in self.ways:
            self.ways[keys] = self.level.walker(keys, USED)
        left, _ = self.ways[keys].way(places[-1][:2], GOALS[len(reached)][1])
        return reached, left if left is not None else 99999

    def attempt(self, route):
        kept, earlier = 0, None
        for orders, old in self.known.items():  # begin where a known attempt and this one part
            same = next((i for i, (a, b) in enumerate(zip(orders, route.orders)) if a != b), min(len(orders), len(route.orders)))
            same = min(same, len(old.marks))
            if same > kept:
                kept, earlier = same, old
        result = fly(route, (earlier, kept) if earlier else None)
        self.known[tuple(route.orders)] = result
        while len(self.known) > 40:
            del self.known[next(iter(self.known))]
        return result

    def try_route(self, order):
        route = read_route(order["route"])
        attempt, tried = self.attempt(route), 1
        if order.get("search") and attempt.time is None:
            end, told = time.time() + min(90, order["search"]), [0.0]

            def tell(new, result, better):
                nonlocal tried
                tried += 1
                if better or time.time() - told[0] > 0.5:
                    told[0] = time.time()
                    self.story.tell("searching", tried=tried, left=max(0, round(end - time.time())), better=better)
            # It is enough when all orders are done: the agent goes on from there.
            route, attempt = search(route, WORKERS, lambda a: time.time() > end or len(a.marks) >= len(route.orders), tell)
            self.known[tuple(route.orders)] = attempt
        places, _ = play(route.level, attempt.steps, whole=True)
        reached, left = self.judge(attempt, places)
        score = [len(reached), -(attempt.time or left)]
        better = self.best is None or score > self.best
        if better:
            self.best = score
        done = len(attempt.marks)
        marks = [0] + [mark[0] for mark in attempt.marks]
        changed = min(max(0, order.get("changed", 0)), len(marks) - 1)
        first = max(0, min(marks[changed] - 4 * STEPS_PER_SECOND, len(attempt.steps) - 10 * STEPS_PER_SECOND))
        first = max(first, len(attempt.steps) - 45 * STEPS_PER_SECOND)
        # The time is the engine's own count for the level (ADR-003), read from levelstat.txt; nobody stops a clock.
        facts = {"id": order["id"], "time": attempt.time, "end": attempt.reason or "the level is finished",
                 "died": "died" in attempt.reason, "reached": reached, "left": left, "better": better, "tried": tried,
                 "length": round(len(attempt.steps) / STEPS_PER_SECOND, 2), "level": route.level,
                 "route_version": route_version(route_text(route)), "versions": self.versions}
        self.projector.show({"level": route.level, "steps": attempt.steps, "first": first, "id": order["id"],
                             "path": [place[:2] for place in places[::5]], "total": facts["length"]})
        self.story.tell("attempt", **facts)
        return facts | {
            "route": route_text(route), "done": done, "orders": len(route.orders), "place": places[-1],
            "times": [f"{n}: {order_text(o)} -> done at {m[0] / STEPS_PER_SECOND:.1f} s at ({m[2][0]:.0f}, {m[2][1]:.0f})"
                      for n, (o, m) in enumerate(zip(route.orders, attempt.marks), 1)],
            "film_seconds": round((len(attempt.steps) - first) / STEPS_PER_SECOND, 1)}

    def look(self, order):
        what, (x, y) = order["what"], order["at"]
        if what == "objects":
            return {"found": self.level.objects(x, y, 450)[:14]}
        if what == "switches":
            return {"found": self.level.switches(x, y, 700)}
        length, way = self.level.walker(order.get("keys", ()), order.get("opened", ())).way((x, y), order["to"])
        if length is not None:
            return {"found": [f"a way of {length} units through these corners: " + " ".join(str(c) for c in way)]}
        if not way:
            return {"found": ["the beginning of this way is inside a wall or a closed door"]}
        near = min(way, key=lambda place: (place[0] - order["to"][0]) ** 2 + (place[1] - order["to"][1]) ** 2)
        return {"found": [f"there is no way with these keys and opened groups; the nearest place that can be reached is "
                          f"{near}. What can be reached and used or walked over, beginning there:"]
                + self.level.switches(places=way)}


def answer(lab, path):
    """The answer to the order in a file; a damaged order gets an error, not the end of the lab."""
    try:
        order = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        return lab.look(order) if order["do"] == "look" else lab.try_route(order)
    except (ValueError, KeyError, TypeError, IndexError, RuntimeError, subprocess.SubprocessError) as error:
        return {"error": f"{type(error).__name__}: {error}"[:200]}


def main():
    for name in ("in", "out"):
        (RESULTS / name).mkdir(exist_ok=True)
    story = Story(RESULTS / "story.jsonl")
    start_screen()
    projector = Projector(RESULTS, story.tell)
    projector.start()
    packages = subprocess.run(["dpkg-query", "-W", "-f", "${Package} ${Version}\n", "dsda-doom", "freedoom"],
                              capture_output=True, text=True).stdout.splitlines()
    lab = Lab(story, projector, packages)
    write(RESULTS / "level.json", json.dumps({
        "name": "Freedoom: Phase 1, E1M2", "lines": lab.level.drawing(), "goals": GOALS, "start": [608, 48],
        "versions": packages, "bar": 55.49, "switches": lab.level.switches()}))
    print("the lab is ready", flush=True)
    while True:
        waiting = sorted((path for path in (RESULTS / "in").glob("*.json") if path.stem.isdigit()),
                         key=lambda path: int(path.stem))
        if not waiting:
            time.sleep(0.1)
            continue
        new = RESULTS / "out" / (waiting[0].name + ".new")
        new.write_text(json.dumps(answer(lab, waiting[0])))
        new.rename(RESULTS / "out" / waiting[0].name)
        waiting[0].unlink()


if __name__ == "__main__":
    sys.exit(main())
