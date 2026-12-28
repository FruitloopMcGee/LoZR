"""Crossed doors: the dungeons of doorrando.CROSSED swap rooms. Which doorway leads where, and a map of 8x8 rooms for each dungeon on which
the doorways that join are next to each other (the game goes from room to room on it): a room is in the dungeon whose map it is on.

A dungeon's rooms come in blocks (logic/doors*.py BLOCKS: the rooms of a hall, a ledge or a walkway that goes on in the next room; any
other room is one of its own), and the blocks in parts: what a switch joins stays in one dungeon (TOGETHER). The entrance and the boss
stay in their own (ENTRANCE, BOSS). picks puts block after block on the maps, always where the fewest fit, until every doorway of MOVES
has its other half beside it.

Contained: each entrance is a dungeon of its own, no way leads from one into another. The stairs (STAIRS) are dealt anew for that: each end
gets another one in the same dungeon as its other end. Stairs that go down lead to ones that go up, or to the top of a ladder in a
side-view passage, stairs that go up to the bottom of one. A passage is in the dungeon of its ends (two cells beside each other).
Else the stairs are as in the game, and can lead into another dungeon.

logic/crossed.py: the logic of it.
"""

import doorrando

STEPS = {"E": (1, 0), "W": (-1, 0), "S": (0, 1), "N": (0, -1)}
OPPOSITE = {"E": "W", "W": "E", "S": "N", "N": "S"}
NODES = 40            # blocks tried before it starts again: a try that works takes few
DEALS = 12            # how often the stairs are dealt on the same maps


class Pieces:
    """The blocks, parts and doorways of these dungeons, once for all seeds"""
    def __init__(self, dungeons, contained):
        self.dungeons, self.contained = dungeons, contained
        modules = {dungeon: doorrando.DUNGEONS[dungeon] for dungeon in dungeons}
        self.moves = doorrando.linked(dungeons)
        self.home, cells = {}, {}  # {room: the dungeon it is from, its place on the game's map}
        for dungeon, module in modules.items():
            for n, low in enumerate(module.LAYOUT.split()):
                if low != "..":
                    room = module.DOORWAYS[0][0] & 0xF00 | int(low, 16)
                    self.home[room], cells[room] = dungeon, (n % 8, n // 8)
        self.doors = {room: {} for room in cells}  # {room: {side: the kind of place its doorway of MOVES has there}}
        self.numbers = {}  # {(room, side): the doorway's number in moves}
        ways = {doorway[:2]: doorway[2:5] for dungeon in dungeons for doorway in doorrando.DOORWAYS[dungeon]}
        for n, move in enumerate(self.moves):
            way, first, second = ways[move]
            assert first == second, "%03X|%03X: not at the same place in both" % move
            for room, side in zip(move, "EW" if way == "h" else "SN"):
                assert side not in self.doors[room]
                self.doors[room][side] = first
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
        self.open = [any(self.doors[room] for room in block) for block in self.blocks]
        self.part = list(range(len(blocks)))  # each block's part
        self.stairs = doorrando.stairways(dungeons)
        passages = [(passage, one[1]) for passage, one, _ in self.stairs if passage]
        # (stairs as in the game: a passage is in the dungeon of its left end)
        for rooms in [rooms for module in modules.values() for rooms in module.TOGETHER] + ([] if contained else [(passage[0], room) for passage, room in passages]):
            parts = {self.part[self.block[room]] for room in rooms}
            self.part = [min(parts) if part in parts else part for part in self.part]
        self.parts = {part: [n for n in range(len(blocks)) if self.part[n] == part] for part in dict.fromkeys(self.part)}
        self.dealt = {self.block[passage[0]] for passage, _ in passages} if contained else set()  # the blocks that _Picker.deal puts there
        self.ends = [end for _, *two in self.stairs for end in two]
        self.end_at = {end[1]: n for n, end in enumerate(self.ends)}  # {room: the number of its stairs}
        # (a cell for each end: half a passage. Stairs without one: "spare" cells)
        self.size = {part: sum(len(self.blocks[n]) + sum(room in self.end_at for room in self.blocks[n]) * contained for n in numbers if n not in self.dealt)
                     for part, numbers in self.parts.items()}
        self.spare = 2 * sum(passage is None for passage, _, _ in self.stairs) if contained else 0
        self.fixed = {}  # {part: the dungeon it has to be in}
        for dungeon, module in modules.items():
            for room in (module.ENTRANCE, module.BOSS):
                assert self.fixed.setdefault(self.part[self.block[room]], dungeon) == dungeon
        self.entrances = {module.ENTRANCE: dungeon for dungeon, module in modules.items()}
        self.fits = {}  # {(side, kind of place): the rooms with such a doorway}
        for room, doors in self.doors.items():
            for door in doors.items():
                self.fits.setdefault(door, []).append(room)


_PIECES = {}


def pieces(dungeons, contained):
    if (dungeons, contained) not in _PIECES:
        _PIECES[dungeons, contained] = Pieces(dungeons, contained)
    return _PIECES[dungeons, contained]


class _Picker:
    def __init__(self, rnd, dungeons, contained):
        self.rnd, self.p, self.dungeons = rnd, pieces(dungeons, contained), dungeons
        self.now = dict(self.p.fixed)                      # {part: its dungeon}
        self.left = set(range(len(self.p.blocks))) - self.p.dealt  # the blocks that have no place yet
        self.cells = {dungeon: {} for dungeon in dungeons}  # the maps: {(x, y): room}
        self.need = {dungeon: {} for dungeon in dungeons}  # {an empty cell beside a doorway: {side of it: the doorway's kind of place}}
        self.size = {dungeon: sum(self.p.size[part] for part, now in self.now.items() if now == dungeon) for dungeon in dungeons}
        # each seed has sizes of its own: how many rooms each dungeon would like
        self.like, left, room = dict(self.size), sum(self.p.size.values()) - sum(self.size.values()), list(dungeons)
        while left > 0.5 and room:
            shares = {dungeon: rnd.expovariate(1) for dungeon in room}
            for dungeon in room:
                self.like[dungeon] += left * shares[dungeon] / sum(shares.values())
            left = sum(max(0, self.like[dungeon] - 64) for dungeon in dungeons)
            self.like = {dungeon: min(64, like) for dungeon, like in self.like.items()}
            room = [dungeon for dungeon in room if self.like[dungeon] < 64]
        self.nodes = 0

    def _fits(self, dungeon, n, x, y):
        """The block with its first room there. Its rooms' cells, or None"""
        taken, cells = self.cells[dungeon], {}
        for room, (dx, dy) in self.p.blocks[n].items():
            cell = (x + dx, y + dy)
            if not (0 <= cell[0] < 8 and 0 <= cell[1] < 8) or cell in taken:
                return None
            cells[cell] = room
        for (cx, cy), room in cells.items():
            if room in self.p.entrances and (self.p.entrances[room] != dungeon or cy != 7):
                return None
            doors, need = self.p.doors[room], self.need[dungeon].get((cx, cy), {})
            for side, at in need.items():
                if doors.get(side) != at:
                    return None
            for side in doors:
                if side not in need:
                    other = (cx + STEPS[side][0], cy + STEPS[side][1])
                    if not (0 <= other[0] < 8 and 0 <= other[1] < 8) or other in taken:
                        return None  # (a room beside it that has no doorway to here)
        if len(cells) > 1:  # (two rooms of it side by side: a doorway of MOVES between them needs both halves)
            for (cx, cy), room in cells.items():
                for side in "ES":
                    other = cells.get((cx + STEPS[side][0], cy + STEPS[side][1]))
                    if other is not None and self.p.doors[room].get(side) != self.p.doors[other].get(OPPOSITE[side]):
                        return None
        return cells

    def _put(self, dungeon, n, cells):
        """What _take needs to undo it"""
        part, before = self.p.part[n], self.need[dungeon]
        new = part not in self.now
        if new:
            self.now[part] = dungeon
            self.size[dungeon] += self.p.size[part]
        self.left.discard(n)
        self.cells[dungeon].update(cells)
        need = {cell: sides for cell, sides in before.items() if cell not in cells}
        for (x, y), room in cells.items():
            for side, at in self.p.doors[room].items():
                cell = (x + STEPS[side][0], y + STEPS[side][1])
                if cell not in self.cells[dungeon]:
                    need[cell] = {**need.get(cell, {}), OPPOSITE[side]: at}
        self.need[dungeon] = need
        return before, new

    def _take(self, dungeon, n, cells, before, new):
        part = self.p.part[n]
        self.need[dungeon] = before
        for cell in cells:
            del self.cells[dungeon][cell]
        self.left.add(n)
        if new:
            del self.now[part]
            self.size[dungeon] -= self.p.size[part]

    def _may(self, dungeon, n):
        part = self.p.part[n]
        return self.now.get(part, dungeon) == dungeon and (part in self.now or self.size[dungeon] + self.p.size[part] <= 64 + self.p.spare)

    def _choices(self, dungeon, cell):
        """The blocks that can go on with the doorways beside this cell: [(block, its cells)]"""
        side, at = next(iter(self.need[dungeon][cell].items()))
        found = []
        for room in self.p.fits.get((side, at), ()):
            n = self.p.block[room]
            if n in self.left and self._may(dungeon, n):
                dx, dy = self.p.blocks[n][room]
                cells = self._fits(dungeon, n, cell[0] - dx, cell[1] - dy)
                if cells:
                    found.append((n, cells))
        return found

    def _wish(self, dungeon, n):
        """How soon to try it: bigger ones sooner in the dungeon that would like more rooms, and a lot of chance"""
        part, room = self.p.part[n], self.like[dungeon] - self.size[dungeon]
        more = 0 if part in self.now else self.p.size[part] + 2 * sum(len(self.p.doors[r]) for r in self.p.blocks[n])
        return self.rnd.random() * 20 + (more if room > 0 else -more)

    def _spots(self, dungeon, n, most):
        """Some of the places the block can have, in any order"""
        xs, ys = zip(*self.p.blocks[n].values())
        places, spots = [(x, y) for x in range(-min(xs), 8 - max(xs)) for y in range(-min(ys), 8 - max(ys))], []
        self.rnd.shuffle(places)
        for x, y in places:
            cells = self._fits(dungeon, n, x, y)
            if cells:
                spots.append(cells)
                if len(spots) == most:
                    break
        return spots

    def solve(self):
        """Puts the rest of the blocks on the maps. False: it can't be done"""
        self.nodes += 1
        if self.nodes > NODES:
            return False
        best = None
        for dungeon in self.dungeons:
            for cell in self.need[dungeon]:
                choices = self._choices(dungeon, cell)
                if best is None or len(choices) < len(best[1]):
                    best = (dungeon, choices)
                    if not choices:
                        return False
        if best is None:
            # every doorway has its other half: a block that stairs lead to, those without a doorway last
            if self.p.contained and not all(map(self._stairsToAll, self.dungeons)):
                return False
            todo = sorted(self.left, key=lambda n: (not self.p.open[n], -len(self.p.blocks[n]), n))
            if not todo:
                return True
            dungeon = self.now.get(self.p.part[todo[0]])
            if dungeon is None:  # (the one that lacks the most rooms)
                dungeon = max(self.dungeons, key=lambda number: self.like[number] - self.size[number] + self.rnd.uniform(-4, 4))
                if not self._may(dungeon, todo[0]):
                    return False
            best = (dungeon, [(todo[0], cells) for cells in self._spots(dungeon, todo[0], 4)])
        else:
            best = (best[0], sorted(best[1], key=lambda choice: -self._wish(best[0], choice[0])))
        dungeon, choices = best
        for n, cells in choices:
            undo = self._put(dungeon, n, cells)
            if self.solve():
                return True
            self._take(dungeon, n, cells, *undo)
            if self.nodes > NODES:
                break
        return False

    def _stairsToAll(self, dungeon):
        """Are there stairs in each group of rooms that doorways join, but for the entrance's?"""
        cells, seen = self.cells[dungeon], set()
        at = {room: cell for cell, room in cells.items()}
        for first in cells:
            if first in seen:
                continue
            group, todo = {self.p.block[cells[first]]}, [self.p.block[cells[first]]]
            while todo:
                for room in self.p.blocks[todo.pop()]:
                    seen.add(at[room])
                    for side in self.p.doors[room]:
                        other = self.p.block[cells[at[room][0] + STEPS[side][0], at[room][1] + STEPS[side][1]]]
                        if other not in group:
                            group.add(other)
                            todo.append(other)
            rooms = {room for n in group for room in self.p.blocks[n]}
            if not rooms & self.p.entrances.keys() and not rooms & self.p.end_at.keys():
                return False
        return True

    def deal(self):
        """The stairs: (the ends that p.stairs have now, two each, the maps with the passages), or None: they don't work out"""
        ends = {dungeon: {} for dungeon in self.dungeons}  # {dungeon: {DOWN or UP: the ends in it that are free}}
        for dungeon, cells in self.cells.items():
            for room in cells.values():
                if room in self.p.end_at:
                    n = self.p.end_at[room]
                    ends[dungeon].setdefault(self.p.ends[n][2], []).append(n)
            for numbers in ends[dungeon].values():
                self.rnd.shuffle(numbers)
        # which dungeon each pair of stairs is in: it has two ends of these kinds there, and a place for the passage
        ways, where, tries = list(enumerate(self.p.stairs)), {}, 0
        self.rnd.shuffle(ways)
        left = {(dungeon, kind): len(numbers) for dungeon, kinds in ends.items() for kind, numbers in kinds.items()}
        places = {dungeon: _pairs(self.rnd, cells) for dungeon, cells in self.cells.items()}
        room = {dungeon: len(pairs) for dungeon, pairs in places.items()}

        def put(at):
            nonlocal tries
            if at == len(ways):
                return True
            tries += 1
            n, (passage, one, other) = ways[at]
            for dungeon in self.rnd.sample(self.dungeons, len(self.dungeons)):
                first, second = (dungeon, one[2]), (dungeon, other[2])
                if left.get(first, 0) > (first == second) and left.get(second, 0) and (not passage or room[dungeon]) and tries < 200:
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

        if not put(0):
            return None
        flat, maps = [], {dungeon: dict(cells) for dungeon, cells in self.cells.items()}
        for n, (passage, one, other) in enumerate(self.p.stairs):
            flat += [ends[where[n]][kind].pop() for kind in (one[2], other[2])]
            if passage:
                x, y = places[where[n]].pop()
                maps[where[n]].update({(x, y): passage[0], (x + 1, y): passage[1]})
        return flat, maps


def _pairs(rnd, cells):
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
    rnd.shuffle(pairs)
    return pairs


def picks(rnd, dungeons, contained):
    """(links, layouts, stairs) for Doors, one after another"""
    for _ in range(5000):
        picker = _Picker(rnd, dungeons, contained)
        p = picker.p
        # the big ones have the fewest places: the entrances first
        for room, dungeon in p.entrances.items():
            spots = picker._spots(dungeon, p.block[room], 1)
            if not spots:
                break
            picker._put(dungeon, p.block[room], spots[0])
        else:
            if picker.solve():
                yield from _found(picker, dungeons)


def _found(picker, dungeons):
    """What picks gives for these maps"""
    p, flat = picker.p, [None] * len(picker.p.moves)
    for cells in picker.cells.values():
        for (x, y), room in cells.items():
            for side in "ES":
                if side in p.doors[room]:
                    flat[p.numbers[room, side]] = p.numbers[cells[x + STEPS[side][0], y + STEPS[side][1]], OPPOSITE[side]]
    if sum(n == link for n, link in enumerate(flat)) > len(flat) // 2:
        return  # (much is as in the game)
    links, at = {}, 0
    for dungeon in dungeons:
        count = len(doorrando.MOVES[dungeon])
        links[dungeon], at = flat[at:at + count], at + count
    for _ in range(DEALS if p.contained else 1):
        dealt = picker.deal() if p.contained else (list(range(len(p.ends))), picker.cells)
        if dealt is None:
            return
        numbers, maps = dealt
        stairs, at = {}, 0
        for dungeon in dungeons:
            count = 2 * len(doorrando.DUNGEONS[dungeon].STAIRS)
            stairs[dungeon], at = numbers[at:at + count], at + count
        yield links, {dungeon: [cells.get((n % 8, n // 8), 0) for n in range(64)] for dungeon, cells in maps.items()}, stairs

