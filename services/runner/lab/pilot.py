"""Turns a route into input steps. A route is a text file, one order on each line:

    level 2                  the map of episode 1
    start 608 48 270         where the player stands and looks at the beginning
    go X Y [NEAR]            run until closer than NEAR (40)
    use X Y TO_X TO_Y        run there, look at the second point, press "use" once
    wait above|below Z       stand still until the floor has moved there
    shoot TO_X TO_Y SECONDS  stand still, look at the point and fire

The pilot knows where the player is only from the engine: it plays the steps so far, reads the last position, and adds
the next few steps. Running with a sidestep is faster than straight ahead, so it looks aside of where it goes.
"""
import math
import re
from dataclasses import dataclass, field

from engine import STEPS_PER_SECOND, play

FORWARD, ASIDE, FIRE, USE = 50, 40, 1, 2
LOOK_ASIDE = math.degrees(math.atan2(ASIDE, FORWARD))
CHUNK = 4  # steps between two looks at the position
PATIENCE = 10 * STEPS_PER_SECOND  # steps for one order
HALTED = "halted by the lab"  # the reason of an attempt that was stopped before its end: out of time, or withdrawn


@dataclass
class Route:
    level: int = 1
    start: tuple = (0, 0, 0)
    orders: list = field(default_factory=list)


@dataclass
class Attempt:
    steps: list
    time: float | None
    reason: str = ""
    marks: list = field(default_factory=list)  # (steps, where it looks, place) when each order was done

    def worth(self):
        """Larger is better: a finished attempt by its time, any other by how far it came and how soon."""
        return (1, 0, -self.time) if self.time is not None else (
            0, len(self.marks), -self.marks[-1][0] if self.marks else 0)


NUMBER = re.compile(r"-?[0-9]{1,5}(\.[0-9]{1,3})?")  # plain digits only: no 1e3, 1_0, 0x10, nan, inf or other scripts


def read_route(text):
    """The route of a text, or ValueError. Every number is checked here, where the text comes in."""
    route = Route()
    for number, line in enumerate(text.splitlines(), 1):
        words = line.split("#")[0].split()
        if not words:
            continue
        try:
            name, values = words[0], words[1:]
            if not all(value in ("above", "below") or NUMBER.fullmatch(value) and abs(float(value)) <= 32768
                       for value in values):
                raise ValueError
            if name == "level":
                route.level, = map(int, values)
                if not 1 <= route.level <= 9:
                    raise ValueError
            elif name == "start":
                x, y, angle = map(float, values)
                route.start = x, y, angle
            elif name == "go" and len(values) in (2, 3):
                order = ("go", *map(float, values), *([40.0] if len(values) == 2 else []))
                if not 0 < order[3] <= 1024:  # how near is near enough: a closeness of 0 or less is never reached
                    raise ValueError
                route.orders.append(order)
            elif name == "use":
                x, y, to_x, to_y = map(float, values)
                route.orders.append(("use", x, y, to_x, to_y))
            elif name == "shoot":
                to_x, to_y, seconds = map(float, values)
                if not 0 < seconds <= 10:
                    raise ValueError
                route.orders.append(("shoot", to_x, to_y, seconds))
            elif name == "wait" and values[0] in ("above", "below"):
                route.orders.append(("wait", values[0], float(values[1])))
            else:
                raise ValueError
        except (ValueError, IndexError):
            raise ValueError(f"line {number} of the route cannot be read") from None
    if not route.orders:
        raise ValueError("the route has no orders")
    return route


def route_text(route):
    lines = [f"level {route.level}", "start " + " ".join(f"{value:g}" for value in route.start)]
    return "\n".join(lines + [order_text(order) for order in route.orders]) + "\n"


def order_text(order):
    return " ".join(value if isinstance(value, str) else f"{value:g}" for value in order)


def byte_angle(x, y):
    return round(math.degrees(math.atan2(y, x)) * 256 / 360) % 256


def most_looks(route):
    """The most times that a flight of this route can ask the engine where the player is: its own bound of work."""
    return len(route.orders) * (PATIENCE + 2) + STEPS_PER_SECOND + 1


def fly(route, before=None, say=lambda text: None, halt=lambda: False):
    """Fly a route. `before` is an earlier attempt and a number of orders to take over from it unchanged.

    `halt()` is asked before every look at the engine; when it says yes, the flight ends with the reason HALTED."""
    x, y, angle = route.start
    z, look = None, round(angle * 256 / 360) % 256
    steps, marks, time, alive = [], [], None, True
    if before and before[1]:
        earlier, kept = before
        marks = earlier.marks[:kept]
        count, look, (x, y, z) = marks[-1]
        steps = earlier.steps[:count]

    def add(wanted, forward, aside, buttons=0):
        nonlocal look
        steps.append(bytes([forward, aside, (wanted - look) % 256, buttons]))
        look = wanted

    class Halted(Exception):
        pass

    def see():
        nonlocal x, y, z, time, alive
        if halt():
            raise Halted
        place, alive, time = play(route.level, steps)
        if place:
            x, y, z = place

    def flight():
        for number, order in enumerate(route.orders[len(marks):], len(marks) + 1):
            began = len(steps)
            while time is None:
                if not alive:
                    return Attempt(steps, None, f"died at order {number} ({order[0]}), ({x:.0f}, {y:.0f}, {z:.0f})", marks)
                if len(steps) - began > PATIENCE:
                    return Attempt(steps, None, f"order {number} ({order[0]}) not done at ({x:.0f}, {y:.0f}, {z:.0f})", marks)
                if order[0] == "shoot":
                    for _ in range(round(order[3] * STEPS_PER_SECOND / CHUNK)):
                        way = byte_angle(order[1] - x, order[2] - y)
                        for _ in range(CHUNK):
                            add(way, 0, 0, FIRE)
                        see()
                    break
                if order[0] == "wait":
                    if z is not None and (z >= order[2] if order[1] == "above" else z <= order[2]):
                        break
                    for _ in range(CHUNK):
                        add(look, 0, 0)
                elif math.dist((x, y), order[1:3]) < (order[3] if order[0] == "go" else 16):
                    if order[0] == "use":
                        add(byte_angle(order[3] - x, order[4] - y), 0, 0, USE)
                        see()
                    break
                else:
                    far = math.dist((x, y), order[1:3])
                    way = byte_angle(order[1] - x, order[2] - y)
                    if order[0] == "use" and far < 48:  # slower, so as not to run past the place
                        add(way, 25, 0)
                    else:
                        wanted = (way + round(LOOK_ASIDE * 256 / 360)) % 256
                        for _ in range(CHUNK):
                            add(wanted, FORWARD, ASIDE)
                see()
            marks.append((len(steps), look, (x, y, z or 0)))
            say(f"{len(steps) / STEPS_PER_SECOND:6.2f} s  ({x:.0f}, {y:.0f}, {z or 0:.0f})  {order_text(order)}")
            if time is not None:
                break
        for _ in range(STEPS_PER_SECOND):  # a switch ends the level a few steps after it is pressed
            if time is not None:
                return Attempt(steps, time, "", marks)
            add(look, 0, 0)
            see()
        return Attempt(steps, None, "the level was not left", marks)

    try:
        return flight()
    except Halted:
        return Attempt(steps, None, HALTED, marks)
