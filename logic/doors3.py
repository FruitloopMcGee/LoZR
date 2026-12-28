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
]
KILL_ROOMS = (0x141, 0x142, 0x143, 0x14D, 0x14F, 0x154, 0x155, 0x156, 0x158, 0x15B, 0x15C)
ORIGINAL_KILL_ROOMS = (0x143, 0x14F, 0x15C)
# Crossed doors: these lead elsewhere (the others are inside a block of rooms, or between two of one)
MOVES = [(0x14A, 0x14D), (0x151, 0x152), (0x154, 0x156), (0x156, 0x158), (0x14F, 0x150), (0x152, 0x153), (0x155, 0x156), (0x156, 0x157), (0x15B, 0x15C)]
# The game's map of it, and the rooms that stay together: a walkway, a hall or a ledge goes on in the next room, the boss's, a side-view passage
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
BLOCKS = [(0x140, 0x141, 0x142, 0x143, 0x144, 0x145, 0x146, 0x147, 0x148, 0x149, 0x14A, 0x14B), (0x14C, 0x14E, 0x14F, 0x151), (0x159, 0x15A, 0x15B),
          (0x1AA, 0x1AB)]
# The entrance has colours of its own (its water): the room, the palettes for it, those for the others (21:51F6), the rooms that show them
ENTRANCE_COLORS = (0x152, 0x83, 0x82, (0x14F, 0x15C))
WALLS = []
ENTRANCE, BOSS = 0x152, 0x15A  # (the entrance is on the map's last row, as in the game: an arrow below it shows its column)
STAIRS = [
    (None, (0x14C, DOWN, "D3 Near 1st Staircase"), (0x156, UP, "D3 Key Door Crossroads")),
    (None, (0x14D, DOWN, "D3 Five Zols Room"), (0x157, UP, "D3 East Key Room")),
    ((0x1AA, 0x1AB), (0x14A, DOWN, "D3 Boss Path 4"), (0x15C, UP, "D3 Three Pairodd Room")),
]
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
    # the key blocks
    c.lock(main, "D3 Boss Path 1", keys=5, keys_back=4)
    c.lock("D3 Boss Path 1", "D3 Boss Path 2", keys=6, keys_back=3)
    c.lock("D3 Boss Path 2", "D3 Boss Path 3", keys=7, keys_back=2)
    c.lock("D3 Boss Path 3", "D3 Boss Path 4", keys=8, keys_back=1)
