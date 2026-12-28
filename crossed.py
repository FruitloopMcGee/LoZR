"""Crossed doors: the dungeons of doorrando.CROSSED swap rooms. Which doorway leads where, and a map of 8x8 rooms for each dungeon on which
the doorways that join are next to each other (the game goes from room to room on it): a room is in the dungeon whose map it is on.

A dungeon's rooms come in blocks (logic/doors*.py BLOCKS: the rooms of a hall, a ledge or a walkway that goes on in the next room; any
other room is one of its own), and the blocks in parts: what a switch joins stays in one dungeon (TOGETHER). The entrance and the boss
stay in their own (ENTRANCE, BOSS). How picks makes a pair of dungeons:
- each gets a size it would like, and parts until it has that, those whose doorways can join (_Picker.share)
- on its map the big blocks come first, then block after block goes on with a doorway, where the most doorways join. When none can, one
  goes to free cells, for stairs to lead there (_Picker.grow). A doorway with nothing that fits beside it is a wall
- the stairs (Stairs.deal), and new stairs to what nothing leads to yet (Stairs.join): from a free corner (SPOTS) to another.
  Sometimes a pair more: another way around

Contained: each entrance is a dungeon of its own, no way leads from one into another. The stairs (STAIRS) are dealt anew for that: each end
gets another one in the same dungeon as its other end. Stairs that go down lead to ones that go up, or to the top of a ladder in a
side-view passage, stairs that go up to the bottom of one. A passage is in the dungeon of its ends (two cells beside each other).
Else the stairs are as in the game, and these and the new ones can lead into another dungeon.

logic/crossed.py: the logic of it.
"""

import doorrando

STEPS = {"E": (1, 0), "W": (-1, 0), "S": (0, 1), "N": (0, -1)}
OPPOSITE = {"E": "W", "W": "E", "S": "N", "N": "S"}
CELLS = 64            # of a dungeon's map
BIG = 5               # blocks of this many rooms go on the map first
STRAY = 0.04          # how often a block goes to free cells though a doorway could go on
MORE_STAIRS = 0.35    # how often a dungeon gets a pair of new stairs that it does not need
FAR = 4               # new stairs are this far from the stairs that a room has (STAIRS_AT)
SHARES, MAPS, DEALS = 20, 8, 4  # ways to share the rooms out, and maps of one, to take the best of, and how often the stairs are dealt on them


class Pieces:
    """The blocks, parts and doorways of these dungeons, once for all seeds"""
    def __init__(self, dungeons, contained):
        self.dungeons, self.contained = dungeons, contained
        modules = {dungeon: doorrando.DUNGEONS[dungeon] for dungeon in dungeons}
        self.moves = doorrando.linked(dungeons)
        cells = {}  # {room: its place on the game's map}
        for dungeon, module in modules.items():
            for n, low in enumerate(module.LAYOUT.split()):
                if low != "..":
                    cells[module.DOORWAYS[0][0] & 0xF00 | int(low, 16)] = (n % 8, n // 8)
        self.doors = {room: {} for room in cells}  # {room: {side: the kind of place its doorway of MOVES has there}}
        self.numbers = {}  # {(room, side): the doorway's number in moves}
        ways = {doorway[:2]: doorway[2:5] for dungeon in dungeons for doorway in doorrando.DOORWAYS[dungeon]}
        for n, move in enumerate(self.moves):
            way, *places = ways[move]
            for room, side, at in zip(move, "EW" if way == "h" else "SN", places):
                assert side not in self.doors[room]
                self.doors[room][side] = at
                self.numbers[room, side] = n
        blocks = [block for module in modules.values() for block in module.BLOCKS]
        inside = {room for block in blocks for room in block}
        assert len(inside) == sum(map(len, blocks))
        blocks += [(room,) for room in cells if room not in inside]
        self.block = {}   # {room: its block's number}
        self.blocks = []  # [{room: its place from the block's first}]
        for n, block in enumerate(blocks):
            self.blocks.append({room: tuple(cells[room][i] - cells[block[0]][i] for i in (0, 1)) for room in block})
            self.block.update((room, n) for room in block)
        self.places = []  # [where on the map the block's first room can be]
        self.entrances = {module.ENTRANCE: dungeon for dungeon, module in modules.items()}
        for block in self.blocks:
            xs, ys = zip(*block.values())
            rows = {7 - block[room][1] for room in self.entrances if room in block}  # (an entrance is on the last row)
            self.places.append([(x, y) for x in range(-min(xs), 8 - max(xs)) for y in range(-min(ys), 8 - max(ys)) if rows <= {y}])
        self.part = list(range(len(blocks)))  # each block's part
        self.stairs = doorrando.stairways(dungeons)
        passages = [(passage, one[1]) for passage, one, _ in self.stairs if passage]
        # (stairs as in the game: a passage is in the dungeon of its left end)
        for rooms in [rooms for module in modules.values() for rooms in module.TOGETHER] + ([] if contained else [(passage[0], room) for passage, room in passages]):
            parts = {self.part[self.block[room]] for room in rooms}
            self.part = [min(parts) if part in parts else part for part in self.part]
        self.parts = {part: [n for n in range(len(blocks)) if self.part[n] == part] for part in dict.fromkeys(self.part)}
        tunnels = {self.block[passage[0]] for passage, _ in passages}
        self.dealt = tunnels if contained else set()  # the blocks that Stairs.deal puts there
        self.ends = [end for _, *two in self.stairs for end in two]
        self.end_at = {end[1]: n for n, end in enumerate(self.ends)}  # {room: the number of its stairs}
        self.rooms, self.ends_in, self.locks = {}, {}, {}  # {part: how many rooms; the stairs' ends; locks that are always there}
        lock_rooms = [room for module in modules.values() for room in module.LOCK_ROOMS]
        for part, numbers in self.parts.items():
            rooms = [room for n in numbers if n not in self.dealt for room in self.blocks[n]]
            self.rooms[part] = len(rooms)
            self.ends_in[part] = [self.end_at[room] for room in rooms if room in self.end_at]
            self.locks[part] = sum(room in rooms for room in lock_rooms)
        self.fixed = {}  # {part: the dungeon it has to be in}
        for dungeon, module in modules.items():
            for room in (module.ENTRANCE, module.BOSS):
                assert self.fixed.setdefault(self.part[self.block[room]], dungeon) == dungeon
        self.fits = {}  # {(side, kind of place): the rooms with such a doorway}
        for room, doors in self.doors.items():
            for door in doors.items():
                self.fits.setdefault(door, []).append(room)
        self.spots = []  # where new stairs can go: (room, x, y)
        for dungeon, module in modules.items():
            stairs_at = getattr(module, "STAIRS_AT", {})
            for room, spots in getattr(module, "SPOTS", {}).items():
                for x, y, _ in spots:
                    if room not in self.end_at or room in stairs_at and max(abs(x - stairs_at[room][0]), abs(y - stairs_at[room][1])) >= FAR:
                        self.spots.append((room, x, y))
        with_spots = {self.block[room] for room, _, _ in self.spots} | {self.block[room] for room in self.end_at} | tunnels
        self.by_stairs = [n in with_spots or any(room in self.entrances for room in block) for n, block in enumerate(self.blocks)]  # can stairs lead there?


_PIECES = {}


def pieces(dungeons, contained):
    if (dungeons, contained) not in _PIECES:
        _PIECES[dungeons, contained] = Pieces(dungeons, contained)
    return _PIECES[dungeons, contained]


class _Picker:
    """most: {dungeon: the most locks}"""
    def __init__(self, rnd, dungeons, contained, most):
        self.rnd, self.p, self.dungeons, self.most = rnd, pieces(dungeons, contained), dungeons, most
        # each seed has sizes of its own: how many rooms each dungeon would like (least: what it has in any case)
        self.least = {dungeon: sum(self.p.rooms[part] for part, now in self.p.fixed.items() if now == dungeon) for dungeon in dungeons}
        left = len(self.p.block) - sum(self.least.values())
        for _ in range(50):  # (any sizes that a map has cells for: none of them more often than another)
            shares = {dungeon: rnd.expovariate(1) for dungeon in dungeons}
            self.like = {dungeon: self.least[dungeon] + left * share / sum(shares.values()) for dungeon, share in shares.items()}
            if max(self.like.values()) <= CELLS + 0.5:
                break

    def share(self, full):
        """Which parts go in which dungeon: {dungeon: its blocks}, and where each pair of stairs is, or None: it does not work out.
        full: the most cells of a map"""
        p, now, size, locks = self.p, dict(self.p.fixed), dict.fromkeys(self.dungeons, 0), dict.fromkeys(self.dungeons, 0)
        cells = lambda part: p.rooms[part] + len(p.ends_in[part]) * p.contained  # (an end of the stairs: half a passage)
        for part, dungeon in now.items():
            size[dungeon] += cells(part)
            locks[dungeon] += p.locks[part]
        parts = [part for part in p.parts if part not in now and p.rooms[part]]
        self.rnd.shuffle(parts)
        for part in sorted(parts, key=lambda part: -(cells(part) // 3)):
            may = [dungeon for dungeon in self.dungeons if locks[dungeon] + p.locks[part] <= self.most[dungeon] and size[dungeon] + p.rooms[part] <= full]
            if not may:
                return None
            wants = [max(0.0, self.like[dungeon] - size[dungeon]) * (size[dungeon] + cells(part) <= self.like[dungeon] + 2) for dungeon in may]
            dungeon = self.rnd.choices(may, wants)[0] if sum(wants) else max(may, key=lambda dungeon: self.like[dungeon] - size[dungeon])
            now[part] = dungeon
            size[dungeon] += cells(part)
            locks[dungeon] += p.locks[part]
        blocks = {dungeon: [n for part in p.parts if now.get(part) == dungeon for n in p.parts[part]] for dungeon in self.dungeons}
        size = {dungeon: sum(p.rooms[part] for part in p.parts if now.get(part) == dungeon) for dungeon in self.dungeons}
        where = {}
        if p.contained:
            where = self._pairs({dungeon: [n for part in p.parts if now.get(part) == dungeon for n in p.ends_in[part]] for dungeon in self.dungeons},
                                {dungeon: (full - count) // 2 for dungeon, count in size.items()})
        elif any(count > full for count in size.values()):
            return None
        return None if where is None else (blocks, where)

    def partners(self, blocks):
        """How many of these blocks' doorways could join at most"""
        doors = {}  # {(side, kind of place): how many}
        for n in blocks:
            for room in self.p.blocks[n]:
                for door in self.p.doors[room].items():
                    doors[door] = doors.get(door, 0) + 1
        return sum(min(count, doors.get((OPPOSITE[side], at), 0)) for (side, at), count in doors.items() if side in "ES")

    def _pairs(self, ends, room):
        """Which dungeon each pair of stairs is in: {its number: dungeon}. It has two ends of these kinds there, and a place for the
        passage (room: how many each has)"""
        left = {}  # {(dungeon, DOWN or UP): how many ends}
        for dungeon, numbers in ends.items():
            for n in numbers:
                kind = dungeon, self.p.ends[n][2]
                left[kind] = left.get(kind, 0) + 1
        ways, where, tries = list(enumerate(self.p.stairs)), {}, 0
        self.rnd.shuffle(ways)

        def put(at):
            nonlocal tries
            if at == len(ways):
                return True
            tries += 1
            n, (passage, one, other) = ways[at]
            for dungeon in self.rnd.sample(self.dungeons, len(self.dungeons)):
                first, second = (dungeon, one[2]), (dungeon, other[2])
                if left.get(first, 0) > (first == second) and left.get(second, 0) and (not passage or room[dungeon] > 0) and tries < 200:
                    left[first] -= 1
                    left[second] -= 1
                    room[dungeon] -= bool(passage)
                    where[n] = dungeon
                    if put(at + 1):
                        return True
                    left[first] += 1
                    left[second] += 1
                    room[dungeon] += bool(passage)
            return False

        return where if put(0) else None

    def grow(self, blocks, tunnels):
        """A map with these blocks, and free cells for so many passages: ({(x, y): room}, how good it is), or None: they don't fit"""
        p, rnd = self.p, self.rnd
        cells, need, left, joints = {}, {}, set(blocks), 0  # need: {an empty cell beside a doorway: {side of it: the doorway's kind of place}}

        def look(n, x, y):
            """(the block's cells with its first room there, how many doorways join, how many become walls, how many wait for another), or None"""
            here, joined, walls, open_ = {}, 0, 0, 0
            for room, (dx, dy) in p.blocks[n].items():
                cell = (x + dx, y + dy)
                if cell in cells or not (0 <= cell[0] < 8 and 0 <= cell[1] < 8):
                    return None
                here[cell] = room
            for cell, room in here.items():
                doors, beside = p.doors[room], need.get(cell, {})
                for side, at in beside.items():
                    if doors.get(side) == at:
                        joined += 1
                    else:
                        walls += 1 + (side in doors)
                for side in doors:
                    if side not in beside:
                        other = (cell[0] + STEPS[side][0], cell[1] + STEPS[side][1])
                        shut = other in cells or not (0 <= other[0] < 8 and 0 <= other[1] < 8)
                        walls += shut
                        open_ += not shut
            return here, joined, walls, open_

        def put(n, here, joined):
            nonlocal joints
            left.discard(n)
            cells.update(here)
            joints += joined
            for cell in here:
                need.pop(cell, None)
            for (x, y), room in here.items():
                for side, at in p.doors[room].items():
                    cell = (x + STEPS[side][0], y + STEPS[side][1])
                    if cell not in cells and 0 <= cell[0] < 8 and 0 <= cell[1] < 8:
                        need.setdefault(cell, {})[OPPOSITE[side]] = at

        def alone(n, most):
            """The best of some places on the map for the block"""
            found = []
            for x, y in rnd.sample(p.places[n], len(p.places[n])):
                place = look(n, x, y)
                if place:
                    found.append((3 * place[1] - 2 * place[2] + rnd.random(), n, place))
                    if len(found) == most:
                        break
            return found

        big = sorted(blocks, key=lambda n: (not any(room in p.entrances for room in p.blocks[n]), -len(p.blocks[n])))
        for n in [n for at, n in enumerate(big) if at == 0 or len(p.blocks[n]) >= BIG]:
            found = alone(n, 6)
            if not found:
                return None
            put(n, *max(found, key=lambda entry: entry[0])[2][:2])
        while left:
            found, stray = [], rnd.random() < STRAY
            if not stray:
                for (x, y), sides in need.items():
                    for side in sides.items():
                        for room in p.fits.get(side, ()):
                            n = p.block[room]
                            if n in left:
                                dx, dy = p.blocks[n][room]
                                place = look(n, x - dx, y - dy)
                                if place:
                                    found.append((3 * place[1] - 2 * place[2] + min(3, place[3]) + len(p.blocks[n]) / 2 + 3 * (not p.by_stairs[n]) + 3 * rnd.random(), n, place))
            if not found:
                # stuck: one that stairs can lead to goes to free cells
                for n in sorted((n for n in left if p.by_stairs[n]), key=lambda n: (-len(p.blocks[n]), rnd.random())):
                    found = alone(n, 6)
                    if found:
                        break
                else:
                    if stray:
                        continue
                    return None
            for _, n, (here, joined, *_) in sorted(found, key=lambda entry: -entry[0]):
                if len(cells) < 20 or len(_rows({*cells, *here})) >= tunnels:
                    put(n, here, joined)
                    break
            else:
                return None
        # (the groups of rooms that doorways join: stairs have to lead to each)
        return (cells, joints - 2 * len(set(_groups(p, cells).values()))) if len(_rows(cells)) >= tunnels else None


def _joints(p, cells):
    """The doorways that join on this map: (room, side, the room there)"""
    for (x, y), room in cells.items():
        for side, at in p.doors[room].items():
            if side in "ES":
                other = cells.get((x + STEPS[side][0], y + STEPS[side][1]))
                if other is not None and p.doors[other].get(OPPOSITE[side]) == at:
                    yield room, side, other


def _groups(p, cells):
    """{block: the first of those that doorways join it to}"""
    group = {p.block[room]: p.block[room] for room in cells.values()}

    def of(n):
        while group[n] != n:
            n = group[n]
        return n

    for room, _, other in _joints(p, cells):
        group[of(p.block[room])] = of(p.block[other])
    return {n: of(n) for n in group}


def _rows(cells):
    """Places for passages: as many cells beside each other, two and two, as there are without a room"""
    pairs = []
    for y in range(8):
        x = 0
        while x < 7:
            if (x, y) in cells or (x + 1, y) in cells:
                x += 1
                continue
            pairs.append((x, y))
            x += 2
    return pairs


class Stairs:
    """The stairs on these maps, {dungeon: {(x, y): room}}. where: which dungeon each pair is in (contained)"""
    def __init__(self, rnd, p, maps, where):
        self.rnd, self.p, self.maps, self.where = rnd, p, maps, where
        self.now = {room: dungeon for dungeon, cells in maps.items() for room in cells.values()}
        self.flat, self.group = [-1] * len(p.moves), {}  # Doors.links in one list (-1: a wall)
        for cells in maps.values():
            self.group.update(_groups(p, cells))
            for room, side, other in _joints(p, cells):
                self.flat[p.numbers[room, side]] = p.numbers[other, OPPOSITE[side]]

    def deal(self):
        """(the ends that p.stairs have now, two each, the maps with the passages)"""
        p = self.p
        if not p.contained:
            return list(range(len(p.ends))), self.maps
        best = None
        for _ in range(6):  # (the one that leads to the most groups of rooms)
            ends = {}  # {(dungeon, DOWN or UP): the ends in it}
            for n in self.rnd.sample(range(len(p.ends)), len(p.ends)):
                ends.setdefault((self.now[p.ends[n][1]], p.ends[n][2]), []).append(n)
            flat = [ends[self.where[n], end[2]].pop() for n, (_, *two) in enumerate(p.stairs) for end in two]
            group = dict(self.group)
            for n in range(0, len(flat), 2):
                one, two = (group[p.block[p.ends[end][1]]] for end in flat[n:n + 2])
                group = {n: one if first == two else first for n, first in group.items()}
            groups = len(set(group.values()))
            if best is None or groups < best[0]:
                best = groups, flat
        maps = {dungeon: dict(cells) for dungeon, cells in self.maps.items()}
        places = {dungeon: _rows(cells) for dungeon, cells in maps.items()}
        for pairs in places.values():
            self.rnd.shuffle(pairs)
        for n, (passage, _, _) in enumerate(p.stairs):
            if passage:
                x, y = places[self.where[n]].pop()
                maps[self.where[n]].update({(x, y): passage[0], (x + 1, y): passage[1]})
        return best[1], maps

    def join(self, look):
        """The new stairs, [((room, x, y), (room, x, y))], first those that are needed. None: it can't be done. look(new stairs):
        logic/crossed.py Leads.look"""
        rnd, new = self.rnd, []

        def ends(inside):
            """Pairs of free spots: one that is inside, the other not. Any order"""
            used = {end[0] for pair in new for end in pair}
            free = [spot for spot in self.p.spots if spot[0] not in used]
            start = {}
            for spot in free:
                if spot in inside:
                    start.setdefault(self.now[spot[0]] if self.p.contained else None, []).append(spot)
            pairs = []
            for spot in rnd.sample(free, len(free)):
                starts = start.get(self.now[spot[0]] if self.p.contained else None) if spot not in inside else None
                starts = [other for other in starts or () if other[0] != spot[0]]
                if starts:
                    pairs.append((rnd.choice(starts), spot))
            return pairs

        missing, inside, apart = look(new)
        while missing or apart:
            best = None
            for pair in ends(inside if missing else apart[0])[:6]:
                found = look(new + [pair])
                if best is None or (found[0], len(found[2])) < best[0]:
                    best = (found[0], len(found[2])), pair, found
            if best is None or best[0] >= (missing, len(apart)):
                return None
            new.append(best[1])
            missing, inside, apart = best[2]
        for dungeon in self.maps:
            if rnd.random() < MORE_STAIRS:
                used = {end[0] for pair in new for end in pair}
                free = [spot for spot in self.p.spots if spot[0] not in used and self.now[spot[0]] == dungeon]
                if len(free) > 1:
                    one = rnd.choice(free)
                    others = [spot for spot in self.p.spots if spot[0] not in used and self.p.block[spot[0]] != self.p.block[one[0]]
                              and (self.now[spot[0]] == dungeon or not self.p.contained)]
                    if others:
                        new.append((one, rnd.choice(others)))
        return [pair if rnd.random() < 0.5 else pair[::-1] for pair in new]


def picks(rnd, dungeons, contained, look, most):
    """(links, layouts, stairs, new stairs) for Doors, one after another. look: of these four, logic/crossed.py Leads.look. most: {dungeon: the
    most locks}"""
    for _ in range(500):
        picker = _Picker(rnd, dungeons, contained, most)
        p = picker.p
        for tries in range(120):  # (the sizes are what the seed would like, until it is clear that they can't be)
            shared = [shared for shared in (picker.share(CELLS - tries // 20) for _ in range(SHARES)) if shared]
            if not shared:
                continue
            blocks, where = max(shared, key=lambda shared: sum(map(picker.partners, shared[0].values())))
            maps = {}
            for dungeon in dungeons:
                tunnels = sum(now == dungeon and bool(p.stairs[n][0]) for n, now in where.items())
                grown = max((picker.grow(blocks[dungeon], tunnels) for _ in range(MAPS)), key=lambda grown: grown[1] if grown else -CELLS)
                if grown is None:
                    break
                maps[dungeon] = grown[0]
            else:
                yield from _found(rnd, p, maps, where, look)


def _found(rnd, p, maps, where, look):
    """What picks gives for these maps"""
    stairs = Stairs(rnd, p, maps, where)
    if sum(n == link for n, link in enumerate(stairs.flat)) > len(stairs.flat) // 2:
        return  # (much is as in the game)

    def split(flat, count):
        """The part of each dungeon"""
        result, at = {}, 0
        for dungeon in p.dungeons:
            result[dungeon], at = flat[at:at + count(dungeon)], at + count(dungeon)
        return result

    links = split(stairs.flat, lambda dungeon: len(doorrando.MOVES[dungeon]))
    for _ in range(DEALS if p.contained else 1):
        numbers, full = stairs.deal()
        layouts = {dungeon: [cells.get((n % 8, n // 8), 0) for n in range(64)] for dungeon, cells in full.items()}
        ends = split(numbers, lambda dungeon: 2 * len(doorrando.DUNGEONS[dungeon].STAIRS))
        new = stairs.join(lambda new: look(links, layouts, ends, new))
        if new is not None:
            yield links, layouts, ends, new
