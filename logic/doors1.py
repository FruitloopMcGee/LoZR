"""Door rando in Tail Cave (doorrando.py). Its logic is in logic/dungeon1.py, but for crossed doors: cut, below."""
from logic.requirements import *
from logic.doorkinds import OPEN, KEY, BOMBABLE, DOWN

DOORWAYS = [
    (0x103, 0x104, "h", 2, 2, OPEN),
    (0x104, 0x107, "v", 4, 4, KEY),
    (0x109, 0x10F, "v", 6, 6, OPEN),
    (0x10A, 0x110, "v", 4, 4, OPEN),
    (0x10C, 0x10D, "h", 3, 3, BOMBABLE),
    (0x10F, 0x110, "h", 3, 3, KEY),
    (0x10D, 0x112, "v", 4, 4, OPEN),
    (0x112, 0x113, "h", 3, 3, OPEN),
    (0x113, 0x114, "h", 3, 3, OPEN),
    (0x113, 0x117, "v", 4, 4, OPEN),
    (0x116, 0x117, "h", 3, 3, OPEN),
    (0x115, 0x116, "h", 3, 3, OPEN),
    # Crossed doors only (ONLY_CROSSED), most of them as CUTS makes them
    (0x104, 0x105, "h", 3, 3, OPEN),
    (0x107, 0x10D, "v", 4, 4, OPEN),
    (0x108, 0x10E, "v", 4, 4, OPEN),
    (0x10B, 0x111, "v", 4, 4, OPEN),
    (0x10D, 0x10E, "h", 3, 3, OPEN),
    (0x10E, 0x10F, "h", 3, 3, OPEN),
    (0x10F, 0x114, "v", 4, 4, OPEN),
    (0x110, 0x111, "h", 3, 3, OPEN),
    (0x11D, 0x11C, "v", 4, 4, OPEN),
    (0x11C, 0x101, "v", 4, 4, OPEN),
]
ONLY_CROSSED = 10
KILL_ROOMS = (0x103, 0x109, 0x10A, 0x110, 0x112, 0x114, 0x115, 0x116)
ORIGINAL_KILL_ROOMS = (0x112, 0x115)
# Crossed doors: these lead elsewhere, or are a wall
MOVES = [doorway[:2] for doorway in DOORWAYS]
# The game's map of it, and the rooms that stay together: the boss's with the ones before and behind it and the cave that Link falls into
# from there, the ledge from the key block in 0x109 to the chest in 0x108, a side-view passage
LAYOUT = """
    .. .. .. .. .. 18 19 ..
    .. .. .. .. .. 1A 1B ..
    .. .. .. .. .. .. 02 ..
    .. 03 04 05 .. .. 06 ..
    1D .. 07 08 09 0A 0B ..
    1C 0C 0D 0E 0F 10 11 ..
    01 .. 12 13 14 .. .. ..
    .. 15 16 17 .. .. .. ..
"""
BLOCKS = [(0x106, 0x102, 0x10B, 0x11A, 0x11B), (0x109, 0x108), (0x118, 0x119)]
# What closes the other ways between two blocks (see logic/doors8.py): the big hall in the middle is six rooms
CUTS = [
    (0x101, ((1, 0, 0x25), (2, 0, 0x21), (3, 0, 0x21), (4, 0, 0xF4), (6, 0, 0x21), (7, 0, 0x26), (1, 3, 0x23), (7, 3, 0x24),
             *((x, y, tile) for y in (1, 2) for x, tile in ((1, 0x23), (7, 0x24))),
             *((x, y, 0x0D) for y in (1, 2, 3) for x in range(2, 7)))),
    (0x104, ((3, 5, 0x0D), (9, 0, 0x26), (9, 1, 0x24), (9, 2, 0x24), (9, 3, 0xF7), (9, 5, 0x24), (9, 6, 0x24), (9, 7, 0x28))),  # a gap in the rail
    (0x105, ((0, 0, 0x25), (0, 1, 0x23), (0, 2, 0x23), (0, 3, 0xF6), (0, 5, 0x23), (0, 6, 0x23), (0, 7, 0x27))),
    (0x107, (*((x, y, 0x03) for x in (8, 9) for y in range(4)), (8, 4, 0x26), (9, 4, 0x03), (8, 5, 0x24), (9, 5, 0x03), (8, 6, 0x24), (9, 6, 0x03),
             (0, 7, 0x27), (1, 7, 0x22), (2, 7, 0x22), (3, 7, 0x22), (4, 7, 0xF5), (6, 7, 0x22), (7, 7, 0x22), (8, 7, 0x28))),
    (0x108, ((0, 0, 0x25), *((x, 0, 0x21) for x in range(1, 10)), (0, 1, 0x23), (0, 2, 0x23), (0, 3, 0x23), (0, 4, 0x25), (0, 5, 0x23), (0, 6, 0x27),
             (1, 7, 0x27), (2, 7, 0x22), (3, 7, 0x22), (4, 7, 0xF5), (6, 7, 0x22), (7, 7, 0x22), (8, 7, 0x22), (9, 7, 0x28), (8, 5, 0x0D))),
    (0x109, ((0, 0, 0x21), (1, 0, 0x21), (2, 0, 0x21), (3, 0, 0x21), (5, 7, 0x22), (6, 7, 0xF5), (8, 7, 0x22), (9, 7, 0x28))),
    (0x10C, ((7, 5, 0x0F), (8, 5, 0x0F), (7, 6, 0x0F), (8, 6, 0x0F))),  # a corner without pits
    (0x10D, ((2, 4, 0x0D), (0, 0, 0x25), (1, 0, 0x21), (2, 0, 0x21), (3, 0, 0x21), (4, 0, 0xF4), (6, 0, 0x21), (7, 0, 0x21), (8, 0, 0x26), (9, 1, 0x26), (9, 2, 0x24),
             (9, 3, 0xF7), (9, 5, 0x24), (9, 6, 0x24), (9, 7, 0x28))),  # (floor beside the statues: the left door had its way round by 0x107)
    (0x10E, ((1, 0, 0x25), (2, 0, 0x21), (3, 0, 0x21), (4, 0, 0xF4), (6, 0, 0x21), (7, 0, 0x21), (8, 0, 0x21), (9, 0, 0x26), (0, 1, 0x25),
             (0, 2, 0x23), (0, 3, 0xF6), (0, 5, 0x23), (0, 6, 0x23), (0, 7, 0x27), (9, 1, 0x24), (9, 2, 0x24), (9, 3, 0xF7), (9, 5, 0x24), (9, 6, 0x24), (9, 7, 0x28))),
    (0x10F, ((6, 0, 0xF4), (8, 0, 0x21), (9, 0, 0x26), (0, 1, 0x23), (0, 2, 0x23), (0, 3, 0xF6), (0, 5, 0x23), (0, 6, 0x23), (1, 3, 0x0D),
             (4, 7, 0xF5))),  # (a gap in the blocks: from the left door to the upper one)
    (0x114, ((4, 0, 0xF4),)),
    (0x11C, ((3, 0, 0x25), (4, 0, 0xF4), (6, 0, 0x26), *((x, y, tile) for y in range(1, 7) for x, tile in ((3, 0x23), (4, 0x0D), (5, 0x0D), (6, 0x24))),
             (3, 7, 0x27), (4, 7, 0xF5), (6, 7, 0x28))),
    (0x11D, ((3, 7, 0x22), (4, 7, 0xF5), (6, 7, 0x22))),
]
WALLS = []
ENTRANCE, BOSS = 0x117, 0x106
STAIRS = [((0x118, 0x119), (0x101, DOWN, "D1 Passage Exit"), (0x103, DOWN, "D1 Passage Spawn"))]
# New stairs (doorrando.Doors.new_stairs): {room: [(x, y, the place in the logic there)]}: free floor in a corner, where nobody has to go (see
# logic/doors3.py). Not here: the rooms of the boss and the miniboss, 0x110 (two sparks), 0x112, 0x116 (cracked floor, pits), the corridor 0x11C
SPOTS = {
    0x101: [(2, 1, "D1 Passage Exit"), (6, 1, "D1 Passage Exit")],
    0x103: [(3, 6, "D1 Spiked Beetle Room")],
    0x104: [(2, 1, "D1 North Room"), (8, 6, "D1 North Room")],
    0x105: [(1, 6, "D1 Block Room")],
    0x107: [(2, 6, "D1 Spike Trap Room"), (3, 1, "D1 Spike Trap Room")],
    0x108: [(1, 1, "D1 Fenced Area"), (8, 6, "D1 Lower Pit Room")],
    0x109: [(8, 6, "D1 Hardhat Ledge"), (1, 6, "D1 Before Key Block")],
    0x10A: [(1, 5, "D1 Three Of A Kind Room"), (8, 5, "D1 Three Of A Kind Room")],
    0x10B: [(2, 3, "D1 After Miniboss"), (7, 3, "D1 After Miniboss")],
    0x10C: [(8, 6, "Bombable Wall Room")],
    0x10D: [(1, 1, "D1 Mini Moldorm Room")],
    0x10E: [(8, 1, "D1 Middle Room"), (1, 6, "D1 Middle Room")],
    0x10F: [(1, 6, "D1 Main Area"), (8, 1, "D1 Main Area")],
    0x113: [(1, 1, "D1 Button Room"), (8, 5, "D1 Button Room")],
    0x114: [(8, 6, "D1 Stalfos Room")],
    0x115: [(2, 6, "D1 Hiding Gel Room")],
    0x117: [(8, 2, "D1 Entrance"), (2, 1, "D1 Entrance")],
    0x11D: [(2, 6, "D1 Feather Room"), (7, 6, "D1 Feather Room")],
}
STAIRS_AT = {0x101: (4, 5), 0x103: (8, 1)}  # (in cells of 16x16)
TOGETHER = []
SWITCHES = []
TO_ENTRANCE = ("D1 Miniboss",)
LOCK_ROOMS = (0x109,)
OTHER_LOCKS = 1  # the key block
MAX_LOCKS = 5


def cut(c, options, r):
    """Crossed doors only: the dungeon's own logic in the blocks of rooms it falls into (BLOCKS), with the walls and the new ways of CUTS"""
    enemy = r.enemy_requirements
    c.kills = {
        0x103: enemy["SPIKED_BEETLE"], 0x109: enemy["HARDHAT_BEETLE"], 0x10A: enemy["THREE_OF_A_KIND"], 0x110: enemy["STALFOS_EVASIVE"], 0x112: enemy["KEESE"],
        0x114: AND(enemy["STALFOS_EVASIVE"], enemy["KEESE"]), 0x115: enemy["HIDING_ZOL"], 0x116: OR(enemy["HARDHAT_BEETLE"], r.push_hardhat),
    }
    entrance, cracked_pits, main, north, beetles = "D1 Entrance", "D1 Cracked Pit Room", "D1 Main Area", "D1 North Room", "D1 Spiked Beetle Room"
    keyblock, fenced, bomb_room, feather, east = "D1 Before Key Block", "D1 Fenced Area", "Bombable Wall Room", "D1 Feather Room", "D1 East Area"
    miniboss, fourblade = "D1 Miniboss", "D1 After Miniboss"
    glitched, hell = options.logic in ("glitched", "hell"), options.logic == "hell"
    # places that span rooms: the first name keeps 0x117, 0x10F, 0x104, 0x11D, 0x110
    hardhats = c.split(entrance, "D1 Hardhat Room", ["0x116"])
    gels = c.split(entrance, "D1 Hiding Gel Room", ["0x115"])
    button = c.split(entrance, "D1 Button Room", ["0x113"])
    stalfos = c.split(entrance, "D1 Stalfos Room", ["0x114"])
    moldorms = c.split(main, "D1 Mini Moldorm Room", ["0x10D"])
    crystal_door = c.split(moldorms, "D1 Mini Moldorm Room, South Doorway", [])  # below the crystals
    hall = c.split(main, "D1 Middle Room", ["0x10E"])
    keese = c.split(main, "D1 Spike Trap Room", [])                        # 0x107
    pit = c.split(main, "D1 Lower Pit Room", [])                           # 0x108, below its ledge
    ledge = c.split(main, "D1 Hardhat Ledge", [keyblock] + ([fenced] if glitched else []))  # 0x109, from the door to the pit
    blocks = c.split(north, "D1 Block Room", [])                           # 0x105
    chest_room = c.split(east, "D1 Three Of A Kind Room", c.checks(0x10A))
    over_pit = c.split(east, "D1 East Ledge", [miniboss])                  # 0x110, from the pit to the miniboss's door
    corridor = c.split(feather, "D1 Long Corridor", [])                    # 0x11C
    passage = c.split(feather, "D1 Passage Exit", ["D1 Passage Spawn"])    # 0x101
    crossing, _ = c.drop(over_pit, miniboss)                               # (what the pit takes)
    beaten, _ = c.drop(miniboss, fourblade)

    c.apart({
        entrance: 0x117, hardhats: 0x116, gels: 0x115, button: 0x113, stalfos: 0x114, cracked_pits: 0x112, main: 0x10F, moldorms: 0x10D, crystal_door: 0x10D, hall: 0x10E,
        keese: 0x107, pit: 0x108, ledge: 0x109, keyblock: 0x109, fenced: 0x108, bomb_room: 0x10C, north: 0x104, blocks: 0x105, beetles: 0x103,
        "D1 Passage Spawn": 0x103, passage: 0x101, corridor: 0x11C, feather: 0x11D, east: 0x110, over_pit: 0x110, chest_room: 0x10A, miniboss: 0x111,
        fourblade: 0x10B, "D1 Boss Room": 0x106, "D1 Boss Basement": 0x11A, "D1 Instrument Room": 0x102,
    })
    c[east].connect(over_pit, crossing)
    moldorms.connect(crystal_door, SWORD if options.bowwow == "normal" else FEATHER)  # (the crystals are pits in good boy mode)

    c.way(0x103, 0x104, beetles, north, None, None)
    c.way(0x104, 0x107, north, keese, None, None)
    c.way(0x109, 0x10F, ledge, main, None, None)
    c.way(0x10A, 0x110, chest_room, east, None, None)
    c.way(0x10C, 0x10D, bomb_room, moldorms, None, None)
    c.way(0x10F, 0x110, main, east, None, None)
    c.way(0x10D, 0x112, crystal_door, cracked_pits, None, None)
    c.way(0x112, 0x113, cracked_pits, button, None, None)
    c.way(0x113, 0x114, button, stalfos, None, None)
    c.way(0x113, 0x117, button, entrance, None, None)
    c.way(0x116, 0x117, hardhats, entrance, None, None)
    c.way(0x115, 0x116, gels, hardhats, None, None)
    c.way(0x104, 0x105, north, blocks, None, None)
    c.way(0x107, 0x10D, keese, moldorms, None, None)
    c.way(0x108, 0x10E, pit, hall, None, None)
    c.way(0x111, 0x10B, miniboss, fourblade, None, None, puzzle=beaten)
    c.way(0x10D, 0x10E, moldorms, hall, None, None)
    c.way(0x10E, 0x10F, hall, main, None, None)
    c.way(0x10F, 0x114, main, stalfos, None, None)
    c.way(0x111, 0x110, miniboss, over_pit, None, None, puzzle=beaten)
    c.way(0x11D, 0x11C, feather, corridor, None, None)
    c.way(0x11C, 0x101, corridor, passage, None, None)
    c.lock(keyblock, fenced, keys=3)
    # the parts of a room that no doorway leads to
    c.room(0x103, "D1 Passage Spawn")
    c.room(0x108, fenced)
    c.room(0x109, keyblock)
    c.room(0x110, east)
