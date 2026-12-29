"""Door rando in Bottle Grotto (doorrando.py)."""
from logic.requirements import *
from logic.doorkinds import OPEN, KEY, DOWN, UP

DOORWAYS = [
    (0x120, 0x121, "h", 3, 3, KEY),
    (0x121, 0x126, "v", 4, 4, OPEN),
    (0x124, 0x125, "h", 3, 3, KEY),
    (0x124, 0x127, "v", 6, 6, OPEN),
    (0x126, 0x129, "v", 7, 7, OPEN),
    (0x12E, 0x130, "v", 4, 4, OPEN),
    (0x12F, 0x135, "v", 7, 7, KEY),
    (0x130, 0x131, "h", 3, 3, KEY),
    (0x131, 0x132, "h", 3, 3, OPEN),
    (0x131, 0x136, "v", 4, 4, OPEN),
    (0x132, 0x137, "v", 4, 4, KEY),
    (0x134, 0x135, "h", 3, 3, OPEN),
    (0x134, 0x139, "v", 4, 4, OPEN),
    # Crossed doors only (ONLY_CROSSED), as CUTS makes them: other ways in the game, or shutters of the miniboss's room
    (0x121, 0x122, "h", 3, 3, OPEN),
    (0x122, 0x123, "h", 3, 3, OPEN),
    (0x123, 0x124, "h", 3, 3, OPEN),
    (0x128, 0x129, "h", 5, 5, OPEN),
    (0x128, 0x12C, "v", 4, 4, OPEN),
    (0x132, 0x133, "h", 3, 3, OPEN),
    (0x133, 0x134, "h", 3, 3, OPEN),
    (0x133, 0x138, "v", 4, 4, OPEN),
    (0x138, 0x139, "h", 4, 4, OPEN),
]
ONLY_CROSSED = 9
KILL_ROOMS = (0x120, 0x126, 0x129, 0x12E, 0x130, 0x132, 0x135, 0x137)
ORIGINAL_KILL_ROOMS = (0x12E, 0x130)
OTHER_LOCKS = 0
MAX_LOCKS = 6
# Crossed doors: these lead elsewhere, or are a wall: all
MOVES = [doorway[:2] for doorway in DOORWAYS]
WALLS = []
# The game's map of it, and the rooms that stay together: the boss's, a side-view passage
LAYOUT = """
    .. .. .. .. .. .. .. ..
    .. 20 21 22 23 24 25 ..
    .. .. 26 .. .. 27 .. ..
    .. 28 29 3A 3B 2A 2B ..
    .. 2C .. 3C 3D .. 2D ..
    .. 2E .. 3E 3F .. 2F ..
    .. 30 31 32 33 34 35 ..
    .. .. 36 37 38 39 .. ..
"""
BLOCKS = [(0x12A, 0x12B, 0x12D), (0x13A, 0x13B), (0x13C, 0x13D), (0x13E, 0x13F)]
# What closes the other ways between two rooms (logic/doors8.py). The switch blocks: all of the dungeon's go up and down together, whichever
# switch Link hits. So each room is made to have a way through it with either of them up: a lane along the sides of 0x122 and 0x123, gaps in
# 0x132, 0x133 and 0x138. The shutter the torches of 0x131 open is a plain doorway: Link could come in by it, without fire, and find walls elsewhere
CUTS = [
    (0x121, ((9, 0, 0x26), (9, 1, 0x24), (9, 2, 0x24), (8, 3, 0x0D), (9, 3, 0xF7), (8, 4, 0x0D), (8, 5, 0x0D), (9, 5, 0x24), (9, 6, 0x24),
              (5, 7, 0x0D), (6, 7, 0x2C), (9, 7, 0x28))),
    (0x122, ((0, 0, 0x25), (9, 0, 0x26), (0, 1, 0x23), (1, 1, 0x0D), (8, 1, 0x0D), (9, 1, 0x24), (0, 2, 0x23), (1, 2, 0x0D), (8, 2, 0x0D),
              (9, 2, 0x24), (0, 3, 0xF6), (1, 3, 0x0D), (7, 3, 0x0D), (8, 3, 0x0D), (9, 3, 0xF7), (1, 4, 0x0D), (8, 4, 0x0D), (0, 5, 0x23),
              (1, 5, 0x0D), (8, 5, 0x0D), (9, 5, 0x24), (0, 6, 0x23), (9, 6, 0x24), (0, 7, 0x27), (9, 7, 0x28))),
    (0x123, ((0, 0, 0x25), (9, 0, 0x26), (0, 1, 0x23), (1, 1, 0x0D), (9, 1, 0x24), (0, 2, 0x23), (1, 2, 0x0D), (9, 2, 0x24), (0, 3, 0xF6),
              (1, 3, 0x0D), (8, 3, 0x0D), (9, 3, 0xF7), (1, 4, 0x0D), (8, 4, 0x0D), (0, 5, 0x23), (1, 5, 0x0D), (9, 5, 0x24), (0, 6, 0x23),
              (9, 6, 0x24), (0, 7, 0x27), (9, 7, 0x28))),
    (0x124, ((0, 0, 0x25), (0, 1, 0x23), (0, 2, 0x23), (0, 3, 0xF6), (1, 3, 0x0D), (1, 4, 0x0D), (0, 5, 0x23), (0, 6, 0x23), (0, 7, 0x27),
              (5, 7, 0x2B), (6, 7, 0x0D))),
    (0x125, ((8, 1, 0xBE),)),
    (0x126, ((5, 0, 0x0D), (6, 0, 0x2A), (8, 7, 0x0D))),
    (0x127, ((5, 0, 0x29), (6, 0, 0x0D))),
    (0x128, ((4, 7, 0xF1),)),
    (0x129, ((8, 0, 0x0D),)),
    (0x12C, ((4, 0, 0xF4),)),
    (0x131, ((9, 3, 0xF7),)),
    (0x132, ((7, 3, 0x0D), (7, 4, 0x0D))),
    (0x133, ((4, 6, 0x0D), (5, 6, 0x0D), (1, 7, 0x27), (2, 7, 0x22), (3, 7, 0x2B), (6, 7, 0x2C), (7, 7, 0x22), (8, 7, 0x28))),
    (0x134, ((9, 1, 0x24), (9, 2, 0x2A), (3, 3, 0x0D), (3, 4, 0x0D), (9, 5, 0x2C), (9, 6, 0x24))),
    (0x135, ((0, 0, 0x25), (1, 0, 0x21), (0, 1, 0x23), (1, 1, 0x0D), (0, 2, 0x29), (0, 5, 0x2B), (0, 6, 0x23), (1, 6, 0x0D), (0, 7, 0x27),
              (1, 7, 0x22))),
    (0x138, ((1, 0, 0x25), (2, 0, 0x21), (3, 0, 0x29), (6, 0, 0x2A), (7, 0, 0x21), (8, 0, 0x26), (8, 4, 0x0D), (8, 5, 0x0D))),
    (0x139, ((1, 4, 0x0D),)),  # (a switch block less: a bombed wall in the west is an opening in row 4 only)
]
EVENTS = {0x125: 0x00}  # the stairs are there from the start: Link can come by them, and can't beat all without the Power Bracelet
ENTRANCE, BOSS = 0x136, 0x12B
STAIRS = [
    ((0x13A, 0x13B), (0x12D, DOWN, "D2 Room Before Boss"), (0x125, DOWN, "D2 Boss Passageway Spawn")),
    ((0x13C, 0x13D), (0x129, UP, "D2 Blocked Staircase"), (0x127, UP, "D2 Enemy Order Room")),
    ((0x13E, 0x13F), (0x12C, DOWN, "D2 Before Miniboss"), (0x12F, DOWN, "D2 Pushblock Room Passage Spawn")),
]
# New stairs, as in logic/doors3.py. Not here: the boss's room and the one behind it, the miniboss's, those with no such floor (pits, sparks that run
# along the walls: 0x12C 0x12F 0x131 0x133, spike traps: 0x130), 0x129 (pits, and the middle has stairs)
SPOTS = {
    0x120: [(7, 5, "D2 Boo Buddies Room"), (2, 4, "D2 Boo Buddies Room")],
    0x121: [(8, 6, "D2 Pots And Pits Room")],
    0x122: [(1, 1, "D2 Left of North Switch"), (8, 1, "D2 Right of North Switch")],
    0x123: [(1, 1, "D2 Pits by the Pegs")],
    0x124: [(8, 6, "D2 North Switch Room"), (1, 1, "D2 North Switch Room"), (1, 6, "D2 North Switch Room")],
    0x125: [(8, 6, "D2 20 Pots Room")],
    0x126: [(8, 4, "D2 Vacuum Mouth Area")],
    0x127: [(8, 5, "D2 Enemy Order Room")],
    0x12D: [(1, 1, "D2 Room Before Boss")],
    0x12E: [(3, 1, "D2 Hardhat Beetle Room, North")],
    0x132: [(3, 1, "D2 East of Torches"), (6, 6, "D2 East of Torches")],
    0x134: [(8, 1, "D2 Mimic & Beetle Area")],
    0x135: [(1, 1, "D2 Beetle Room"), (1, 6, "D2 Beetle Room")],
    0x136: [(6, 1, "D2 Entrance"), (6, 4, "D2 Entrance")],
    0x137: [(1, 1, "D2 Mimic Room"), (6, 6, "D2 Mimic Room")],
    0x138: [(7, 1, "D2 Locked Switch Room"), (1, 5, "D2 Locked Switch Room")],
    0x139: [(1, 6, "D2 Pits & Pegs Room")],
}
STAIRS_AT = {0x125: (8, 1), 0x127: (1, 1), 0x129: (4, 4), 0x12C: (7, 6), 0x12D: (8, 1), 0x12F: (8, 1)}  # (in cells of 16x16)
TOGETHER = []
SWITCHES = []  # (each room with switch blocks can be passed, and its chest had, with either up)
TO_ENTRANCE = ("D2 Miniboss Room", "D2 Vacuum Mouth Area")
LOCK_ROOMS = ()


def cut(c, options, r):
    enemy = r.enemy_requirements
    c.kills = {
        0x120: enemy["BOO_BUDDY"], 0x126: enemy["KEESE"], 0x129: enemy["KEESE"], 0x12E: enemy["HARDHAT_BEETLE"], 0x130: enemy["KEESE"],
        0x132: AND(enemy["STALFOS_EVASIVE"], enemy["STALFOS_AGGRESSIVE"]), 0x135: enemy["SPIKED_BEETLE"], 0x137: enemy["MASKED_MIMIC_GORIYA"],
    }
    if c.number in c.doors.links:
        return _cutCrossed(c, r)
    # places that span rooms: the first name keeps 0x136, 0x126, 0x127, 0x134
    entrance, vacuum, order, mimics = "D2 Entrance", "D2 Vacuum Mouth Area", "D2 Enemy Order Room", "D2 Mimic & Beetle Area"
    torches = c.split(entrance, "D2 Torches Room", ["D2 West of Torches", "D2 East of Torches"])  # 0x131
    pots = c.split(vacuum, "D2 Pots And Pits Room", ["0x121", "D2 Boo Buddies Room", "D2 Left of North Switch", order])  # 0x121
    north = c.split(order, "D2 North Switch Room", [pots, "D2 Left of North Switch", "D2 Right of North Switch", "D2 20 Pots Room Doorway"])  # 0x124
    beetles = c.split(mimics, "D2 Beetle Room", ["D2 Pushblock Room"])  # 0x135

    c.way(0x120, 0x121, "D2 Boo Buddies Room", pots, None, None, keys=5)
    c.way(0x121, 0x126, pots, vacuum, None, None)
    c.way(0x124, 0x125, north, "D2 20 Pots Room Doorway", None, None, keys=5)
    c.way(0x124, 0x127, north, order, None, None)
    c.way(0x126, 0x129, vacuum, "D2 After Miniboss Between Pits")
    c.way(0x12E, 0x130, "D2 Hardhat Beetle Room", "D2 West of Torches", None, None)
    c.way(0x12F, 0x135, "D2 Pushblock Room", beetles, None, None, keys=3)
    c.way(0x130, 0x131, "D2 West of Torches", torches, None, None, keys=5)
    c.way(0x131, 0x132, torches, "D2 East of Torches", None, None, puzzle=r.fire)
    c.way(0x131, 0x136, torches, entrance, None, None)
    c.way(0x132, 0x137, "D2 East of Torches", "D2 Mimic Room", None, None, keys=5)
    c.way(0x134, 0x135, mimics, beetles, None, None)
    c.way(0x134, 0x139, mimics, "D2 Pits & Pegs Room")
    if options.logic in ('hard', 'glitched', 'hell'):
        c.through(0x129, 0x126, "D2 Blocked Staircase", vacuum)  # corner walk over the pit
    if options.logic == 'hell':
        c.through(0x126, 0x129, vacuum, "D2 Blocked Staircase")  # pit buffer into the pot


def _cutCrossed(c, r):
    """The dungeon in the blocks of rooms it falls into (BLOCKS), with the walls and the new ways of CUTS"""
    enemy = r.enemy_requirements
    entrance, blades, hardhats, stalfos, goriya = "D2 Entrance", "D2 West of Torches", "D2 Hardhat Beetle Room", "D2 East of Torches", "D2 Mimic Room"
    statues, locked, pits, mimics, blocks = "D2 1st Switch Room", "D2 Locked Switch Room", "D2 Pits & Pegs Room", "D2 Mimic & Beetle Area", "D2 Pushblock Room"
    before, miniboss, after = "D2 Before Miniboss", "D2 Miniboss Room", "D2 After Miniboss"
    between, before_b, vacuum, boos = "D2 After Miniboss Between Pits", "D2 Blocked Staircase", "D2 Vacuum Mouth Area", "D2 Boo Buddies Room"
    west, east, order, pot_door, pot_room = "D2 Left of North Switch", "D2 Right of North Switch", "D2 Enemy Order Room", "D2 20 Pots Room Doorway", "D2 20 Pots Room"

    # the places that span rooms: the first name keeps 0x136, 0x126, 0x127, 0x134
    torches = c.split(entrance, "D2 Torches Room", [blades])             # 0x131
    pots = c.split(vacuum, "D2 Pots And Pits Room", ["0x121"])           # 0x121
    north = c.split(order, "D2 North Switch Room", [])                   # 0x124
    pegs = c.split(west, "D2 Pits by the Pegs", [])                      # 0x123
    beetles = c.split(mimics, "D2 Beetle Room", [])                      # 0x135
    pits_north = c.split(pits, "D2 Pits & Pegs Room, North", [])         # 0x139, by its other doorway
    hardhats_north = c.split(hardhats, "D2 Hardhat Beetle Room, North", ["0x12E"])  # 0x12E, over the pits
    over_pits, _ = c.drop(hardhats_north, "0x12E")
    over_pit, _ = c.drop(between, vacuum)
    corner_walk, pit_buffer = c.drop(before_b, vacuum)
    corner = c.split(between, "D2 After Miniboss, Northeast Corner", [])  # 0x129, in its other doorway
    beaten, _ = c.drop(miniboss, after)

    c.apart({
        entrance: 0x136, torches: 0x131, blades: 0x130, hardhats: 0x12E, hardhats_north: 0x12E, stalfos: 0x132, goriya: 0x137, statues: 0x133, locked: 0x138, pits: 0x139,
        pits_north: 0x139, mimics: 0x134, beetles: 0x135, blocks: 0x12F, "D2 Pushblock Room Passage Spawn": 0x12F, before: 0x12C, miniboss: 0x128,
        after: 0x129, between: 0x129, corner: 0x129, before_b: 0x129, vacuum: 0x126, pots: 0x121, boos: 0x120, west: 0x122, east: 0x122, pegs: 0x123,
        north: 0x124, order: 0x127, pot_door: 0x125, pot_room: 0x125, "D2 Boss Passageway Spawn": 0x125, "D2 Room Before Boss": 0x12D,
        "D2 Outside Boss Door": 0x12D, "D2 Boss Room": 0x12B, "D2 Instrument Room": 0x12A,
    })

    # inside the rooms
    c[hardhats].connect(hardhats_north, over_pits, back=FEATHER)
    hardhats_north.connect(c["0x12E"], back=False)
    c[between].connect(corner, over_pit)
    c[before_b].connect(corner, corner_walk, back=pit_buffer)
    c.drop(mimics, "0x134")
    c[mimics].connect(c["0x134"], enemy["MASKED_MIMIC_GORIYA"], back=False)
    # (0x139: with either blocks up there is a way to each part, by the switch in its corner)
    c.drop(pits, "0x139")
    c[pits].connect(pits_north, AND(FEATHER, r.hit_switch))
    for place in (c[pits], pits_north):
        place.connect(c["0x139"], AND(FEATHER, r.hit_switch), back=False)
    c.drop(pot_room, "D2 Boss Passageway Spawn")
    c[pot_room].connect(c["D2 Boss Passageway Spawn"])

    # the doorways
    c.way(0x120, 0x121, boos, pots, None, None)
    c.way(0x121, 0x122, pots, west, None, None)
    c.way(0x121, 0x126, pots, vacuum, None, None)
    c.way(0x122, 0x123, east, pegs, None, None)
    c.way(0x123, 0x124, pegs, north, None, None)
    c.way(0x124, 0x125, north, pot_door, None, None)
    c.way(0x124, 0x127, north, order, None, None)
    c.way(0x126, 0x129, vacuum, corner, None, None)
    c.through(0x128, 0x129, miniboss, after, None, puzzle=beaten)
    c.through(0x129, 0x128, after, miniboss, None)
    c.through(0x128, 0x12C, miniboss, before, None, puzzle=beaten)
    c.through(0x12C, 0x128, before, miniboss, None)
    c.way(0x12E, 0x130, hardhats, blades, None, None)
    c.way(0x12F, 0x135, blocks, beetles, None, None)
    c.way(0x130, 0x131, blades, torches, None, None)
    c.way(0x131, 0x132, torches, stalfos, None, None)
    c.way(0x131, 0x136, torches, entrance, None, None)
    c.way(0x132, 0x133, stalfos, statues, None, None)
    c.way(0x132, 0x137, stalfos, goriya, None, None)
    c.way(0x133, 0x134, statues, mimics, None, None)
    c.way(0x133, 0x138, statues, locked, None, None)
    c.way(0x134, 0x135, mimics, beetles, None, None)
    c.way(0x134, 0x139, mimics, pits_north, None, None)
    c.way(0x138, 0x139, locked, pits, None, None)
