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
DUNGEONS = {n: module for n, module in enumerate((logic.doors0, logic.doors1, logic.doors2, logic.doors3, logic.doors4, logic.doors5, logic.doors6, logic.doors7, logic.doors8))
            if module.DOORWAYS}
DOORWAYS = {n: module.DOORWAYS for n, module in DUNGEONS.items()}
KILL_ROOMS = {n: module.KILL_ROOMS for n, module in DUNGEONS.items()}
ORIGINAL_KILL_ROOMS = {n: module.ORIGINAL_KILL_ROOMS for n, module in DUNGEONS.items()}
OTHER_LOCKS = {n: module.OTHER_LOCKS for n, module in DUNGEONS.items()}
MAX_LOCKS = {n: module.MAX_LOCKS for n, module in DUNGEONS.items()}
ORIGINAL_LOCKS = {n: KEYRING_SIZE[n] for n in DUNGEONS}  # the small keys of the item pool


class Doors:
    def __init__(self, kinds, kill_rooms):
        self.kinds = kinds            # {dungeon: a kind for each of DOORWAYS}
        self.kill_rooms = kill_rooms  # {dungeon: [room]}

    @staticmethod
    def original():
        """The game's own doors"""
        return Doors({dungeon: [doorway[5] for doorway in doorways] for dungeon, doorways in DOORWAYS.items()},
                     {dungeon: list(ORIGINAL_KILL_ROOMS[dungeon]) for dungeon in DOORWAYS})

    def kind(self, dungeon, a, b):
        return next(kind for (first, second, *_), kind in zip(DOORWAYS[dungeon], self.kinds[dungeon]) if (first, second) == (a, b))

    def shut(self, dungeon, room, a, b):
        """Does this open doorway shut behind Link in the room, one of its two, until it is cleared?"""
        return room in self.kill_rooms[dungeon] and self.kind(dungeon, a, b) == OPEN

    def locks(self, dungeon):
        """How many small keys the dungeon takes"""
        return self.kinds[dungeon].count(KEY) + OTHER_LOCKS[dungeon]


def pick(rnd, settings, dungeons=tuple(range(9)), fits=lambda dungeon, doors: True):
    """fits: can these doors of the dungeon be used? (logic/doors.py keysFit)"""
    kinds, kill_rooms = {}, {}
    for dungeon in DOORWAYS:
        if dungeon not in dungeons:
            continue
        for _ in range(100):
            kinds[dungeon], kill_rooms[dungeon] = _pickDungeon(rnd, settings, dungeon)
            if fits(dungeon, Doors({dungeon: kinds[dungeon]}, {dungeon: kill_rooms[dungeon]})):
                break
    return Doors(kinds, kill_rooms)


def _pickDungeon(rnd, settings, dungeon):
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
    return picked, [room for room in rooms if any(room in doorway[:2] and kind == OPEN for doorway, kind in zip(doorways, picked))]
