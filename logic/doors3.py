"""Door rando in Key Cavern (doorrando.py)."""
from logic.requirements import *
from logic.doorkinds import OPEN, KEY, BOMBABLE, DOWN, UP

DOORWAYS = [
    (0x141, 0x142, "h", 3, 3, BOMBABLE),
    (0x142, 0x143, "h", 2, 2, OPEN),
    (0x143, 0x147, "v", 4, 4, OPEN),
    (0x147, 0x14B, "v", 3, 3, BOMBABLE),
    (0x148, 0x149, "h", 4, 4, OPEN),
    (0x14A, 0x14B, "h", 3, 3, BOMBABLE),
    (0x14A, 0x14D, "v", 4, 4, OPEN),
    (0x14C, 0x14E, "v", 6, 6, OPEN),
    (0x14E, 0x14F, "v", 6, 6, OPEN),
    (0x14F, 0x150, "h", 3, 3, OPEN),
    (0x14F, 0x151, "v", 6, 6, OPEN),
    (0x151, 0x152, "v", 4, 4, OPEN),
    (0x152, 0x153, "h", 3, 3, OPEN),
    (0x154, 0x156, "v", 4, 4, KEY),
    (0x155, 0x156, "h", 3, 3, KEY),
    (0x156, 0x157, "h", 3, 3, KEY),
    (0x156, 0x158, "v", 4, 4, KEY),
    (0x15B, 0x15C, "h", 3, 3, OPEN),
    # Crossed doors only (ONLY_CROSSED), as CUTS makes them: one way in the game
    (0x140, 0x144, "v", 4, 4, OPEN),
    (0x144, 0x148, "v", 4, 4, OPEN),
]
ONLY_CROSSED = 2
KILL_ROOMS = (0x141, 0x142, 0x143, 0x14D, 0x14F, 0x154, 0x155, 0x156, 0x158, 0x15B, 0x15C)
ORIGINAL_KILL_ROOMS = (0x143, 0x14F, 0x15C)
# Crossed doors: these lead elsewhere, or are a wall (the other two are between rooms of one block)
MOVES = [doorway[:2] for doorway in DOORWAYS if doorway[:2] not in ((0x147, 0x14B), (0x14A, 0x14B))]
# The game's map of it, and the rooms that stay together: those of the way with the key blocks and the ledge with
# the chest beside them, the boss's, a side-view passage
LAYOUT = """
    40 41 42 43 .. AA AB ..
    44 45 46 47 .. .. .. ..
    48 49 4A 4B .. .. 54 ..
    .. 4C 4D .. .. 55 56 57
    .. 4E .. .. .. .. 58 ..
    .. 4F 50 .. .. .. 59 ..
    .. 51 .. .. .. .. 5A ..
    .. 52 53 .. .. .. 5B 5C
"""
BLOCKS = [(0x145, 0x146, 0x147, 0x149, 0x14A, 0x14B), (0x159, 0x15A, 0x15B), (0x1AA, 0x1AB)]
# What closes the other ways between two blocks: the fenced walkway round the north and the long hall in the west go (see logic/doors8.py)
CUTS = [
    (0x140, ((4, 7, 0xF5), (8, 5, 0x22), *((x, y, 0x03) for y in (6, 7) for x in (7, 8, 9)))),
    (0x141, tuple((x, y, 0x03) for y in (6, 7) for x in range(10))),
    (0x142, tuple((x, y, 0x03) for y in (6, 7) for x in range(10))),
    (0x143, ((0, 6, 0x03), (1, 6, 0x03), (0, 7, 0x03), (1, 7, 0x03), (8, 7, 0x03), (9, 7, 0x03))),
    (0x144, ((4, 0, 0xF4), (4, 7, 0xF5), (6, 2, 0x2A), (6, 3, 0x0D), (6, 4, 0x0D), (6, 5, 0x2C), (7, 3, 0x0D), (7, 4, 0x0D), (7, 0, 0x17),
             (8, 0, 0x12), (9, 0, 0x16), (7, 7, 0x15), (8, 7, 0x13), (9, 7, 0x14))),  # its part of the walkway, where the chest comes, opens to the room
    (0x145, ((0, 0, 0x03), (0, 7, 0x03), (1, 7, 0x03))),
    (0x146, ((8, 0, 0x03), (9, 0, 0x03))),
    (0x147, ((8, 0, 0x21), (9, 0, 0x26))),
    (0x148, ((4, 0, 0xF4), *((x, y, 0x03) for y in (0, 1) for x in (7, 8, 9)))),
    (0x149, ((0, 0, 0x03), (1, 0, 0x03), (0, 1, 0x03), (1, 1, 0x03), (1, 2, 0x21))),
    (0x14C, ((0, 7, 0x27), (1, 7, 0x22), (2, 7, 0x28))),
    (0x14E, tuple((x, y, 0x03) for x in (0, 1, 2) for y in range(8))),
    (0x14F, tuple((x, y, 0x03) for x in (0, 1, 2) for y in range(8))),
    (0x151, ((0, 0, 0x25), (1, 0, 0x21), (2, 0, 0x26))),
    (0x15B, ((7, 1, 0x0D), (8, 1, 0x0D), (8, 2, 0x0D))),  # a corner without conveyor belts
]
MOVED_ENTITIES = [(0x14E, 1, 3, 7, 5)]  # with CUTS: (room, x, y, its new x, y). The gel in the hall: the chest there waits for it
# The entrance has colours of its own (its water): the room, the palettes for it, those for the others (21:51F6), the rooms that show them
ENTRANCE_COLORS = (0x152, 0x83, 0x82, (0x14F, 0x15C))
WALLS = []
ENTRANCE, BOSS = 0x152, 0x15A  # (the entrance is on the map's last row, as in the game: an arrow below it shows its column)
STAIRS = [
    (None, (0x14C, DOWN, "D3 Near 1st Staircase"), (0x156, UP, "D3 Key Door Crossroads")),
    (None, (0x14D, DOWN, "D3 Five Zols Room"), (0x157, UP, "D3 East Key Room")),
    ((0x1AA, 0x1AB), (0x14A, DOWN, "D3 Boss Path 4"), (0x15C, UP, "D3 Three Pairodd Room")),
]
# New stairs (doorrando.Doors.new_stairs): {room: [(x, y, the place in the logic there)]}: free floor in a corner, where nobody has to go. All of a
# room's at once leave its ways open. Rooms with stairs of the game's own (STAIRS) are here too. Not here: the
# miniboss's room, the boss's and the one behind it
SPOTS = {
    0x140: [(1, 6, "D3 Flying Bomb Room"), (8, 4, "D3 Flying Bomb Room")],
    0x141: [(1, 1, "D3 Bouncing Bombite Room"), (7, 1, "D3 Bouncing Bombite Room")],
    0x142: [(1, 1, "D3 Three Zol, Stalfos Room"), (8, 4, "D3 Three Zol, Stalfos Room"), (8, 1, "D3 Three Zol, Stalfos Room")],
    0x143: [(8, 5, "D3 Timer Bombite Room"), (5, 1, "D3 Timer Bombite Room"), (3, 6, "D3 Timer Bombite Room")],
    0x144: [(1, 6, "D3 Two Zol, Stalfos Room"), (1, 1, "D3 Two Zol, Stalfos Room"), (8, 6, "D3 Two Zol, Stalfos Room")],
    0x146: [(1, 1, "D3 Miniboss Reward Room")],
    0x147: [(1, 1, "D3 Main Area")],
    0x148: [(8, 6, "D3 Two Zol, Two Pairodd Room"), (4, 6, "D3 Two Zol, Two Pairodd Room")],
    0x149: [(1, 6, "D3 Main Area")],
    0x14B: [(1, 1, "D3 Bombable Wall Room"), (1, 6, "D3 Bombable Wall Room"), (8, 4, "D3 East Ledge Before Pit")],
    0x14C: [(8, 6, "D3 Near 1st Staircase"), (5, 6, "D3 Near 1st Staircase")],
    0x14D: [(1, 6, "D3 Five Zols Room"), (7, 1, "D3 Five Zols Room")],
    0x14E: [(5, 1, "D3 Two Stalfos Room"), (5, 6, "D3 Two Stalfos Room"), (8, 6, "D3 Two Stalfos Room")],
    0x14F: [(5, 1, "D3 Slime Room"), (5, 6, "D3 Slime Room"), (8, 6, "D3 Slime Room")],
    0x150: [(1, 1, "D3 Stalfos Pedestal Room")],
    0x151: [(1, 1, "D3 After Pot Door"), (5, 1, "D3 After Pot Door"), (7, 6, "D3 After Pot Door")],
    0x152: [(8, 2, "D3 Entrance"), (1, 2, "D3 Entrance")],
    0x153: [(8, 6, "D3 Vacuum Room, East")],
    0x154: [(1, 6, "D3 North Key Room"), (8, 6, "D3 North Key Room")],
    0x155: [(8, 5, "D3 West Key Room"), (8, 2, "D3 West Key Room")],
    0x156: [(1, 5, "D3 Key Door Crossroads"), (8, 5, "D3 Key Door Crossroads"), (3, 6, "D3 Key Door Crossroads")],
    0x157: [(1, 5, "D3 East Key Room")],
    0x158: [(3, 1, "D3 South Key Room"), (6, 1, "D3 South Key Room")],
    0x15B: [(8, 1, "D3 Room Before Boss")],
    0x15C: [(8, 6, "D3 Three Pairodd Room")],
}
STAIRS_AT = {0x14A: (1, 2), 0x14C: (6, 3), 0x14D: (4, 4), 0x156: (6, 3), 0x157: (4, 5), 0x15C: (8, 1)}  # (in cells of 16x16)
TOGETHER = [(0x154, 0x14C, 0x150)]  # the switch and its blocks before the two chests
SWITCHES = [(0x154, (0x14C, 0x150))]  # the switch, the rooms whose chests its blocks shut in
TO_ENTRANCE = ("D3 Miniboss Room",)
LOCK_ROOMS = (0x14A, 0x146, 0x145, 0x149)  # the key blocks on the way to the boss
OTHER_LOCKS = 4  # LOCK_ROOMS
MAX_LOCKS = 8


def cut(c, options, r):
    enemy = r.enemy_requirements
    pairodd = OR(enemy["PAIRODD"], BOOMERANG)  # (as in the room's own logic; in 0x155 it takes too long)
    c.kills = {
        0x141: enemy["BOUNCING_BOMBITE"], 0x142: AND(enemy["HIDING_ZOL"], enemy["MOBLIN"]), 0x143: AND(enemy["HIDING_ZOL"], enemy["TIMER_BOMBITE"]),
        0x14D: enemy["HIDING_ZOL"], 0x14F: enemy["HIDING_ZOL"], 0x154: AND(enemy["STALFOS_AGGRESSIVE"], enemy["MOBLIN"]),
        0x155: AND(enemy["HIDING_ZOL"], enemy["PAIRODD"]), 0x156: AND(enemy["HIDING_ZOL"], enemy["GEL"]),
        0x158: AND(enemy["HIDING_ZOL"], enemy["MOBLIN"], pairodd), 0x15B: enemy["KEESE"], 0x15C: enemy["PAIRODD"],
    }
    if c.number in c.doors.links:
        return _cutCrossed(c, options, r)
    # places that span rooms: the first name keeps 0x152, 0x14C, 0x149 (with 0x14A, 0x146 and 0x147), 0x14B
    entrance, stairs, main, pit = "D3 Entrance", "D3 Near 1st Staircase", "D3 Main Area", "D3 Bombable Wall Room"
    crossroads, slime, bombites = "D3 Key Door Crossroads", "D3 Slime Room", "D3 Bouncing Bombite Room"
    vacuum = c.split(entrance, "D3 Vacuum Room", ["0x153"])  # 0x153
    stalfos = c.split(stairs, "D3 Two Stalfos Room", [slime, "0x14E"])  # 0x14E
    zols = c.split(main, "D3 Five Zols Room", ["D3 East Key Room", "0x14D"])  # 0x14D
    north = c.split(pit, "D3 Bombable Wall Room North", [])  # 0x14B, in its other doorway: two doors to the same place are two locks
    north.connect(c[pit])

    if c.doors.kind(3, 0x141, 0x142) != BOMBABLE:  # (else as in the game: it can be opened from the walkway too)
        c.way(0x141, 0x142, bombites, "D3 Three Zol, Stalfos Room", None, None)
    c.way(0x143, 0x142, "D3 Timer Bombite Room", "D3 Three Zol, Stalfos Room", None, None)
    c.way(0x143, 0x147, "D3 Timer Bombite Room", main, None, None)
    c.way(0x14A, 0x14B, main, pit, None, None)
    c.way(0x147, 0x14B, main, north, None, None)
    c.way(0x149, 0x148, main, "D3 Two Zol, Two Pairodd Room", None, None, puzzle=AND(enemy["ZOL"], enemy["GEL"]))
    c.way(0x14A, 0x14D, main, zols, None, None)
    c.way(0x14C, 0x14E, stairs, stalfos, None, None)
    c.way(0x14E, 0x14F, stalfos, slime, None, None)
    c.way(0x14F, 0x150, slime, "D3 Stalfos Pedestal Room", None, None)
    c.way(0x14F, 0x151, slime, "D3 After Pot Door", None, None)
    c.way(0x152, 0x151, entrance, "D3 After Pot Door", None, None, puzzle=POWER_BRACELET)
    c.way(0x152, 0x153, entrance, vacuum, None, None)
    c.way(0x156, 0x154, crossroads, "D3 North Key Room", None, None, keys=8)
    c.way(0x156, 0x157, crossroads, "D3 East Key Room", None, None, keys=4)
    c.way(0x15C, 0x15B, "D3 Three Pairodd Room", "D3 Room Before Boss", None, None)
    _keyRooms(c, options, crossroads)
    _keyBlocks(c, main)


def _keyRooms(c, options, crossroads):
    own = options.dungeon_keys == ''
    for room, name in ((0x155, "D3 West Key Room"), (0x158, "D3 South Key Room")):
        c.way(0x156, room, crossroads, name, None, None, keys=9 if own else 8)
        if own:  # In the game the room gives the key for its door back. With other doors its key can be any item
            key = c[name + " Key"]
            c.drop(crossroads, key)
            c.drop(name, name + " Cleared")
            if c.original:
                kill, _ = c.drop(name, key)
                c[name].connect(key, kill, back=False)
                c.through(0x156, room, crossroads, key, kill, keys=1)
            else:
                key.items[0].forced_item = None
    if own and not c.original:
        c.dungeon.spot_rooms = {}


def _keyBlocks(c, main):
    # the key blocks
    c.lock(main, "D3 Boss Path 1", keys=5, keys_back=4)
    c.lock("D3 Boss Path 1", "D3 Boss Path 2", keys=6, keys_back=3)
    c.lock("D3 Boss Path 2", "D3 Boss Path 3", keys=7, keys_back=2)
    c.lock("D3 Boss Path 3", "D3 Boss Path 4", keys=8, keys_back=1)


def _cutCrossed(c, options, r):
    """The dungeon in the blocks of rooms it falls into (BLOCKS), with the walls and the new ways of CUTS"""
    enemy = r.enemy_requirements
    entrance, stairs, main, pit = "D3 Entrance", "D3 Near 1st Staircase", "D3 Main Area", "D3 Bombable Wall Room"
    crossroads, slime, bombites, zol_pairs = "D3 Key Door Crossroads", "D3 Slime Room", "D3 Bouncing Bombite Room", "D3 Two Zol, Two Pairodd Room"
    pot_door, pedestal, timers, three_zols, zol_stalfos = "D3 After Pot Door", "D3 Stalfos Pedestal Room", "D3 Timer Bombite Room", "D3 Three Zol, Stalfos Room", "D3 Two Zol, Stalfos Room"
    hall, walkway, boss_path = "D3 Long Hallway", "D3 Fenced Walkway", "D3 Boss Path %d"

    # the places that span rooms: the first name keeps 0x152, 0x14C, 0x149 (with 0x14A, 0x146 and 0x147), 0x14B
    vacuum = c.split(entrance, "D3 Vacuum Room", ["0x153"])                    # 0x153
    stalfos = c.split(stairs, "D3 Two Stalfos Room", ["0x14E"])                # 0x14E
    c.split(main, "D3 Five Zols Room", ["D3 East Key Room", "0x14D"])          # 0x14D
    zols = c["D3 Five Zols Room"]
    east = c.split(vacuum, "D3 Vacuum Room, East", [])                         # right of what blows him back
    owl = c.split(walkway, "D3 Flying Bomb Room", c.checks(0x140))             # 0x140
    north = c.split(pit, "D3 Bombable Wall Room North", [])                    # 0x14B, in its other doorway: two doors to the same place are two locks

    c.apart({
        entrance: 0x152, vacuum: 0x153, east: 0x153, pot_door: 0x151, slime: 0x14F, pedestal: 0x150, stairs: 0x14C, stalfos: 0x14E, hall: None, walkway: None,
        "D3 Hallway Gel Defeated": 0x14E, crossroads: 0x156, "D3 North Key Room": 0x154, "D3 North Key Room Switch": 0x154, "D3 South Key Room": 0x158,
        "D3 West Key Room": 0x155, "D3 East Key Room": 0x157, main: 0x149, zols: 0x14D, owl: 0x140, "D3 Miniboss Room": 0x145, "D3 Miniboss Reward Room": 0x146,
        zol_pairs: 0x148, zol_stalfos: 0x144, "D3 Two Zols & Stalfos Defeated": 0x144, "North Bombable Wall Open": 0x142, timers: 0x143, three_zols: 0x142,
        bombites: 0x141, pit: 0x14B, north: 0x14B, "D3 East Ledge Before Pit": 0x14B, "D3 East Ledge After Pit": 0x147, "D3 Three Pairodd Room": 0x15C,
        **{boss_path % n: 0x14A for n in (1, 2, 3, 4)}, "D3 Room Before Boss": 0x15B, "D3 Boss Room": 0x15A, "D3 Instrument Room": 0x159,
        **({"D3 South Key Room Cleared": 0x158, "D3 West Key Room Cleared": 0x155} if "D3 South Key Room Cleared" in c.places else {}),
    })

    # inside the rooms: what was in the hall is in 0x14E, the walkway's part in 0x144 opens to the room
    stalfos.connect(c["D3 Hallway Gel Defeated"], enemy["GEL"], back=False)
    c[zol_stalfos].connect(c["0x144"], AND("D3_ZOLS_CLEAR", "D3_STALFOS_CLEAR"), back=False)
    against_it, _ = c.drop(vacuum, "0x153")
    vacuum.connect(east, against_it, back=None)
    east.connect(c["0x153"], back=False)
    north.connect(c[pit])

    c.way(0x141, 0x142, bombites, three_zols, None, None)
    c.way(0x143, 0x142, timers, three_zols, None, None)
    c.way(0x143, 0x147, timers, main, None, None)
    c.way(0x14A, 0x14B, main, pit, None, None)
    c.way(0x147, 0x14B, main, north, None, None)
    c.way(0x149, 0x148, main, zol_pairs, None, None, puzzle=AND(enemy["ZOL"], enemy["GEL"]))
    c.way(0x148, 0x144, zol_pairs, zol_stalfos, None, None)
    c.way(0x144, 0x140, zol_stalfos, owl, None, None)
    c.way(0x14A, 0x14D, main, zols, None, None)
    c.way(0x14C, 0x14E, stairs, stalfos, None, None)
    c.way(0x14E, 0x14F, stalfos, slime, None, None)
    c.way(0x14F, 0x150, slime, pedestal, None, None)
    c.way(0x14F, 0x151, slime, pot_door, None, None)
    c.way(0x152, 0x151, entrance, pot_door, None, None, puzzle=POWER_BRACELET)
    c.way(0x152, 0x153, entrance, vacuum, None, None)
    c.way(0x156, 0x154, crossroads, "D3 North Key Room", None, None, keys=8)
    c.way(0x156, 0x157, crossroads, "D3 East Key Room", None, None, keys=4)
    c.way(0x15C, 0x15B, "D3 Three Pairodd Room", "D3 Room Before Boss", None, None)
    _keyRooms(c, options, crossroads)
    _keyBlocks(c, main)
