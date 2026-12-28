"""Door rando: the rooms of a dungeon stay where they are, but which doorways are locked, bombable or open is random, and which rooms
shut their doors until every enemy in them is beaten.

WorldSetup.doors holds what a seed picked (Doors). logic/doors*.py have each dungeon's doorways and its logic, and
patches/doors.py puts it in the ROM (and reads it back, for the tracker).
"""

import logic.doors0, logic.doors1, logic.doors2, logic.doors3, logic.doors4, logic.doors5, logic.doors6, logic.doors7, logic.doors8
from locations.items import KEYRING_SIZE
from logic.doorkinds import OPEN, KEY, KINDS

# Each dungeon's own file has these:
# DOORWAYS: [(room, the room right of it or below it, "h" or "v", where the doorway starts in the first room's edge (it is 2 tiles
#   wide: a row for "h", a column for "v"), and in the second's, what it is in the game)]. The seeds' ROMs hold a kind for each, in
#   this order. Open: as in the game, which can be a puzzle (0x103 in Tail Cave: the block pushed in 0x104)
# KILL_ROOMS: the rooms that can shut, ORIGINAL_KILL_ROOMS: those that do in the game
# OTHER_OPENINGS: doorways with another opening in the same side of a room, which stays (else it becomes wall with another door)
# FLOOR: {doorway: ((room, x, y, tile), ...)}: floor to stand on in front of it, once it is another door than in the game
# OTHER_LOCKS: how many small key locks no other door takes the place of (key blocks), MAX_LOCKS: the most locks, with them
# cut(c, options, r): the logic (logic/doors.py)
# MOVES, LAYOUT, BLOCKS, ENTRANCE: Crossed doors: the doorways that lead to other rooms, the game's map of the dungeon (its 8x8 rooms, their low
#   bytes) and the rooms that stay together on it. The rooms are put on a new map where the doorways that join are next to each other,
#   and the game does the rest
# ENTRANCE_COLORS: if its entrance room has colours of its own (patches/doors.py)
DUNGEONS = {n: module for n, module in enumerate((logic.doors0, logic.doors1, logic.doors2, logic.doors3, logic.doors4, logic.doors5, logic.doors6, logic.doors7, logic.doors8))
            if module.DOORWAYS}
DOORWAYS = {n: module.DOORWAYS for n, module in DUNGEONS.items()}
KILL_ROOMS = {n: module.KILL_ROOMS for n, module in DUNGEONS.items()}
ORIGINAL_KILL_ROOMS = {n: module.ORIGINAL_KILL_ROOMS for n, module in DUNGEONS.items()}
OTHER_LOCKS = {n: module.OTHER_LOCKS for n, module in DUNGEONS.items()}
MAX_LOCKS = {n: module.MAX_LOCKS for n, module in DUNGEONS.items()}
MOVES = {n: module.MOVES for n, module in DUNGEONS.items() if hasattr(module, "MOVES")}
ORIGINAL_LOCKS = {n: KEYRING_SIZE[n] for n in DUNGEONS}  # the small keys of the item pool


class Doors:
    def __init__(self, kinds, kill_rooms, links=None, layouts=None):
        self.kinds = kinds            # {dungeon: a kind for each of DOORWAYS (what its first room has there: see links)}
        self.kill_rooms = kill_rooms  # {dungeon: [room]}
        self.links = links or {}      # Crossed doors: {dungeon: [n]}: the first room of a doorway of MOVES leads to the second of MOVES[n]
        self.layouts = layouts or {}  # and {dungeon: its map (LAYOUT)}

    @staticmethod
    def original():
        """The game's own doors"""
        return Doors({dungeon: [doorway[5] for doorway in doorways] for dungeon, doorways in DOORWAYS.items()},
                     {dungeon: list(ORIGINAL_KILL_ROOMS[dungeon]) for dungeon in DOORWAYS})

    def kind(self, dungeon, a, b):
        return next(kind for (first, second, *_), kind in zip(DOORWAYS[dungeon], self.kinds[dungeon]) if (first, second) == (a, b))

    def moves(self, dungeon, a, b):
        """Does this doorway lead elsewhere?"""
        return dungeon in self.links and ((a, b) in MOVES[dungeon] or (b, a) in MOVES[dungeon])

    def joint(self, dungeon, room, other):
        """The doorway of DOORWAYS whose first room has this doorway of the room (to the other, in the game), or the one it leads to"""
        moves = MOVES.get(dungeon, ())
        if dungeon in self.links and (other, room) in moves:
            return moves[self.links[dungeon].index(moves.index((other, room)))]
        return (room, other) if any(doorway[:2] == (room, other) for doorway in DOORWAYS[dungeon]) else (other, room)

    def across(self, dungeon, room, other):
        """Where this doorway of the room (to the other, in the game) leads: (room, what is behind its doorway in the game)"""
        if not self.moves(dungeon, room, other):
            return other, room
        moves = MOVES[dungeon]
        if (room, other) in moves:
            return moves[self.links[dungeon][moves.index((room, other))]][::-1]
        return self.joint(dungeon, room, other)

    def kindAt(self, dungeon, room, a, b):
        """What this doorway of the room, one of the two, is"""
        return self.kind(dungeon, *self.joint(dungeon, room, b if room == a else a))

    def shut(self, dungeon, room, a, b):
        """Does this open doorway shut behind Link in the room, one of its two, until it is cleared?"""
        return room in self.kill_rooms[dungeon] and self.kindAt(dungeon, room, a, b) == OPEN

    def locks(self, dungeon):
        """How many small keys the dungeon takes"""
        return self.kinds[dungeon].count(KEY) + OTHER_LOCKS[dungeon]


def pick(rnd, settings, dungeons=tuple(range(9)), fits=lambda dungeon, doors: True):
    """fits: can these doors of the dungeon be used? (logic/doors.py keysFit)"""
    kinds, kill_rooms, links, layouts = {}, {}, {}, {}
    for dungeon in DOORWAYS:
        crossed = settings.crossdoors and dungeon in MOVES
        if dungeon not in dungeons or not (settings.doorrando or crossed):
            continue
        for _ in range(1000 if crossed else 100):
            if crossed:
                links[dungeon], layouts[dungeon] = _pickLinks(rnd, dungeon)
            if settings.doorrando:
                kinds[dungeon], kill_rooms[dungeon] = _pickDungeon(rnd, settings, dungeon, links)
            else:
                original = Doors.original()
                kinds[dungeon], kill_rooms[dungeon] = original.kinds[dungeon], original.kill_rooms[dungeon]
            if fits(dungeon, Doors({dungeon: kinds[dungeon]}, {dungeon: kill_rooms[dungeon]}, {dungeon: links[dungeon]} if crossed else None)):
                break
        else:
            assert not crossed, "no crossed doors for dungeon %d" % dungeon
    return Doors(kinds, kill_rooms, links, layouts)


def _pickLinks(rnd, dungeon):
    """Where the doorways of MOVES lead, and a map with room for it"""
    module, page = DUNGEONS[dungeon], DOORWAYS[dungeon][0][0] & 0xF00
    way = {doorway[:2]: doorway[2:5] for doorway in module.DOORWAYS}
    assert all(way[move][1] == way[move][2] for move in module.MOVES)
    cells = {page | int(low, 16): (n % 8, n // 8) for n, low in enumerate(module.LAYOUT.split()) if low != ".."}
    while True:
        links = list(range(len(module.MOVES)))
        for same in dict.fromkeys(way[move] for move in module.MOVES):  # (the same side and the same place in it)
            spots = [n for n, move in enumerate(module.MOVES) if way[move] == same]
            for n, link in zip(spots, rnd.sample(spots, len(spots))):
                links[n] = link
        layout = _layout(rnd, cells, module.ENTRANCE, module.BLOCKS, [(module.MOVES[n][0], module.MOVES[link][1], (1, 0) if way[module.MOVES[n]][0] == "h" else (0, 1)) for n, link in enumerate(links)])
        if layout and sum(n == link for n, link in enumerate(links)) <= len(links) // 3:  # (else much is as in the game)
            return links, layout


def _layout(rnd, cells, entrance, blocks, joints):
    """The 8x8 map (low bytes of the rooms, 0: none) with these rooms next to each other: joints: (room, room, the step to it). None: impossible"""
    part = {room: {room: (0, 0)} for room in cells}  # {room: the rooms it is joined to, and their places}: one dict for all of them

    def join(a, b, step):
        first, second = part[a], part[b]
        dx, dy = (first[a][n] + step[n] - second[b][n] for n in (0, 1))
        moved = {room: (x + dx, y + dy) for room, (x, y) in second.items()}
        if first is second:
            return dx == dy == 0
        if set(moved.values()) & set(first.values()):
            return False
        first.update(moved)
        for room in moved:
            part[room] = first
        return True

    for block in blocks:
        for room in block[1:]:
            assert join(block[0], room, tuple(cells[room][n] - cells[block[0]][n] for n in (0, 1)))
    if not all(join(*joint) for joint in joints):
        return None
    parts = sorted({id(rooms): rooms for rooms in part.values()}.values(), key=len, reverse=True)
    for _ in range(20):
        layout = {}
        for rooms in parts:
            spots = [(dx, dy) for dx in range(-8, 16) for dy in range(-8, 16) if all(0 <= x + dx < 8 and 0 <= y + dy < 8 and (x + dx, y + dy) not in layout for x, y in rooms.values())
                     and (entrance not in rooms or rooms[entrance][1] + dy == 7)]
            if not spots:
                break
            dx, dy = rnd.choice(spots)
            layout.update({(x + dx, y + dy): room & 0xFF for room, (x, y) in rooms.items()})
        else:
            return [layout.get((n % 8, n // 8), 0) for n in range(64)]
    return None


def _pickDungeon(rnd, settings, dungeon, links):
    doorways = DOORWAYS[dungeon]
    # each dungeon has odds of its own: one can be full of locks, the next wide open
    odds = [1.0, rnd.uniform(0.1, 0.8), rnd.uniform(0.1, 0.6)]
    shut = rnd.uniform(0.2, 0.8)
    most = min(MAX_LOCKS[dungeon], ORIGINAL_LOCKS[dungeon]) if settings.keyrings else MAX_LOCKS[dungeon]  # (a key ring holds as many keys as the game has)
    picked = [rnd.choices(KINDS, odds)[0] for _ in doorways]
    locked = [n for n, kind in enumerate(picked) if kind == KEY]
    rnd.shuffle(locked)
    for n in locked[max(0, most - OTHER_LOCKS[dungeon]):]:
        picked[n] = OPEN
    rooms = [room for room in KILL_ROOMS[dungeon] if rnd.random() < shut]
    # (a room without an open doorway has none to shut)
    doors = Doors({dungeon: picked}, {}, links)
    return picked, [room for room in rooms if any(room in doorway[:2] and doors.kindAt(dungeon, room, *doorway[:2]) == OPEN for doorway in doorways)]
