"""The replay of a stuck history (AP-52): reads the show's results without changing them, and seeds a clone's own.

    python3 -B services/runner/replay_fixture.py live <story.jsonl>
        counts the lab's attempts since AP-55's deploy, by keys held and band of `left`; prints counts, ids and a time
        only, never a route, a text or a place (condition 15 of runs/AP-52/08-plan-decision.md)
    python3 -B services/runner/replay_fixture.py fixture <ideas.jsonl> <first> <last>
        writes runs/AP-52/replay/ideas.jsonl with the ideas numbered first to last, only the fields of FIELDS, and
        runs/AP-52/replay/best.json with the route of the last better idea up to `last`
    python3 -B services/runner/replay_fixture.py answers [dropped numbers, comma-separated]
        writes runs/AP-52/replay/answers.jsonl, the stand-in model's fixed answers: for each fixture idea that ended
        within WALL_RADIUS of the fixture's wall, the change of the best route that gives that idea's route, search 0
        (condition 8); the ideas named are left out
    python3 -B services/runner/replay_fixture.py report <results folder>
        what the last run of a replay did, in numbers only: each idea's end, mode, keys, band and distance from the
        fixture's wall, whether it was better or a new place, the run's `rest` event and the stand-in's counts
    python3 -B services/runner/replay_fixture.py seed
        makes this clone's services/runner/results from the committed fixture; refuses when it is there already, so that
        no replay starts from what an earlier one left behind

Every file it reads is opened read-only, without following a link and without waiting for a pipe, and only when it is a
regular file; one that cannot be read counts as missing, and a line or an idea of another shape is skipped; each is
said so in the output, and none is repaired. It writes only inside this clone."""
import json
import math
import os
import stat
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FIXTURE = REPO / "runs" / "AP-52" / "replay"
RESULTS = REPO / "services" / "runner" / "results"
SINCE = 1797936177  # 2026-12-22T10:42:57Z, the end of AP-55's deploy (runs/AP-55/16-deploy.md)
FIELDS = ("number", "end", "result", "route", "reached", "left", "better", "died", "tokens", "idea")
BANDS = (("<=49999", 0, 49999), ("50000-99998", 50000, 99998), ("99999", 99999, 99999))


def read(path):
    """The text of a regular file, or None when it is not one or cannot be read."""
    try:
        handle = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        if not stat.S_ISREG(os.fstat(handle).st_mode):
            return None
        chunks = []
        while chunk := os.read(handle, 1 << 20):
            chunks.append(chunk)
    except OSError:
        return None
    finally:
        os.close(handle)
    return b"".join(chunks).decode("utf-8", errors="replace")


def records(text):
    """(the objects of a file of one JSON object on each line, how many lines were not one)."""
    found, bad = [], 0
    for line in (text or "").splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            record = None
        if isinstance(record, dict):
            found.append(record)
        elif line.strip():
            bad += 1
    return found, bad


def numeric(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else None


def live(path):
    text = read(path)
    if text is None:
        print("the file cannot be read: counted as missing")
    events, bad = records(text)
    counts, better, empty, latest = {}, 0, [], None
    for event in events:
        at = numeric(event.get("at"))
        if event.get("kind") != "attempt" or at is None or at < SINCE or event.get("withdrawn") is True:
            continue
        reached = event.get("reached")
        keys = "finished" if numeric(event.get("time")) is not None else len(reached) if isinstance(reached, list) else "?"
        left = numeric(event.get("left"))
        band = next((name for name, low, high in BANDS if left is not None and low <= left <= high), "no measure")
        counts[keys, band] = counts.get((keys, band), 0) + 1
        better += event.get("better") is True
        if left == 99999:
            empty.append(event.get("id") if isinstance(event.get("id"), int) else "?")
        latest = at if latest is None else max(latest, at)
    print(f"attempts since {SINCE} : {sum(counts.values())}")
    print(f"unreadable lines (whole file): {bad}")
    for (keys, band), count in sorted(counts.items(), key=lambda item: (str(item[0][0]), item[0][1])):
        print(f"keys {keys}, left {band}: {count}")
    print(f"better true: {better}")
    print(f"ids with left 99999: {empty}")
    print(f"latest at: {latest}")
    return 0


def whole(idea):
    """An idea with a number, an end and a route of their types; any other is skipped, never repaired."""
    number = idea.get("number")
    return (isinstance(number, int) and not isinstance(number, bool) and isinstance(idea.get("end"), str)
            and isinstance(idea.get("route"), str))


def fixture(path, first, last):
    text = read(path)
    if text is None:
        print("the file cannot be read: counted as missing; no fixture is written")
        return 1
    ideas, bad = records(text)
    kept = [idea for idea in ideas if whole(idea)]
    if len(kept) < len(ideas):
        print(f"{len(ideas) - len(kept)} ideas of another shape skipped (number, end or route missing or of another type)")
    chosen = [{name: idea[name] for name in FIELDS if name in idea} for idea in kept if first <= idea["number"] <= last]
    better = [idea for idea in kept if idea["number"] <= last and idea.get("better") is True]
    if not chosen or not better:
        print("no ideas in that range, or no better idea before it; no fixture is written")
        return 1
    FIXTURE.mkdir(parents=True, exist_ok=True)
    (FIXTURE / "ideas.jsonl").write_text("".join(json.dumps(idea) + "\n" for idea in chosen))
    (FIXTURE / "best.json").write_text(json.dumps({"route": better[-1]["route"]}) + "\n")
    print(f"ideas {first} to {last}: {len(chosen)} written, {bad} unreadable lines skipped; the best is idea "
          f"{better[-1]['number']}; fields: {', '.join(FIELDS)}")
    return 0


def shape(ideas, best):
    """What is wrong with a fixture, or None: it is used as it is, never repaired."""
    if not ideas:
        return "no ideas"
    for idea in ideas:
        if not (whole(idea) and isinstance(idea.get("result"), str)
                and isinstance(idea.get("reached"), list) and "left" in idea and isinstance(idea.get("better"), bool)):
            return f"idea {idea.get('number')} lacks number, end, route, result, reached, left or better"
    if not isinstance(best, dict) or not isinstance(best.get("route"), str):
        return "best.json has no route"
    return None


def load_fixture(folder=None):
    """(ideas, best, what is wrong or None) of the fixture: unreadable files count as missing, nothing is repaired."""
    folder = folder or FIXTURE
    ideas, bad = records(read(folder / "ideas.jsonl"))
    try:
        best = json.loads(read(folder / "best.json") or "null")
    except ValueError:
        best = None
    return ideas, best, "unreadable lines" if bad else shape(ideas, best)


def seed(fixture_folder=None, results=None):
    results = results or RESULTS
    if os.path.lexists(results):
        print(f"{results.name} is there already: `show forget` puts it away first")
        return 1
    ideas, best, wrong = load_fixture(fixture_folder)
    if wrong:
        print(f"the fixture is not of its shape ({wrong}): counted as missing; nothing is seeded")
        return 1
    results.mkdir(exist_ok=True)  # it was not there a moment ago
    (results / "ideas.jsonl").write_text("".join(json.dumps(idea) + "\n" for idea in ideas))
    (results / "best.json").write_text(json.dumps(best))
    print(f"seeded {len(ideas)} ideas and the best route into {results.name}")
    return 0


def agent_module():
    sys.path[:0] = [str(REPO / "services" / "runner" / "agent"), str(REPO / "services" / "runner" / "lab")]
    import agent
    return agent


def orders_of(route, agent):
    """The orders of a route as text, or None when the route cannot be read."""
    try:
        return agent.route_text(agent.read_route(route)).splitlines()
    except ValueError:
        return None


def answers(dropped):
    """The stand-in's answers: each reproduces a recorded idea at the wall when it changes the best route."""
    agent = agent_module()
    ideas, best, wrong = load_fixture()
    if wrong:
        print(f"the fixture is not of its shape ({wrong}): counted as missing; no answers are written")
        return 1
    wall, _ = agent.spell(ideas)
    if not wall:
        print("the fixture has no wall; no answers are written")
        return 1
    base = orders_of(best["route"], agent)
    if base is None:
        print("the best route cannot be read; no answers are written")
        return 1
    kept, left_out = [], []
    for idea in ideas:
        stop = agent.stop_of(idea)
        if not stop or stop["keys"] != wall["keys"] or math.dist(stop["at"], wall["at"]) > agent.WALL_RADIUS:
            continue
        if idea["number"] in dropped:
            left_out.append(idea["number"])
            continue
        mine = orders_of(idea["route"], agent)
        if mine is None or mine[:2] != base[:2]:
            left_out.append(idea["number"])
            continue
        old, new = base[2:], mine[2:]
        same = next((i for i, (a, b) in enumerate(zip(old, new)) if a != b), min(len(old), len(new)))
        tail = next((i for i, (a, b) in enumerate(zip(reversed(old[same:]), reversed(new[same:]))) if a != b),
                    min(len(old), len(new)) - same)
        change = new[same:len(new) - tail]
        made = old[:same] + change + old[len(old) - tail:]
        if len(change) > 40 or made != new:
            left_out.append(idea["number"])
            continue
        kept.append({"idea": f"I try the change of idea {idea['number']} again.", "reason": "It may pass now.",
                     "base": "best", "replace_from": same + 1, "replace_to": len(old) - tail, "orders": change,
                     "search_seconds": 0, "x": stop["at"][0], "y": stop["at"][1], "from": idea["number"]})
    (FIXTURE / "answers.jsonl").write_text("".join(json.dumps(answer) + "\n" for answer in kept))
    print(f"wall at order {wall['order']} with {wall['keys']} keys; {len(kept)} answers from ideas "
          f"{[a['from'] for a in kept]}; left out {left_out}")
    return 0


def results_file(results, name):
    """The text of one of a replay's results files; one that cannot be read is said so and counts as missing."""
    text = read(results / name)
    if text is None:
        print(f"{name} cannot be read: counted as missing")
    return text


def report(folder):
    agent = agent_module()
    ideas, _, wrong = load_fixture()
    if wrong:
        print(f"the fixture is not of its shape ({wrong}): counted as missing; nothing is reported")
        return 1
    wall, _ = agent.spell(ideas)
    if not wall:
        print("the fixture has no wall: no distance from it and no new place is told")
    results = Path(folder)
    done, bad = records(results_file(results, "ideas.jsonl"))
    run = max((idea.get("run") for idea in done if numeric(idea.get("run")) is not None), default=None)
    mine = [idea for idea in done if idea.get("run") == run]
    odd = [idea for idea in mine if not (isinstance(idea.get("number"), int) and isinstance(idea.get("end"), str))]
    if bad or odd:
        print(f"ideas.jsonl: {bad} unreadable lines and {len(odd)} ideas of another shape (number or end) skipped")
    mine = [idea for idea in mine if idea not in odd]
    for idea in mine:
        stop = agent.stop_of(idea)
        away = round(math.dist(stop["at"], wall["at"])) if stop and wall else None
        left = numeric(idea.get("left"))
        band = next((name for name, low, high in BANDS if left is not None and low <= left <= high), "-")
        further = bool(stop and wall and (stop["keys"] > wall["keys"] or agent.further(stop, wall))) if wall else "-"
        print(f"idea {idea['number']}: {idea['end']}, mode {idea.get('mode', '-')}, again {idea.get('again', '-')}, "
              f"keys {stop['keys'] if stop else '-'}, end {stop['how'] if stop else '-'} at order "
              f"{stop['order'] if stop else '-'}, left {left} ({band}), {away} units from the wall, better "
              f"{idea.get('better') is True}, new place {further}, tokens {idea.get('tokens')}")
    told, bad = records(results_file(results, "story.jsonl"))
    if bad:
        print(f"story.jsonl: {bad} unreadable lines skipped")
    print("stuck events:", [event.get("mode") for event in told if event.get("kind") == "stuck"],
          "unstuck events:", sum(event.get("kind") == "unstuck" for event in told),
          "re-flies told:", [event.get("idea") for event in told if event.get("kind") == "again"])
    rest = [event for event in told if event.get("kind") == "rest"][-1:]
    print("last rest:", {key: rest[0].get(key) for key in ("why", "tokens", "uncounted", "ideas", "better", "new_places",
                                                           "stuck", "modes")} if rest else None)
    try:
        counts = json.loads(results_file(results, "stand-in-counts.json") or "null")
    except ValueError:
        counts = None
    if counts is not None and not isinstance(counts, dict):
        print("stand-in-counts.json is of another shape: counted as missing")
    print("stand-in counts:", counts if isinstance(counts, dict) else None)
    return 0


def main(arguments):
    if arguments[:1] == ["live"] and len(arguments) == 2:
        return live(arguments[1])
    if arguments[:1] == ["fixture"] and len(arguments) == 4 and all(a.isdigit() for a in arguments[2:]):
        return fixture(arguments[1], int(arguments[2]), int(arguments[3]))
    if arguments[:1] == ["answers"] and len(arguments) <= 2:
        return answers({int(n) for n in arguments[1].split(",") if n.isdigit()} if len(arguments) == 2 else set())
    if arguments[:1] == ["report"] and len(arguments) == 2:
        return report(arguments[1])
    if arguments == ["seed"]:
        return seed()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
