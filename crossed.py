"""Crossed doors: dungeons swap rooms. This picks each dungeon's rooms and lays them out on its map.

The game moves from room to room on an 8x8 map, so rooms joined by a doorway must be next to each other on it.

Words used here (the lists are in logic/doors*.py):
- block: rooms that stay together (BLOCKS), like a hall or a ledge that goes on in the next room
- part: blocks that stay in one dungeon (TOGETHER), like a switch and its blocks
- ENTRANCE, BOSS, STAYS: rooms that never leave their dungeon

How pick works:
1. _Share gives each dungeon a random size and deals out the parts, then swaps some so more doorways fit
2. _grow lays out one dungeon: big blocks first, then whatever joins the most doorways. A doorway with no match becomes a wall
3. _dealStairs and _newStairs join what doorways could not reach
4. doorrando.py picks the doors. A dungeon that fails is tried again

Contained: no stairs lead out of a dungeon, so the game's stairs get new partners (down to up, or through a side-view passage).
Otherwise the game's stairs stay as they are, and new ones can lead to another dungeon.

Floors (setting dungeonfloors): up to MOST_FLOORS maps for one dungeon. In Plan.cells, rows 0-7 are floor 1, rows 8-15 floor 2...
Only stairs go between floors. The entrance is on floor 1.

The logic for this is in logic/crossed.py."""

import copy

import doorrando
from logic.doorkinds import DOWN, KEY, OPEN, UP

STEPS = {"E": (1, 0), "W": (-1, 0), "S": (0, 1), "N": (0, -1)}
OPPOSITE = {"E": "W", "W": "E", "S": "N", "N": "S"}
CELLS = 64            # of a dungeon's map (a floor)
MOST_FLOORS = 4
LAST = (7, 31)        # no room there: this cell's number, $FF, is none in the game's code (patches/crossed.py)
SMALLEST = 10         # rooms a dungeon would like at least (if what stays in it has no more)
TINY = 6              # the same with floors
FLOOR_ROOMS = 54      # so many cells of each floor a dungeon with more than one can use
SECOND_FLOOR = 0.4    # how often a dungeon that needs no other floor gets one, if it has so many cells:
ENOUGH = 26
SPARE = 3             # a dungeon has so many checks more than it has items of its own, but for small keys
BIG = 4               # blocks of this many rooms go on the map first
STRAY = 0.04          # how often a block goes to free cells though a doorway could go on
MORE_STAIRS = 0.35    # how often a dungeon gets a pair of new stairs that it does not need
FEW = 4               # (on its map: it goes there early, beside one of these)
SCARCE = 30           # doorways that fit a block that has no other way in: with fewer than these it takes some care
FAR = 4               # new stairs are this far from the stairs that a room has (STAIRS_AT)
SWAPS = 600           # for each dungeon: how often two parts are tried in each other's place
MAPS, DEALS = 10, 6   # maps of a dungeon, and ways to deal its stairs, to take the best of
TRIES, ROUNDS = 8, 60  # how often a dungeon is tried again with its rooms, and all of them with others


class Pieces:
    """The blocks, parts and doorways of these dungeons, once for all seeds"""
    def __init__(self, dungeons, contained):
        self.dungeons, self.contained = dungeons, contained
        self.homes = homes = doorrando.homes(dungeons)
        modules = {home: doorrando.DUNGEONS[home] for home in homes}
        self.moves = doorrando.linked(homes)
        cells, self.home = {}, {}  # {room: its place on the game's map}, {room: the dungeon it is from}
        for dungeon in homes:
            cells.update(doorrando.layoutOf(dungeon))
            self.home.update(dict.fromkeys(doorrando.roomsOf(dungeon), dungeon))
        self.shadows = {}  # {room: the others that take its place later on}
        for module in modules.values():
            for one, other in getattr(module, "SHADOWS", {}).items():
                self.shadows.setdefault(one if one in cells else other, []).append(other if one in cells else one)
        self.doors = {room: {} for room in cells}  # {room: {side: the kind of place its doorway of MOVES has there}}
        self.behind = {}   # {(room, side): the room behind that doorway in the game}
        self.numbers = {move: n for n, move in enumerate(self.moves)}
        self.halves = {}   # {room: [(its doorway: the dungeon it is from, number in DOORWAYS), the room behind it in the game, is it the first room?, does it move?]}
        moves = set(self.moves)
        for dungeon, module in modules.items():
            for n, (a, b, way, *places) in enumerate(module.DOORWAYS):
                if (a, b) in module.WALLS:
                    continue
                for room, other, side, at in zip((a, b), (b, a), "EW" if way == "h" else "SN", places):
                    if room not in self.home:
                        continue  # (behind a doorway of a room of our own)
                    self.halves.setdefault(room, []).append(((dungeon, n), other, room == a, (a, b) in moves))
                    if (a, b) in moves:
                        assert side not in self.doors[room], "%03X: two doorways in one side" % room
                        self.doors[room][side] = at
                        self.behind[room, side] = other
        blocks = [tuple(room for room in block if room in cells) for module in modules.values() for block in module.BLOCKS]
        inside = {room for block in blocks for room in block}
        assert len(inside) == sum(map(len, blocks)), "a room in two blocks"
        blocks = [block for block in blocks if block] + [(room,) for room in cells if room not in inside]
        self.block = {}    # {room: its block's number}
        self.blocks = []   # [{room: its place from the block's first}]
        for n, block in enumerate(blocks):
            self.blocks.append({room: tuple(cells[room][i] - cells[block[0]][i] for i in (0, 1)) for room in block})
            self.block.update((room, n) for room in block)
        self.places = []   # [where on the map the block's first room can be]
        self.entrances = {module.ENTRANCE: dungeon for dungeon, module in modules.items() if module.ENTRANCE}
        for block in self.blocks:
            xs, ys = zip(*block.values())
            rows = {7 - block[room][1] for room in self.entrances if room in block}  # (an entrance is on the last row)
            self.places.append([(x, y) for x in range(-min(xs), 8 - max(xs)) for y in range(-min(ys), 8 - max(ys)) if rows <= {y}])
            assert self.places[-1], "no place on the map: %s" % ", ".join("%03X" % room for room in block)
        self.part = list(range(len(blocks)))  # each block's part
        self.stairs = doorrando.stairways(dungeons)
        passages = [(passage, one[1]) for passage, one, _ in self.stairs if passage]
        # (stairs as in the game: a passage is in the dungeon of its left end)
        for rooms in [rooms for module in modules.values() for rooms in module.TOGETHER] + ([] if contained else [(passage[0], room) for passage, room in passages]):
            parts = {self.part[self.block[room]] for room in rooms if room in self.block}
            self.part = [min(parts) if part in parts else part for part in self.part]
        self.parts = {part: [n for n in range(len(blocks)) if self.part[n] == part] for part in dict.fromkeys(self.part)}
        tunnels = {self.block[passage[0]] for passage, _ in passages}
        self.dealt = tunnels if contained else set()  # the blocks that _dealStairs puts there
        self.ends = [end for _, *two in self.stairs for end in two]
        end_at = {}  # {room: the numbers of its stairs}
        for n, end in enumerate(self.ends):
            end_at.setdefault(end[1], []).append(n)
        self.spots = {}    # {room: [(room, x, y)]}: where new stairs can go
        for dungeon, module in modules.items():
            stairs_at = getattr(module, "STAIRS_AT", {})
            for room, spots in getattr(module, "SPOTS", {}).items():
                for x, y, _ in spots:
                    if room not in end_at or room in stairs_at and max(abs(x - stairs_at[room][0]), abs(y - stairs_at[room][1])) >= FAR:
                        self.spots.setdefault(room, []).append((room, x, y))
        with_spots = {self.block[room] for room in [*self.spots, *self.entrances, *(end_at if contained else ())]} | tunnels
        # (stairs as in the game: they lead there from a block with a spot)
        with_spots |= {self.block[other[1]] for _, *two in self.stairs for one, other in (two, two[::-1]) if self.block[one[1]] in with_spots}
        # Blocks that may sit on their own: stairs can reach them, or they have no doorways
        self.by_stairs = [n in with_spots or not any(self.doors[room] for room in block) for n, block in enumerate(self.blocks)]
        self.rooms, self.ends_in, self.cells, self.openings, self.key_blocks = {}, {}, {}, {}, {}
        # By part: rooms, stair ends, cells needed, {(side, kind of place): doorways}, fixed locks
        half = 2 * len(tunnels) / max(1, len(self.ends)) if contained else 0  # (an end of the stairs: half a passage, if all have one)
        self.lock_rooms = [room for module in modules.values() for room in module.LOCK_ROOMS]
        for part, numbers in self.parts.items():
            rooms = [room for n in numbers if n not in self.dealt for room in self.blocks[n]]
            self.rooms[part] = rooms
            self.ends_in[part] = [n for room in rooms for n in end_at.get(room, ())]
            self.cells[part] = len(rooms) + half * len(self.ends_in[part])
            self.key_blocks[part] = sum(room in rooms for room in self.lock_rooms)
            openings = self.openings[part] = {}
            for room in rooms:
                for door in self.doors[room].items():
                    openings[door] = openings.get(door, 0) + 1
        self.fixed = {}    # {part: the dungeon it has to be in}
        for dungeon, module in modules.items():
            for room in (module.ENTRANCE, module.BOSS, *getattr(module, "STAYS", ())):
                if room in self.block:
                    assert self.fixed.setdefault(self.part[self.block[room]], dungeon) == dungeon

    def scarceDoors(self, alone):
        """{part: [doorways that could reach it, if few fit: [(side, kind of place), how many the part has itself]]}.
        alone: blocks that need a doorway because stairs did not help"""
        every, scarce = {}, {}
        for openings in self.openings.values():
            for door, count in openings.items():
                every[door] = every.get(door, 0) + count
        for part, numbers in self.parts.items():
            for n in numbers:
                doors = [(OPPOSITE[side], at) for room in self.blocks[n] for side, at in self.doors[room].items()]
                if (n in alone or not self.by_stairs[n]) and sum(every.get(door, 0) for door in doors) <= SCARCE:
                    scarce.setdefault(part, []).append([(door, self.openings[part].get(door, 0)) for door in doors])
        return scarce


_PIECES = {}


def pieces(dungeons, contained):
    import ownrooms
    key = dungeons, contained, *ownrooms.key()
    if key not in _PIECES:
        for old in [old for old in _PIECES if old[2]]:
            del _PIECES[old]
        _PIECES[key] = Pieces(dungeons, contained)
    return _PIECES[key]


class Plan:
    """A crossed dungeon: what is in it, and where that leads"""
    def __init__(self, p, number, cells):
        self.p, self.number, self.home = p, number, p.home
        self.cells = cells     # {(x, y): room}. (y: 8 rows for each floor)
        self.across = {}       # {(room, the room behind the doorway in the game): (the room it leads to, the one behind that doorway in the game)}
        for room, side, other in _joints(p, cells):
            one, two = (room, p.behind[room, side]), (other, p.behind[other, OPPOSITE[side]])
            self.across[one], self.across[two] = two, one
        self.stairs = []       # [(which pair of STAIRS of all these dungeons, its two ends)], as doorrando.stairways has them
        self.new = []          # as Doors.new_stairs
        self.kinds = {}        # {(the dungeon a doorway is from, its number in DOORWAYS): what it is}
        self.shut = []         # its rooms that shut
        self.settle()

    def settle(self):
        """Once its rooms are there (the passages come later)"""
        p = self.p
        self.rooms = [*self.cells.values(), *(room for one in self.cells.values() for room in p.shadows.get(one, ()))]
        self.key_blocks = sum(room in self.rooms for room in p.lock_rooms)  # (how many)
        self.at_room = {}      # {room: its doorways that are no walls, by what their first room has there}
        self.doorways = []     # all of these
        for room in self.rooms:
            for where, behind, first, moves in p.halves.get(room, ()):
                there = self.across.get((room, behind)) if moves else (behind, room)
                if there is None:
                    continue
                if not first and moves:
                    where = next(half[0] for half in p.halves[there[0]] if half[1] == there[1])
                self.at_room.setdefault(room, []).append(where)
                if first:
                    self.doorways.append(where)
        self.kill_rooms = [room for room in self.rooms if room in doorrando.KILL_ROOMS[p.home[room]]]

    def canShut(self, room):
        """Has the room an open doorway? (Else there is none to shut)"""
        return any(self.kinds.get(where) == OPEN for where in self.at_room.get(room, ()))

    def locks(self):
        """How many small keys it takes"""
        return self.key_blocks + sum(kind == KEY for kind in self.kinds.values())


def parts(plans, dungeons):
    """links, layouts, stairs and new stairs of doorrando.Doors"""
    p = plans[0].p
    across = {joint: there for plan in plans for joint, there in plan.across.items()}
    links = {home: [p.numbers[across[move][::-1]] if move in across else -1 for move in doorrando.MOVES[home]] for home in p.homes}
    layouts = {plan.number: [plan.cells.get((n % 8, n // 8), 0) for n in range(CELLS * floorsOf(plan.cells))] for plan in plans}
    ends, at = {end: n for n, end in enumerate(p.ends)}, {n: two for plan in plans for n, *two in plan.stairs}
    numbers, stairs = iter([ends[end] for n in range(len(p.stairs)) for end in at[n]]), {}
    for dungeon in p.homes:
        stairs[dungeon] = [next(numbers) for _ in range(2 * len(doorrando.DUNGEONS[dungeon].STAIRS))]
    return links, {dungeon: layouts[dungeon] for dungeon in dungeons}, stairs, [pair for plan in plans for pair in plan.new]


def floorsOf(cells):
    return max(y for _, y in cells) // 8 + 1


def _next(cell, side):
    """The cell on this side of it, None: the map ends there"""
    x, y = cell[0] + STEPS[side][0], cell[1] + STEPS[side][1]
    return (x, y) if 0 <= x < 8 and y // 8 == cell[1] // 8 else None


class Build:
    """A dungeon that a plan builds (planworld.py). cells: {(x, y): room}. exact: these rooms and no others, else the picker goes on from them.
    size: how many cells it would like then. problem, rooms: why it did not work, and where"""
    def __init__(self, cells, exact=True, size=None):
        self.cells, self.exact, self.size, self.problem, self.rooms, self.fails = cells, exact, size, "", (), 0

    def plan(self, rnd, p, dungeon, blocks, pairs, leads, doors):
        """Its plan with these pairs of stairs, or None"""
        plan = Plan(p, dungeon, dict(self.cells))
        if len(_rows(plan.cells, 1)) < sum(p.stairs[n][0] is not None for n in pairs):
            self.problem = "space"
            return None
        _dealStairs(rnd, p, plan, blocks, pairs, 1)
        if _newStairs(rnd, p, [plan], leads, set()):
            missing = leads.look([plan])[0]
            self.problem, self.rooms = "reach" if missing else "switch", sorted(set(missing))
            return None
        if not doors([plan]):
            self.problem = "keys"
            return None
        return plan


def tooFull(p, builds):
    """The dungeon that a plan builds and whose stairs have the least space for their passages, if it can be too little. Or None"""
    lacks = {}
    for dungeon, build in builds.items():
        if build.exact:
            rooms = set(build.cells.values())
            lacks[dungeon] = sum(end[1] in rooms for end in p.ends) // 2 - len(_rows(build.cells, 1))
    worst = max(lacks, key=lacks.get, default=None)
    return worst if worst is not None and lacks[worst] > 0 else None


BUILD_TRIES = 24      # ways to deal the stairs of a dungeon that a plan builds


def pick(rnd, dungeons, contained, leads, most, doors, floors=1, builds={}):
    """The dungeons' plans, or None if it did not work out. leads: logic/crossed.py Leads. most: {dungeon: most locks}.
    doors(plans) picks their doors (False: none fit). floors: the most a dungeon can have. builds: {dungeon: Build}"""
    p = pieces(dungeons, contained)
    if builds:
        p = copy.copy(p)
        p.fixed = {**p.fixed, **{p.part[p.block[room]]: dungeon for dungeon, build in builds.items() for room in build.cells.values()}}
    exact = {dungeon: len(_rows(build.cells, 1)) for dungeon, build in builds.items() if build.exact}  # (and how many passages have space)
    alone = set()  # blocks with stairs or a spot that did not help: a doorway has to lead there
    for tries in range(ROUNDS):
        shared = _Share(rnd, p, leads, most, CELLS - tries // 6, alone, floors, exact, {dungeon: build.size for dungeon, build in builds.items() if build.size}).best()  # (the sizes are what the seed would like, until it is clear that they can't be)
        if not shared:
            continue
        blocks, pairs, levels = shared
        plans, again = {}, 0
        # the big ones first: they are the hard ones
        todo = sorted(dungeons, key=lambda dungeon: -sum(len(p.blocks[n]) for n in blocks[dungeon]))
        for dungeon in exact:
            for _ in range(TRIES):
                plan = builds[dungeon].plan(rnd, p, dungeon, blocks[dungeon], pairs[dungeon], leads, doors)
                if plan:
                    plans[dungeon] = plan
                    todo.remove(dungeon)
                    break
                builds[dungeon].fails += 1
            if builds[dungeon].fails >= BUILD_TRIES:
                return None
        if any(dungeon in todo for dungeon in exact):
            continue
        while todo and again < TRIES * (1 if contained else 2):
            start = builds[todo[0]].cells if todo[0] in builds else None
            plan = _plan(rnd, p, todo[0], blocks[todo[0]], pairs[todo[0]], alone, levels[todo[0]], start)
            if plan and (not contained or not _newStairs(rnd, p, [plan], leads, alone) and doors([plan])):
                plan.deal = blocks[todo[0]], pairs[todo[0]], levels[todo[0]]
                plans[todo.pop(0)] = plan
                again = 0 if contained else again
            else:
                again += 1
            if not todo and not contained:
                todo = _newStairs(rnd, p, list(plans.values()), leads, alone)
                if not todo and not doors([plans[dungeon] for dungeon in dungeons]):
                    todo = [rnd.choice(dungeons)]
                again += 1
        if todo:
            continue
        plans = [plans[dungeon] for dungeon in dungeons]
        joints = [(joint, there) for plan in plans for joint, there in plan.across.items()]
        if sum(there == joint[::-1] for joint, there in joints) <= len(p.moves):
            return plans  # (else much is as in the game)
    return None


def again(rnd, plan, leads, doors):
    """Contained: another map of a dungeon with the rooms it has, or None"""
    blocks, pairs, levels = plan.deal
    alone = set()
    for _ in range(ROUNDS):
        other = _plan(rnd, plan.p, plan.number, blocks, pairs, alone, levels)
        if other and not _newStairs(rnd, plan.p, [other], leads, alone) and doors([other]):
            other.deal = plan.deal
            return other
    return None


def _sizes(rnd, least, most, total):
    """{dungeon: how many cells it would like}: any sizes from least to most that make the total"""
    dungeons = list(least)
    # (as far as the others leave it that)
    low = {dungeon: max(least[dungeon], total - sum(most[other] for other in dungeons if other != dungeon)) for dungeon in dungeons}
    high = {dungeon: min(most[dungeon], total - sum(least[other] for other in dungeons if other != dungeon)) for dungeon in dungeons}
    for _ in range(300):
        last = rnd.choice(dungeons)
        sizes = {dungeon: rnd.uniform(low[dungeon], high[dungeon]) for dungeon in dungeons if dungeon != last}
        sizes[last] = total - sum(sizes.values())
        if low[last] <= sizes[last] <= high[last]:
            return sizes
    left = (total - sum(low.values())) / max(1, sum(high.values()) - sum(low.values()))
    return {dungeon: low[dungeon] + left * (high[dungeon] - low[dungeon]) for dungeon in dungeons}


def _floorSizes(rnd, least, floors, total):
    """Like _sizes, with floors: one or two dungeons are bigger than a floor, the others share the rest"""
    big = rnd.sample(list(least), rnd.choice((1, 1, 2)) if len(least) > 3 else 1)
    sizes, left = {}, total
    for dungeon in big:
        rest = sum(count for other, count in least.items() if other != dungeon and other not in sizes)
        most = min(FLOOR_ROOMS * floors, left - rest * 1.15)
        sizes[dungeon] = rnd.uniform(min(CELLS, most), most)
        left -= sizes[dungeon]
    small = {dungeon: count for dungeon, count in least.items() if dungeon not in sizes}
    return {**_sizes(rnd, small, dict.fromkeys(small, CELLS), left), **sizes} if small else sizes


class _Share:
    """Decides which parts go in which dungeon. full: the most cells per floor. floors: the most per dungeon. built: {a dungeon that has all its parts: how
    many passages have space there}. sizes: {dungeon: how many cells it should have}"""
    def __init__(self, rnd, p, leads, most, full, alone, floors=1, built={}, sizes={}):
        self.rnd, self.p, self.most, self.floors = rnd, p, most, floors
        self.scarce_doors = p.scarceDoors(alone)
        self.free = {part: sum(leads.free_in.get(room, 0) for room in rooms) for part, rooms in p.rooms.items()}
        self.others = leads.others + SPARE
        self.scarce = {dungeon: set() for dungeon in p.dungeons}  # (parts of scarce_doors)
        self.alike = sum(one[2] == other[2] for _, one, other in p.stairs)  # pairs of stairs with both ends down, or up
        self.each_key = "dungeon_keys" in leads.stay
        self.now = {part: dungeon for part, dungeon in p.fixed.items()}
        # By dungeon: {(side, kind of place): doorways}, stairs down, stairs up, checks, key blocks, cells
        self.openings = {dungeon: {} for dungeon in p.dungeons}
        self.down, self.up, self.checks, self.locks, self.size = (dict.fromkeys(p.dungeons, 0) for _ in range(5))
        for part, dungeon in self.now.items():
            self.put(part, dungeon, 1)
        least = {dungeon: max(SMALLEST if floors == 1 else TINY, self.size[dungeon]) for dungeon in p.dungeons}
        self.space = dict(built)
        self.open = [dungeon for dungeon in p.dungeons if dungeon not in built]
        if floors == 1:
            own = {dungeon: max(self.size[dungeon], sizes.get(dungeon, 0)) for dungeon in p.dungeons if dungeon in built or dungeon in sizes}
            self.like = _sizes(rnd, {**least, **own}, {**dict.fromkeys(p.dungeons, full), **own}, sum(p.cells.values()))
        else:
            self.like = _floorSizes(rnd, least, floors, sum(p.cells.values()))
        self.full = {dungeon: full if self.like[dungeon] <= full else FLOOR_ROOMS * floors for dungeon in p.dungeons}

    def put(self, part, dungeon, count):
        """The part is there now (count -1: not any more)"""
        p, openings = self.p, self.openings[dungeon]
        for door, some in p.openings[part].items():
            openings[door] = openings.get(door, 0) + count * some
        for n in p.ends_in[part]:
            (self.down if p.ends[n][2] == DOWN else self.up)[dungeon] += count
        if part in self.scarce_doors:
            (self.scarce[dungeon].add if count > 0 else self.scarce[dungeon].discard)(part)
        self.checks[dungeon] += count * self.free[part]
        self.locks[dungeon] += count * p.key_blocks[part]
        self.size[dungeon] += count * p.cells[part]

    def worth(self, dungeon):
        """How many of its doorways could join, less what can't stay so"""
        openings, joints = self.openings[dungeon], 0
        for (side, at), count in openings.items():
            if side in "ES" and count:
                joints += min(count, openings.get((OPPOSITE[side], at), 0))
        for part in self.scarce[dungeon]:
            joints -= 4 * sum(not any(openings.get(door, 0) > own for door, own in doors) for doors in self.scarce_doors[part])
        locks = self.locks[dungeon]
        return (joints - 6 * max(0, locks - self.most[dungeon]) - 4 * max(0, self.others + locks * self.each_key - self.checks[dungeon])
                - 2 * max(0, abs(self.size[dungeon] - self.like[dungeon]) - 1) - 6 * max(0, self.size[dungeon] - self.full[dungeon]))

    def stairsWorth(self):
        """A penalty for stairs that can't be paired up inside their dungeons"""
        if not self.p.contained:
            return 0
        down, up = self.down, self.up
        odd = sum((down[dungeon] + up[dungeon]) % 2 for dungeon in down)
        apart = sum(abs(down[dungeon] - up[dungeon]) // 2 for dungeon in down)
        both = sum(down[dungeon] % 2 and up[dungeon] % 2 for dungeon in down)
        return -6 * odd - 6 * max(0, apart - self.alike) - 6 * max(0, both - (len(self.p.stairs) - self.alike))

    def best(self):
        """({dungeon: its blocks}, {dungeon: its pairs of stairs, by number}, {dungeon: its floors}), or None"""
        p, rnd = self.p, self.rnd
        loose = [part for part in p.parts if part not in self.now and p.rooms[part]]
        rnd.shuffle(loose)
        for part in sorted(loose, key=lambda part: -(p.cells[part] // 3)):
            wants = [max(0.0, self.like[dungeon] - self.size[dungeon]) * (self.size[dungeon] + p.cells[part] <= self.like[dungeon] + 2) for dungeon in self.open]
            dungeon = rnd.choices(self.open, wants)[0] if sum(wants) else max(self.open, key=lambda dungeon: self.like[dungeon] - self.size[dungeon])
            self.now[part] = dungeon
            self.put(part, dungeon, 1)
        worth, stairs = {dungeon: self.worth(dungeon) for dungeon in p.dungeons}, self.stairsWorth()
        for n in range(SWAPS * len(p.dungeons) if loose and self.open else 0):
            one = rnd.choice(loose)
            other = rnd.choice(loose) if n % 8 else None  # (now and then just one goes)
            first = self.now[one]
            second = self.now[other] if other is not None else rnd.choice(self.open)
            if first == second or other is not None and abs(p.cells[one] - p.cells[other]) > 2:
                continue
            self.put(one, first, -1)
            self.put(one, second, 1)
            if other is not None:
                self.put(other, second, -1)
                self.put(other, first, 1)
            now = self.worth(first), self.worth(second)
            stairs_now = self.stairsWorth() if p.ends_in[one] or other is not None and p.ends_in[other] else stairs
            if sum(now) + stairs_now >= worth[first] + worth[second] + stairs:
                stairs = stairs_now
                worth[first], worth[second] = now
                self.now[one] = second
                if other is not None:
                    self.now[other] = first
                continue
            self.put(one, second, -1)
            self.put(one, first, 1)
            if other is not None:
                self.put(other, first, -1)
                self.put(other, second, 1)
        blocks = {dungeon: [n for part in p.parts if self.now.get(part) == dungeon for n in p.parts[part] if n not in p.dealt] for dungeon in p.dungeons}
        rooms = {dungeon: sum(len(p.blocks[n]) for n in numbers) for dungeon, numbers in blocks.items()}
        if any(self.locks[dungeon] > self.most[dungeon] for dungeon in p.dungeons):
            return None
        levels = {}
        for dungeon in p.dungeons:
            size = self.size[dungeon]  # (with its passages)
            levels[dungeon] = 1 if self.full[dungeon] <= CELLS else -int(-size // FLOOR_ROOMS)
            if self.floors > 1 and levels[dungeon] == 1 and size >= ENOUGH and rnd.random() < SECOND_FLOOR:
                levels[dungeon] = 2
        if any(count > CELLS * levels[dungeon] or levels[dungeon] > self.floors for dungeon, count in rooms.items()):
            return None
        if not p.contained:
            return blocks, dict.fromkeys(p.dungeons, ()), levels
        pairs = self.pairs({**{dungeon: (CELLS * levels[dungeon] - count) // 2 for dungeon, count in rooms.items()}, **self.space})
        return pairs and (blocks, pairs, levels)

    def pairs(self, room):
        """{dungeon: [numbers of its stair pairs]}. room: {dungeon: how many passages have space}"""
        p, rnd, dungeons = self.p, self.rnd, self.p.dungeons
        left = {kinds: [] for kinds in ((DOWN, UP), (DOWN, DOWN), (UP, UP))}
        for n, (_, one, other) in enumerate(p.stairs):
            left[(DOWN, UP) if one[2] != other[2] else (one[2], one[2])].append(n)
        if any((self.down[dungeon] + self.up[dungeon]) % 2 for dungeon in dungeons):
            return None
        # Pairs with both ends up: at least the surplus of up ends, at most all of them
        up = {dungeon: max(0, (self.up[dungeon] - self.down[dungeon]) // 2) for dungeon in dungeons}
        more = len(left[UP, UP]) - sum(up.values())
        while more > 0:
            can = [dungeon for dungeon in dungeons if up[dungeon] < self.up[dungeon] // 2 and up[dungeon] < self.up[dungeon] - up[dungeon]]
            can = [dungeon for dungeon in can if self.up[dungeon] - 2 * up[dungeon] >= 2 and self.down[dungeon] - (self.up[dungeon] - 2 * up[dungeon]) >= 0]
            if not can:
                return None
            up[rnd.choice(can)] += 1
            more -= 1
        if more < 0:
            return None
        pairs, room = {dungeon: [] for dungeon in dungeons}, dict(room)
        for kinds, numbers in left.items():
            count = {dungeon: up[dungeon] if kinds == (UP, UP) else self.up[dungeon] - 2 * up[dungeon] if kinds == (DOWN, UP)
                     else (self.down[dungeon] - self.up[dungeon]) // 2 + up[dungeon] for dungeon in dungeons}
            assert sum(count.values()) == len(numbers)
            rnd.shuffle(numbers)
            for n in sorted(numbers, key=lambda n: p.stairs[n][0] is None):  # (those with a passage first: where there is the most room)
                can = [dungeon for dungeon in dungeons if count[dungeon]]
                if p.stairs[n][0]:
                    can = [dungeon for dungeon in can if room[dungeon] > 0]
                    if not can:
                        return None
                    can = [dungeon for dungeon in can if room[dungeon] >= min(6, max(room[dungeon] for dungeon in can))]
                dungeon = rnd.choice(can)
                count[dungeon] -= 1
                room[dungeon] -= p.stairs[n][0] is not None
                pairs[dungeon].append(n)
        return pairs


def _plan(rnd, p, dungeon, blocks, pairs, alone, floors=1, start=None):
    """The dungeon with these blocks and stairs, or None: they don't fit. start: some rooms that have their place, {(x, y): room}"""
    tunnels, best = sum(p.stairs[n][0] is not None for n in pairs), None
    by_stairs = {n for n in blocks if p.by_stairs[n] and n not in alone}
    for _ in range(MAPS):
        grown = _grow(rnd, p, blocks, tunnels, by_stairs, floors, start)
        if grown and (best is None or grown[1] > best[1]):
            best = grown
    if best is None:
        return None
    plan = Plan(p, dungeon, best[0])
    if p.contained:
        _dealStairs(rnd, p, plan, blocks, pairs, floors)
    else:
        rooms = set(plan.rooms)
        plan.stairs = [(n, one, other) for n, (_, one, other) in enumerate(p.stairs) if one[1] in rooms]
    return plan


def _grow(rnd, p, blocks, tunnels, by_stairs, floors=1, start=None):
    """Lays out these blocks and leaves space for the passages: ({(x, y): room}, score), or None if they don't fit.
    by_stairs: blocks that may sit on their own"""
    cells, left = {}, set(blocks)
    need = {}    # {an empty cell beside a doorway: {side of it: the doorway's kind of place}}
    fits = {}    # {(side, kind of place): the rooms with such a doorway: [(block, where the room is in it)]}
    for n in blocks:
        for room, place in p.blocks[n].items():
            for door in p.doors[room].items():
                fits.setdefault(door, []).append((n, *place))
    rare = {door: 1 + 4 / len(rooms) for door, rooms in fits.items()}  # (a doorway that few others fit had better join)
    found = {}   # the places where a block can go on: {(block, x, y): (how good that is, its cells there)}
    at_cell, of_block = {}, {}  # {a cell, a block: those with it}

    def look(n, x, y):
        """Try the block here: (its cells, doorways joined, new walls, doorways still open), or None"""
        here, joined, walls, open_ = [], 0, 0, 0
        floor = y // 8
        for room, (dx, dy) in p.blocks[n].items():
            cell = x + dx, y + dy
            if cell in cells or cell == LAST or not (0 <= cell[0] < 8 and cell[1] // 8 == floor and 0 <= floor < floors):
                return None
            here.append((cell, room))
        for cell, room in here:
            doors, beside = p.doors[room], need.get(cell, {})
            for side, at in beside.items():
                if doors.get(side) == at:
                    joined += rare[side, at]
                else:
                    walls += 1 + (side in doors)
            for side in doors:
                if side not in beside:
                    other = _next(cell, side)
                    shut = other is None or other in cells
                    walls += shut
                    open_ += not shut
        return here, joined, walls, open_

    def see(key):
        place = look(*key)
        if place is None:
            found.pop(key, None)
            return
        n = key[0]
        if key not in found:
            of_block.setdefault(n, []).append(key)
            for cell, _ in place[0]:
                at_cell.setdefault(cell, []).append(key)
        found[key] = 3 * place[1] - 2 * place[2] + min(3, place[3]) + len(place[0]) / 2 + 3 * (n not in by_stairs), place[0]

    def put(n, here):
        left.discard(n)
        for key in of_block.pop(n, ()):
            found.pop(key, None)
        again = set()
        for cell, _ in here:
            for key in at_cell.pop(cell, ()):
                found.pop(key, None)
        cells.update(here)
        for cell, _ in here:
            need.pop(cell, None)
        for (x, y), room in here:
            for side, (dx, dy) in STEPS.items():
                cell = _next((x, y), side)
                if cell is None or cell in cells:
                    continue
                again.update(at_cell.get(cell, ()))
                if side in p.doors[room]:
                    door = OPPOSITE[side], p.doors[room][side]
                    need.setdefault(cell, {})[door[0]] = door[1]
                    again.update((n, cell[0] - dx, cell[1] - dy) for n, dx, dy in fits.get(door, ()))
        for key in sorted(again):
            if key[0] in left:
                see(key)

    def alone(n, most=8, on=None):
        """The best of some places on the map (on this floor) for the block"""
        best = None
        places = p.places[n]
        if floors > 1 and not any(room in p.entrances for room in p.blocks[n]):
            places = [(x, y + 8 * floor) for floor in (range(floors) if on is None else (on,)) for x, y in places]
        for x, y in rnd.sample(places, min(most, len(places))):
            place = look(n, x, y)
            if place and room_left(place[0]):
                good = 3 * place[1] - 2 * place[2] + rnd.random()
                if best is None or good > best[0]:
                    best = good, n, place[0]
        return best

    def room_left(here):
        """Is there still room for the passages?"""
        if len(cells) + len(here) + 2 * tunnels < 40 * floors:
            return True
        taken = {cell for cell, _ in here}
        return len(_rows(taken.union(cells), floors)) >= tunnels

    for n, x, y in _anchors(p, start or {}):
        put(n, look(n, x, y)[0])
    big = sorted([n for n in blocks if n in left], key=lambda n: (not any(room in p.entrances for room in p.blocks[n]), -len(p.blocks[n])))
    for n in [n for at, n in enumerate(big) if at == 0 and not start or len(p.blocks[n]) >= BIG]:
        best = alone(n)
        if best is None:
            return None
        put(n, best[2])
    # each floor has a room to go on from
    for floor in range(1, floors):
        if not any(y // 8 == floor for _, y in cells):
            for n in rnd.sample(sorted(by_stairs & left), len(by_stairs & left)):
                best = alone(n, on=floor)
                if best:
                    put(n, best[2])
                    break
    # then what few doorways can lead to, each beside one
    for n in sorted((n for n in blocks if n not in by_stairs), key=lambda n: (_partners(p, n, fits), rnd.random())):
        if n not in left:
            continue
        if _partners(p, n, fits) > FEW:
            break
        if of_block.get(n):
            best = max((found[key] for key in of_block[n] if key in found), key=lambda entry: entry[0], default=None)
            if best and room_left(best[1]):
                put(n, best[1])
                continue
        beside = [m for room in p.blocks[n] for side, at in p.doors[room].items() for m, *_ in fits.get((OPPOSITE[side], at), ()) if m in left and m != n]
        for m in rnd.sample(beside, len(beside)):
            best = alone(m)
            if best:
                put(m, best[2])
                best = max((found[key] for key in of_block.get(n, ()) if key in found), key=lambda entry: entry[0], default=None)
                if best and room_left(best[1]):
                    put(n, best[1])
                break
    while left:
        best, stray = None, rnd.random() < STRAY
        if found and not stray:
            best = max(((good + 3 * rnd.random(), key[0], here) for key, (good, here) in found.items()), key=lambda entry: entry[0])
            if not room_left(best[2]):
                best = None
                for good, n, here in sorted(((good + 3 * rnd.random(), key[0], here) for key, (good, here) in found.items()), key=lambda entry: -entry[0]):
                    if room_left(here):
                        best = good, n, here
                        break
        if best is None:
            # stuck: one that stairs can lead to goes to free cells
            for n in sorted((n for n in left if n in by_stairs), key=lambda n: (-len(p.blocks[n]), rnd.random())):
                best = alone(n, CELLS * floors)
                if best:
                    break
            if best is None:
                if stray and found:
                    continue
                return None
        put(best[1], best[2])
    if len(_rows(cells, floors)) < tunnels or floorsOf(cells) < floors:
        return None
    # the groups of rooms that doorways join: stairs have to lead to each
    groups = _groups(p, cells)
    if set(groups.values()) - {group for n, group in groups.items() if n in by_stairs}:
        return None
    return cells, sum(1 for _ in _joints(p, cells)) - 2 * len(set(groups.values()))


def _anchors(p, cells):
    """[(block, x, y)] of a map: where the first room of each block is"""
    return [(p.block[room], x, y) for (x, y), room in sorted(cells.items()) if p.blocks[p.block[room]][room] == (0, 0)]


def _partners(p, n, fits):
    """How many doorways could lead to the block (fits: see _grow)"""
    return sum(m != n for room in p.blocks[n] for side, at in p.doors[room].items() for m, *_ in fits.get((OPPOSITE[side], at), ()))


def _joints(p, cells):
    """The doorways that join on this map: (room, side, the room there). Not two that both only lead in (a drawn room can have such): walls, then"""
    only_in = lambda room, side: (room, p.behind[room, side]) in doorrando.OWN_ONLY_IN
    for (x, y), room in cells.items():
        for side, at in p.doors[room].items():
            if side in "ES":
                other = cells.get(_next((x, y), side))
                if other is not None and p.doors[other].get(OPPOSITE[side]) == at and not (only_in(room, side) and only_in(other, OPPOSITE[side])):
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


def _rows(cells, floors):
    """Free cells side by side, for passages"""
    pairs = []
    for y in range(8 * floors):
        x = 0
        while x < 7:
            if (x, y) in cells or (x + 1, y) in cells or (x + 1, y) == LAST:
                x += 1
                continue
            pairs.append((x, y))
            x += 2
    return pairs


def _dealStairs(rnd, p, plan, blocks, pairs, floors):
    """Contained: gives this dungeon's stairs their partners and puts the passages on its map"""
    rooms, best = set(plan.rooms), None
    numbers = [n for n, end in enumerate(p.ends) if end[1] in rooms]
    groups = _groups(p, plan.cells)
    for _ in range(DEALS if pairs else 0):  # (the one that leads to the most groups of rooms)
        ends = {DOWN: [], UP: []}
        for n in rnd.sample(numbers, len(numbers)):
            ends[p.ends[n][2]].append(p.ends[n])
        flat = [(n, *(ends[end[2]].pop() for end in p.stairs[n][1:])) for n in pairs]
        group = dict(groups)
        for _, one, other in flat:
            one, two = group[p.block[one[1]]], group[p.block[other[1]]]
            if one != two:
                group = {n: one if first == two else first for n, first in group.items()}
        count = len(set(group.values()))
        if best is None or count < best[0]:
            best = count, flat
    plan.stairs = best[1] if best else []
    places = _rows(plan.cells, floors)
    rnd.shuffle(places)
    for n in pairs:
        passage = p.stairs[n][0]
        if passage:
            x, y = places.pop()
            plan.cells.update({(x, y): passage[0], (x + 1, y): passage[1]})
    plan.settle()


def _lonely(p, plan):
    """The blocks with doorways that all are walls here"""
    joined = {p.block[room] for room, _ in plan.across}
    return [n for n in dict.fromkeys(p.block[room] for room in plan.cells.values()) if n not in joined and any(p.doors[room] for room in p.blocks[n])]


def _newStairs(rnd, p, plans, leads, alone):
    """Adds new stairs (Plan.new) until every room can be reached, sometimes one pair more.
    Returns the dungeons it could not solve (empty: done). alone: see pick"""
    for plan in plans:
        plan.new = []
    now = {room: plan for plan in plans for room in plan.rooms}
    spots = [spot for room in now for spot in p.spots.get(room, ())]

    def without(pair):
        return [spot for spot in spots if spot[0] not in used and (pair is None or spot[0] != pair)]

    used = set()

    def ends(inside):
        """Some pairs of free spots: one that is inside, the other not"""
        free = without(None)
        starts, others = [spot for spot in free if spot in inside], [spot for spot in free if spot not in inside]
        pairs = []
        for spot in rnd.sample(others, min(6, len(others))):
            can = [other for other in starts if other[0] != spot[0]]
            if can:
                pairs.append((rnd.choice(can), spot))
        return pairs

    missing, inside, apart = leads.look(plans)
    while missing or apart:
        best = None
        for pair in ends(inside if missing else apart[0]):
            new = now[pair[0][0]].new
            new.append(pair)
            found = leads.look(plans)
            new.pop()
            if best is None or (len(found[0]), len(found[2])) < best[0]:
                best = (len(found[0]), len(found[2])), pair, found
        if best is None or best[0] >= (len(missing), len(apart)):
            lonely = {n for plan in plans for n in _lonely(p, plan)}
            alone.update(p.block[room] for room in missing if p.block.get(room) in lonely)
            return list({now[room].number: None for room in missing or (spot[0] for spots in apart for spot in sorted(spots))} or [plan.number for plan in plans])
        now[best[1][0][0]].new.append(best[1])
        used.update(end[0] for end in best[1])
        missing, inside, apart = best[2]
    for plan in plans:
        if rnd.random() < MORE_STAIRS:
            free = [spot for spot in without(None) if now[spot[0]] is plan]
            if len(free) > 1:
                one = rnd.choice(free)
                others = [spot for spot in without(one[0]) if p.block.get(spot[0]) != p.block.get(one[0])]
                if others:
                    plan.new.append((one, rnd.choice(others)))
                    used.update(end[0] for end in plan.new[-1])
    for plan in plans:
        plan.new = [pair if rnd.random() < 0.5 else pair[::-1] for pair in plan.new]
    return []
