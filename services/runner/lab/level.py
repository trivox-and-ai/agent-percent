"""What the level data says: walls, objects, switches, and which way a walking player can go."""
import heapq
import struct
from collections import defaultdict

NAMES = {1: "player start", 5: "blue key", 40: "blue key", 6: "yellow key", 39: "yellow key", 13: "red key", 38: "red key",
         2001: "shotgun", 2002: "chaingun", 2003: "rocket launcher", 2005: "chainsaw", 2008: "4 shells", 2049: "20 shells",
         2007: "10 bullets", 2048: "50 bullets", 2011: "small medikit (+10)", 2012: "medikit (+25)", 2018: "green armour",
         2019: "blue armour", 2013: "soul sphere (+100)", 2014: "health bonus", 2015: "armour bonus",
         2035: "barrel, explodes", 2028: "lamp post, blocks the way", 3004: "zombie with a pistol",
         9: "zombie with a shotgun", 3001: "imp, throws fire", 3002: "demon, bites"}
KEYS = {26: "blue", 32: "blue", 27: "yellow", 34: "yellow", 28: "red", 33: "red"}
DOORS = {1, 117, 26, 27, 28, 32, 33, 34}
LIFTS = {10, 21, 62, 88, 120, 121, 122, 123}
OPENS = {2, 31, 61, 63, 103, 109}
KINDS = {1: "door, press use", 117: "fast door, press use", 31: "door that opens only from its front side, press use",
         26: "blue door, needs the blue key, press use", 27: "yellow door, needs the yellow key, press use",
         28: "red door, needs the red key, press use", 11: "EXIT of the level, press use", 97: "teleporter, walk over it",
         2: "opens {t} when walked over", 109: "opens {t} when walked over", 63: "switch, opens {t}",
         103: "switch, opens {t}", 23: "switch, lowers {t}", 71: "switch, lowers {t}", 102: "switch, lowers {t}",
         19: "lowers {t} when walked over", 38: "lowers {t} when walked over", 58: "raises {t} when walked over",
         62: "lift {t}, press use to call it", 123: "lift {t}, press use to call it",
         88: "lift {t}, comes down when walked over", 120: "lift {t}, comes down when walked over"}
GRID, HALF = 16, 16


class Level:
    def __init__(self, wad, name):
        data = open(wad, "rb").read()
        count, at = struct.unpack("<ii", data[4:12])
        lumps = [struct.unpack("<ii8s", data[at + i * 16:at + i * 16 + 16]) for i in range(count)]
        names = [lump[2].rstrip(b"\0").decode() for lump in lumps]
        first = names.index(name)

        def read(lump, form):
            start, size, _ = lumps[names.index(lump, first)]
            return list(struct.iter_unpack(form, data[start:start + size]))
        points = read("VERTEXES", "<hh")
        sides = [side[5] for side in read("SIDEDEFS", "<hh8s8s8sH")]
        self.sectors = [(s[0], s[1], s[6]) for s in read("SECTORS", "<hh8s8shhh")]  # floor, ceiling, tag
        self.things = [(x, y, kind) for x, y, _, kind, flags in read("THINGS", "<hhhhh") if flags & 1 and not flags & 16]
        self.lines = [(points[a], points[b], flags, special, tag, sides[right], None if left == 65535 else sides[left])
                      for a, b, flags, special, tag, right, left in read("LINEDEFS", "<hhHHHHH")]
        self.near = defaultdict(set)
        for *_, right, left in self.lines:
            if left is not None:
                self.near[left].add(right)
                self.near[right].add(left)

    def drawing(self):
        """Lines for a map: x1, y1, x2, y2, and what it is (0 wall, 1 step, 2 door or switch)."""
        out = []
        for (x1, y1), (x2, y2), flags, special, _, right, left in self.lines:
            kind = 2 if special else 0 if left is None or flags & 1 else 1
            if kind != 1 or abs(self.sectors[right][0] - self.sectors[left][0]) > 24:
                out.append([x1, y1, x2, y2, kind])
        return out

    def objects(self, x, y, radius):
        found = [(round(((a - x) ** 2 + (b - y) ** 2) ** .5), NAMES[kind], a, b) for a, b, kind in self.things
                 if kind in NAMES and kind != 1]
        return [f"{name} at ({a}, {b}), {far} away" for far, name, a, b in sorted(found) if far <= radius]

    def switches(self, x=None, y=None, radius=1e9, places=None):
        """Doors, switches, lifts and triggers, one line of text for each kind; with `places`, only those beside one."""
        beside = places and {(a // 64 + i, b // 64 + j) for a, b in places for i in (-1, 0, 1) for j in (-1, 0, 1)}
        out = {}
        for (x1, y1), (x2, y2), _, special, tag, *_ in self.lines:
            if special in KINDS:
                mx, my = (x1 + x2) // 2, (y1 + y2) // 2
                if beside and (mx // 64, my // 64) not in beside:
                    continue
                if x is None or ((mx - x) ** 2 + (my - y) ** 2) ** .5 <= radius:
                    where = [s for s, sector in enumerate(self.sectors) if sector[2] == tag] if tag else []
                    out.setdefault((special, tag), []).append((mx, my))
                    out[special, tag, "at"] = [self.middle(s) for s in where][:3]
        text = []
        for key, places in out.items():
            if len(key) == 2:
                moved = " and ".join(str(p) for p in out[(*key, "at")]) or "?"
                text.append(f"{KINDS[key[0]].format(t=f'group {key[1]}, the part near {moved}')}: at "
                            + ", ".join(str(p) for p in places[:4]))
        return text

    def middle(self, sector):
        points = [p for a, b, *_, right, left in self.lines if sector in (right, left) for p in (a, b)]
        return (sum(p[0] for p in points) // len(points), sum(p[1] for p in points) // len(points)) if points else None

    def walker(self, keys=(), opened=()):
        return Walker(self, frozenset(keys), frozenset(opened))


class Walker:
    """Search for a way on a grid, for a player who walks, has some keys and has used some switches."""

    def __init__(self, level, keys, opened):
        self.lines, self.keys, self.seen = level.lines, keys, {}
        self.floor = [s[0] for s in level.sectors]
        self.ceiling = [s[1] for s in level.sectors]
        self.low, self.needs = {}, {}
        groups, how = defaultdict(list), defaultdict(set)
        for number, sector in enumerate(level.sectors):
            groups[sector[2]].append(number)
        for *_, special, tag, _, left in level.lines:
            how[tag].add(special)
            if special in DOORS and left is not None:
                self.needs[left] = KEYS.get(special)
                self.open(level, left)
            if special in LIFTS:
                for s in groups[tag]:
                    self.low[s] = min([level.sectors[n][0] for n in level.near[s]] + [self.floor[s]])
        for tag in opened:
            for s in groups[tag] if tag else ():
                if how[tag] & OPENS:
                    self.open(level, s)
                else:
                    self.floor[s] = min([level.sectors[n][0] for n in level.near[s]] + [self.floor[s]])
        self.grid = defaultdict(list)
        for number, ((x1, y1), (x2, y2), *_) in enumerate(self.lines):
            for gx in range((min(x1, x2) - 64) // 64, (max(x1, x2) + 64) // 64 + 1):
                for gy in range((min(y1, y2) - 64) // 64, (max(y1, y2) + 64) // 64 + 1):
                    self.grid[gx, gy].append(number)

    def open(self, level, s):
        self.ceiling[s] = min(level.sectors[n][1] for n in level.near[s] if n != s) - 4

    def sector(self, x, y):
        y, best = y + .3, None
        for (x1, y1), (x2, y2), *_, right, left in self.lines:
            if (y1 > y) != (y2 > y):
                at = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
                if at > x and (best is None or at < best[0]):
                    best = at, right if (x - x1) * (y2 - y1) - (y - y1) * (x2 - x1) > 0 else left
        return best and best[1]

    def cell(self, x, y):
        """(floor, lowest floor) where a player fits, else None."""
        if (x, y) not in self.seen:
            self.seen[x, y] = self.fits(x, y)
        return self.seen[x, y]

    def fits(self, x, y):
        middle = self.sector(x, y)
        if middle is None:
            return None
        sectors = {middle}
        for number in self.grid[x // 64, y // 64]:
            (x1, y1), (x2, y2), flags, _, _, right, left = self.lines[number]
            if (max(x1, x2) <= x - HALF or min(x1, x2) >= x + HALF or max(y1, y2) <= y - HALF
                    or min(y1, y2) >= y + HALF):
                continue
            side = [(x2 - x1) * (b - y1) - (y2 - y1) * (a - x1) for a in (x - HALF, x + HALF) for b in (y - HALF, y + HALF)]
            if min(side) < 0 < max(side):
                if left is None or flags & 1:
                    return None
                sectors |= {right, left}
        if any(self.needs.get(s) and self.needs[s] not in self.keys for s in sectors):
            return None
        low = max(self.low.get(s, self.floor[s]) for s in sectors)
        return (max(self.floor[s] for s in sectors), low) if min(self.ceiling[s] for s in sectors) - low >= 56 else None

    def way(self, start, goal, close=40):
        """(length, corners) of the shortest way, or (None, the places that can be reached)."""
        start = tuple(round(v / GRID) * GRID for v in start)
        if not self.cell(*start):  # close to a wall: begin beside it
            start = next(((start[0] + dx, start[1] + dy) for r in (16, 32, 48) for dx in (-r, 0, r) for dy in (-r, 0, r)
                          if self.cell(start[0] + dx, start[1] + dy)), None)
            if not start:
                return None, {}
        queue, cost, back = [(0, start)], {start: 0}, {}
        while queue:
            so_far, at = heapq.heappop(queue)
            if abs(at[0] - goal[0]) <= close and abs(at[1] - goal[1]) <= close:
                path = [at]
                while at in back:
                    at = back[at]
                    path.append(at)
                return round(so_far), corners(path[::-1])
            if so_far > cost[at]:
                continue
            here = self.cell(*at)
            for dx in (-GRID, 0, GRID):
                for dy in (-GRID, 0, GRID):
                    to = at[0] + dx, at[1] + dy
                    there = self.cell(*to)
                    if there and there[1] <= here[0] + 24:
                        new = so_far + (dx * dx + dy * dy) ** .5
                        if new < cost.get(to, 1e9):
                            cost[to], back[to] = new, at
                            heapq.heappush(queue, (new, to))
        return None, cost


def corners(path):
    out = [path[0]]
    for a, b, c in zip(path, path[1:], path[2:]):
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            out.append(b)
    return out + [path[-1]]
