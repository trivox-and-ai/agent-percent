"""Looks for a faster way: changes a route a little, flies it, and keeps what is better. No model is called."""
import os
import random
import time
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from dataclasses import replace
from functools import partial

from pilot import HALTED, fly

REACH = 6  # while the level is not finished, change one of the last orders that were reached


def changed(route, number, dice):
    """The route with one to three orders changed, the first of them being `number`."""
    orders = list(route.orders)
    for at in {number, *(min(len(orders) - 1, number + dice.randrange(1, 5)) for _ in range(dice.randrange(3)))}:
        order, size = list(orders[at]), dice.choice((4, 12, 32))
        if order[0] == "go" and dice.random() < 0.1 and at > number:
            orders[at] = None
            continue
        for spot in {"go": (1, 2), "use": (1, 2), "shoot": (1, 2)}.get(order[0], ()):
            order[spot] = round(order[spot] + dice.gauss(0, size))
        if order[0] == "go":
            order[3] = round(min(90, max(16, order[3] + dice.gauss(0, 12))))
        if order[0] == "shoot":
            order[3] = round(max(0.2, order[3] + dice.gauss(0, 0.8)), 1)
        orders[at] = tuple(order)
    if dice.random() < 0.15:  # a fight on the way
        x, y = dice.gauss(0, 300), dice.gauss(0, 300)
        place = next((o for o in orders[number:] if o and o[0] == "go"), None)
        if place:
            orders.insert(number, ("shoot", round(place[1] + x), round(place[2] + y), round(dice.uniform(0.4, 2), 1)))
    return replace(route, orders=[order for order in orders if order])


def over(end, withdrawn):
    """True when the time of the search is up or its order was withdrawn; asked by every flight before each engine run."""
    return time.time() > end or os.path.exists(withdrawn)


def search(route, workers, until, tell, best, end, withdrawn):
    """Change the best route again and again, beginning with `best`, its attempt. `until(attempt)` ends it, and so does
    the time `end` or the file `withdrawn`: every flight stops at its next look at the engine then, so that the search
    ends one engine run after its time, however slow the computer is. `tell(route, attempt, better)` hears of each."""
    dice = random.Random()
    halt = partial(over, end, str(withdrawn))
    with ProcessPoolExecutor(workers) as pool:
        running = {}
        while not until(best) and not halt():
            while len(running) < workers:
                last = len(best.marks) if best.time is None else len(route.orders) - 1
                number = min(len(route.orders) - 1,
                             max(0, last - dice.randrange(REACH)) if best.time is None else dice.randrange(last + 1))
                new = changed(route, number, dice)
                running[pool.submit(fly, new, (best, number), halt=halt)] = new
            for done in wait(running, timeout=1, return_when=FIRST_COMPLETED).done:
                new, attempt = running.pop(done), done.result()
                if attempt.reason == HALTED:  # cut off: it says nothing about the route
                    continue
                better = attempt.worth() > best.worth()
                if better:
                    route, best = new, attempt
                tell(new, attempt, better)
        for rest in running:
            rest.cancel()
    return route, best
