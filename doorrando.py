"""Door rando: the rooms of a dungeon stay where they are, but which doorways are locked, bombable or open is random, and which rooms
shut their doors until every enemy in them is beaten.

WorldSetup.doors holds what a seed picked (Doors). logic/dungeon1.py builds the dungeon's logic from it, room by room, and
patches/doors.py puts it in the ROM (and reads it back, for the tracker). So far: Tail Cave.
"""

OPEN, KEY, BOMB = "open", "key", "bomb"
KINDS = (OPEN, KEY, BOMB)

# {dungeon: [(room, the room right of it or below it, "h" or "v", where the doorway starts in the first room's edge (it is 2 tiles
# wide: a row for "h", a column for "v"), and in the second's)]}. Open: as in the game, which can be a puzzle (0x103: the block pushed in 0x104)
DOORWAYS = {
    1: [
        (0x103, 0x104, "h", 2, 2),
        (0x104, 0x107, "v", 4, 4),
        (0x109, 0x10F, "v", 6, 6),
        (0x10A, 0x110, "v", 4, 4),
        (0x10C, 0x10D, "h", 3, 3),
        (0x10F, 0x110, "h", 3, 3),
        (0x10D, 0x112, "v", 4, 4),
        (0x112, 0x113, "h", 3, 3),
        (0x113, 0x114, "h", 3, 3),
        (0x113, 0x117, "v", 4, 4),
        (0x116, 0x117, "h", 3, 3),
        (0x115, 0x116, "h", 3, 3),
    ],
}
# The rooms that can shut: what the logic needs to beat their enemies (logic/requirements.py enemy_requirements)
KILL_ROOMS = {
    1: {
        0x103: ("SPIKED_BEETLE",), 0x109: ("HARDHAT_BEETLE",), 0x10A: ("THREE_OF_A_KIND",), 0x110: ("STALFOS_EVASIVE",),
        0x112: ("KEESE",), 0x114: ("STALFOS_EVASIVE", "KEESE"), 0x115: ("HIDING_ZOL",), 0x116: ("HARDHAT_BEETLE",),
    },
}
OTHER_LOCKS = {1: 1}     # small key locks that stay (Tail Cave's key block)
ORIGINAL_LOCKS = {1: 3}  # the small keys in the item pool are for
MAX_LOCKS = {1: 5}


class Doors:
    def __init__(self, kinds, kill_rooms):
        self.kinds = kinds            # {dungeon: a kind for each of DOORWAYS}
        self.kill_rooms = kill_rooms  # {dungeon: [room]}

    @staticmethod
    def original():
        """The game's own doors"""
        kinds = {1: [OPEN, KEY, OPEN, OPEN, BOMB, KEY] + [OPEN] * 6}
        return Doors(kinds, {1: [0x112, 0x115]})

    def kind(self, dungeon, a, b):
        return next(kind for (first, second, *_), kind in zip(DOORWAYS[dungeon], self.kinds[dungeon]) if (first, second) == (a, b))

    def shut(self, dungeon, room, a, b):
        """Does this open doorway shut behind Link in the room, one of its two, until it is cleared?"""
        return room in self.kill_rooms[dungeon] and self.kind(dungeon, a, b) == OPEN

    def locks(self, dungeon):
        """How many small keys the dungeon takes"""
        return self.kinds[dungeon].count(KEY) + OTHER_LOCKS[dungeon]


def pick(rnd, settings):
    kinds, kill_rooms = {}, {}
    for dungeon, doorways in DOORWAYS.items():
        # each dungeon has odds of its own: one can be full of locks, the next wide open
        odds = [1.0, rnd.uniform(0.1, 0.8), rnd.uniform(0.1, 0.6)]
        shut = rnd.uniform(0.2, 0.8)
        most = ORIGINAL_LOCKS[dungeon] if settings.keyrings else MAX_LOCKS[dungeon]  # (a key ring holds as many keys as the game has)
        picked = [rnd.choices(KINDS, odds)[0] for _ in doorways]
        locked = [n for n, kind in enumerate(picked) if kind == KEY]
        rnd.shuffle(locked)
        for n in locked[max(0, most - OTHER_LOCKS[dungeon]):]:
            picked[n] = OPEN
        kinds[dungeon] = picked
        rooms = [room for room in KILL_ROOMS[dungeon] if rnd.random() < shut]
        # (a room without an open doorway has none to shut)
        kill_rooms[dungeon] = [room for room in rooms if any(room in doorway[:2] and kind == OPEN for doorway, kind in zip(doorways, picked))]
    return Doors(kinds, kill_rooms)
