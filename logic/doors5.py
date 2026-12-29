"""Door rando in Catfish's Maw (doorrando.py)."""
from logic.requirements import *
from logic.doorkinds import OPEN, KEY, DOWN

DOORWAYS = [
    (0x187, 0x188, "h", 3, 3, OPEN),
    (0x187, 0x18D, "v", 2, 2, OPEN),
    (0x189, 0x18A, "h", 5, 5, OPEN),
    (0x18A, 0x18B, "h", 5, 5, OPEN),
    (0x18D, 0x190, "v", 2, 2, OPEN),
    (0x190, 0x191, "h", 3, 3, OPEN),
    (0x191, 0x196, "v", 3, 3, OPEN),
    (0x194, 0x199, "v", 2, 2, OPEN),
    (0x197, 0x198, "h", 5, 5, OPEN),
    (0x199, 0x19C, "v", 4, 4, OPEN),
    (0x19B, 0x19C, "h", 3, 3, OPEN),
    (0x19D, 0x19F, "v", 4, 4, KEY),
    (0x19E, 0x19F, "h", 3, 3, OPEN),
    # Crossed doors only (ONLY_CROSSED), as CUTS makes them: other ways in the game, or the shutters of a Master Stalfos room
    (0x180, 0x181, "h", 3, 3, OPEN),
    (0x183, 0x184, "h", 5, 5, OPEN),
    (0x184, 0x187, "v", 4, 4, OPEN),
    (0x188, 0x18E, "v", 4, 4, OPEN),
    (0x18E, 0x18F, "h", 3, 3, OPEN),
    (0x18E, 0x191, "v", 4, 4, OPEN),
    (0x191, 0x192, "h", 4, 4, OPEN),
    (0x193, 0x194, "h", 3, 3, OPEN),
    (0x195, 0x196, "h", 4, 4, OPEN),
    (0x195, 0x19A, "v", 4, 4, OPEN),
    (0x198, 0x199, "h", 3, 3, OPEN),
    (0x19A, 0x19D, "v", 4, 4, OPEN),
    (0x19C, 0x19D, "h", 3, 3, OPEN),
    (0x19F, 0x1A0, "h", 3, 3, OPEN),
    (0x1A0, 0x1A1, "h", 3, 3, OPEN),
]
ONLY_CROSSED = 15
NO_BOMB_WALL = ((0x188, 0x18E),)  # (a hole in the wall is one tile wide, right behind a pot, which Link cannot lift from there)
KILL_ROOMS = (0x189, 0x18A, 0x18D, 0x190, 0x19B, 0x19C, 0x19E, 0x19F)  # (0x19C and 0x19F shut in the game too, but for their open side)
# (not 0x196: the floor inside its doorway cracks: Link would come back over that hole again and again while it is shut)
ORIGINAL_KILL_ROOMS = (0x18A, 0x19C, 0x19E, 0x19F)
FLOOR = {(0x191, 0x196): ((0x196, 4, 1, 0x0D),)}  # (it cracks: Link would fall while he pushes the door)
OTHER_LOCKS = 2  # the key blocks before the miniboss and the boss
MAX_LOCKS = 4
# Crossed doors: these lead elsewhere, or are a wall: all
MOVES = [doorway[:2] for doorway in DOORWAYS]
WALLS = []
# The game's map of it, and the rooms that stay together: the boss's with the hallway and the pits before him, a side-view passage
LAYOUT = """
    .. 80 81 82 83 84 .. ..
    .. .. .. 85 86 87 88 ..
    .. 89 8A 8B 8C 8D 8E 8F
    .. .. .. .. .. 90 91 92
    A2 A3 .. 93 94 95 96 ..
    A4 A5 97 98 99 9A .. ..
    A6 A7 .. 9B 9C 9D .. ..
    A8 A9 .. .. 9E 9F A0 A1
"""
BLOCKS = [(0x182, 0x185, 0x18B, 0x18C), (0x1A2, 0x1A3), (0x1A4, 0x1A5), (0x1A6, 0x1A7), (0x1A8, 0x1A9)]
# What closes the other ways between two rooms (logic/doors8.py), and new ways instead inside a room, so that Link can leave each part of it
CUTS = [
    (0x183, ((9, 5, 0xF7),)),
    (0x187, ((4, 4, 0x0D), (5, 4, 0x0D), (9, 4, 0x0D), (9, 5, 0x2C), (3, 7, 0x0D), (4, 7, 0x2C))),
    (0x188, ((0, 4, 0x0D), (0, 5, 0x2B), (7, 5, 0xB0), (8, 5, 0xB0), (6, 6, 0x0D), (7, 6, 0x0D), (8, 6, 0x0D), (0, 7, 0x27), (1, 7, 0x22),
              (2, 7, 0x22), (3, 7, 0x2B), (6, 7, 0x2C), (7, 7, 0x22), (8, 7, 0x22), (9, 7, 0x28))),
    (0x18C, ((7, 6, 0x0D),)),
    (0x18D, ((3, 0, 0x0D), (4, 0, 0x2A), (4, 3, 0x0D), (5, 3, 0x0D), (6, 3, 0x0D), (4, 4, 0x0D), (5, 4, 0x0D), (6, 4, 0x0D), (4, 5, 0x0D),
              (5, 5, 0x0D), (6, 5, 0xBE), (2, 7, 0x0D), (3, 7, 0x0D), (4, 7, 0x2C))),
    (0x18E, ((0, 0, 0x25), (1, 0, 0x21), (2, 0, 0x21), (3, 0, 0x29), (6, 0, 0x2A), (7, 0, 0x21), (8, 0, 0x21), (9, 0, 0x26), (9, 1, 0x24),
              (9, 2, 0x24), (8, 3, 0x0D), (9, 3, 0xF7), (8, 4, 0x0D), (9, 5, 0x24), (9, 6, 0x24))),
    (0x18F, ((0, 0, 0x25), (0, 1, 0x23), (1, 1, 0xA6), (2, 1, 0x0D), (0, 2, 0x23), (2, 2, 0x0D), (0, 3, 0xF6), (1, 3, 0x0D), (0, 5, 0x23),
              (0, 6, 0x23))),
    (0x190, ((2, 0, 0x0D), (3, 0, 0x0D), (4, 0, 0x2A))),
    (0x191, ((4, 4, 0x0F),)),
    (0x193, ((9, 1, 0x24), (9, 2, 0x24), (9, 3, 0xF3), (9, 5, 0x24), (9, 6, 0x24), (9, 7, 0x28))),
    (0x194, ((0, 1, 0x23), (0, 2, 0x23), (0, 3, 0xF6), (1, 3, 0x0D), (1, 4, 0x0D), (0, 5, 0x23), (1, 5, 0x0D), (0, 6, 0x23), (1, 6, 0x0D),
              (0, 7, 0x27), (2, 7, 0xF5), (6, 7, 0x22), (7, 7, 0x22), (8, 7, 0x22), (9, 7, 0x28))),
    (0x196, ((4, 1, 0x0D),)),
    (0x197, ((9, 1, 0x24), (9, 2, 0x24), (9, 3, 0x24), (9, 5, 0xF7))),
    (0x198, ((0, 1, 0x23), (0, 2, 0x23), (0, 3, 0x23), (3, 3, 0xAE), (5, 3, 0xAE), (7, 3, 0xAE), (9, 3, 0x0D), (3, 4, 0x0D), (5, 4, 0x0D),
              (7, 4, 0x0D), (0, 5, 0xF6))),
    (0x199, ((2, 0, 0xF4), (6, 0, 0x21), (7, 0, 0x21), (8, 0, 0x21), (9, 0, 0x26), (0, 2, 0x23), (0, 3, 0xF6), (0, 5, 0x23))),
    (0x19A, ((0, 7, 0x27), (1, 7, 0x22), (2, 7, 0x22), (3, 7, 0x2B), (5, 7, 0x0D), (6, 7, 0x2C), (7, 7, 0x22), (8, 7, 0x22), (9, 7, 0x28))),
    (0x19C, ((9, 0, 0x26), (9, 1, 0x24), (9, 2, 0x24), (9, 3, 0xF7), (9, 5, 0x24), (9, 6, 0x24), (9, 7, 0x28))),
    (0x19D, ((0, 0, 0x25), (1, 0, 0x21), (2, 0, 0x21), (3, 0, 0x29), (5, 0, 0x0D), (6, 0, 0x2A), (7, 0, 0x21), (8, 0, 0x21), (9, 0, 0x26),
              (0, 1, 0x23), (4, 1, 0x0D), (0, 2, 0x23), (0, 3, 0xF6), (0, 5, 0x23), (0, 6, 0x23), (0, 7, 0x27))),
    (0x19F, ((9, 0, 0x26), (9, 1, 0x24), (9, 2, 0x24), (9, 3, 0xF7), (9, 5, 0x24))),
    (0x1A0, ((0, 0, 0x25), (0, 1, 0x23), (1, 1, 0xA6), (2, 1, 0x0D), (0, 2, 0x23), (2, 2, 0x0D), (8, 2, 0xA6), (0, 3, 0xF6), (1, 3, 0x0D),
              (8, 3, 0x0D), (9, 3, 0xF7), (0, 5, 0x23), (9, 5, 0x24), (9, 6, 0x24), (9, 7, 0x28))),
    (0x1A1, ((0, 3, 0xF6), (0, 5, 0x23), (0, 6, 0x23), (0, 7, 0x27))),
]
ENTRANCE, BOSS = 0x1A1, 0x185
STAIRS = [
    ((0x1A2, 0x1A3), (0x186, DOWN, "D5 Bridge Room Entrance"), (0x18D, DOWN, "D5 Water Passage Entrance")),
    ((0x1A4, 0x1A5), (0x18C, DOWN, "D5 Before Boss Keyblock"), (0x194, DOWN, "D5 After Miniboss")),
    ((0x1A6, 0x1A7), (0x189, DOWN, "D5 Fireball Torches Room"), (0x196, DOWN, "D5 South of Crossroads")),
    ((0x1A8, 0x1A9), (0x181, DOWN, "D5 Crystal Room Entrance"), (0x19E, DOWN, "D5 Room West of Entrance")),
]
# New stairs, as in logic/doors3.py. Not here: the boss's room and the one behind it, the miniboss's, those with no such floor (sparks that run along
# the walls: 0x187 0x18F's part by the doorway, 0x191 0x19B 0x19E 0x1A0; what flies about in 0x18A; the spike traps of 0x190)
SPOTS = {
    0x180: [(1, 5, "D5 Master Stalfos 4")],
    0x181: [(1, 1, "D5 Crystal Room"), (1, 6, "D5 Crystal Room")],
    0x183: [(3, 6, "D5 Pot Locked Room"), (5, 1, "D5 Pot Locked Room")],
    0x184: [(2, 1, "D5 Master Stalfos 3")],
    0x186: [(1, 1, "D5 Bridge Room")],
    0x188: [(1, 2, "D5 Room by the North Ledge")],
    0x189: [(4, 6, "D5 Fireball Torches Room")],
    0x18B: [(1, 1, "D5 Before Boss")],
    0x18E: [(2, 4, "D5 North of Crossroads"), (8, 1, "D5 1st Ledge")],
    0x18F: [(7, 4, "D5 East Ledge")],
    0x192: [(1, 6, "D5 Master Stalfos 2")],
    0x194: [(8, 6, "D5 Before Miniboss"), (1, 1, "D5 Before Miniboss")],
    0x195: [(1, 6, "D5 Master Stalfos 1")],
    0x196: [(1, 1, "D5 South of Crossroads")],
    0x197: [(4, 6, "D5 Pot Column Room")],
    0x198: [(1, 1, "D5 After Blade Trap")],
    0x199: [(1, 1, "D5 Fireball Statue Room"), (5, 2, "D5 Fireball Statue Room")],
    0x19A: [(8, 1, "D5 Room Below Master Stalfos"), (1, 1, "D5 Room Below Master Stalfos")],
    0x19C: [(6, 3, "D5 Iron Masks Room")],
    0x19D: [(1, 1, "D5 Crystal River Area"), (8, 1, "D5 Crystal River Area")],
    0x19F: [(8, 6, "D5 River Statues Room"), (1, 1, "D5 River Statues Room")],
    0x1A1: [(8, 6, "D5 Entrance"), (1, 1, "D5 Entrance"), (8, 1, "D5 Entrance")],
}
STAIRS_AT = {0x181: (8, 6), 0x186: (8, 1), 0x189: (1, 1), 0x18C: (7, 5), 0x18D: (6, 5), 0x194: (7, 1), 0x196: (8, 4), 0x19E: (2, 2)}  # (in cells of 16x16)
TOGETHER = [(0x195, 0x192, 0x184, 0x180)]  # the Master Stalfos goes from room to room: the first and the second in any order, then the others
SWITCHES = []
TO_ENTRANCE = ("D5 Miniboss Room",)
LOCK_ROOMS = (0x18C,)  # (crossed: not the key block before the miniboss)


def cut(c, options, r):
    enemy = r.enemy_requirements
    c.kills = {
        0x189: AND(enemy["MOBLIN"], enemy["MOBLIN_SWORD"]), 0x18A: enemy["STAR"], 0x18D: enemy["TEKTITE"], 0x190: AND(enemy["STAR"], enemy["MOBLIN_SWORD"]),
        0x19B: enemy["IRON_MASK"], 0x19C: enemy["IRON_MASK"], 0x19E: enemy["IRON_MASK"],
        0x19F: AND(enemy["KEESE"], enemy["IRON_MASK"]),
    }
    if c.number in c.doors.links:
        return _cutCrossed(c, r)
    hard = options.logic in ('hard', 'glitched', 'hell')
    # places that span rooms: the first name keeps 0x19D (with 0x19C and 0x19A), 0x196, 0x190, 0x188 (with 0x18E)
    entrance, crystals, statues, before_miniboss = "D5 Entrance", "D5 Crystal River Area", "D5 Fireball Statue Room", "D5 Before Miniboss"
    chest, west, north, zol = "D5 South of Crossroads", "D5 West of Crossroads", "D5 North of Crossroads", "D5 Zol Above Water Defeated"
    ledge = ["D5 Hookshot Tile"] if hard else []
    south_arm = c.split(chest, "D5 Crossroads South Arm", [north, west, "D5 Master Stalfos 2"] + ledge)  # 0x191, south of the block
    north_arm = c.split(south_arm, "D5 Crossroads North Arm", [north, "D5 Master Stalfos 2"] + ledge)  # 0x191, north of the block, with the button
    water = c.split(west, "D5 Water Passage Room", ["D5 Water Passage Entrance"])  # 0x18D
    above = c.split(west, "D5 Zol Above Water Room", [zol, north])  # 0x187, southwest of the pots
    sparks = c.split(north, "D5 Zol Room by the Pots", [above, "D5 Master Stalfos 3"] + ([zol] if hard else []))  # 0x187, northeast of the pots

    c.way(0x187, 0x188, sparks, north, None, None)
    c.way(0x187, 0x18D, above, water, None, None)
    c.way(0x189, 0x18A, "D5 Fireball Torches Room", "D5 Star Owl Room", None, None)
    c.way(0x18A, 0x18B, "D5 Star Owl Room", "D5 Spark Hallway", None, None)
    c.way(0x18D, 0x190, water, west, None, None)
    # The block in the middle of the crossroads goes one step, away from Link, and is back once he was in another room: from the south to the
    # north he has to go through the west doorway (or the Master Stalfos room, that the button in the north opens)
    c.drop(south_arm, west)
    for arm in (south_arm, north_arm):
        c.through(0x191, 0x190, arm, west, None)
        c.through(0x190, 0x191, west, arm, None)
    c.way(0x191, 0x196, south_arm, chest, None, None)
    # Two shutters nothing in their rooms opens: only a way in. (Places of their own: there is another way beside each)
    arrows = c.split(before_miniboss, "D5 Before Miniboss South Doorway", [])  # 0x194
    arrows.connect(c[before_miniboss])
    c.through(0x194, 0x199, arrows, statues, None)
    c.through(0x199, 0x194, statues, arrows, None, puzzle=False)
    pots = c.split("D5 Pot Column Room", "D5 Pot Column Room Doorway", [])  # 0x197
    pots.connect(c["D5 Pot Column Room"])
    _, over_pits = c.drop("D5 Pot Column Room", "D5 After Blade Trap")
    c["D5 After Blade Trap"].connect(c["D5 Pot Column Room"], over_pits, back=False)  # (the north way)
    c.through(0x197, 0x198, pots, "D5 After Blade Trap", None)
    c.through(0x198, 0x197, "D5 After Blade Trap", pots, None, puzzle=False)
    c.way(0x199, 0x19C, statues, crystals, None, None)
    c.way(0x19B, 0x19C, "D5 Messy Room", crystals, None, None)
    c.way(0x19D, 0x19F, crystals, entrance, None, None, keys=1)
    c.way(0x19E, 0x19F, "D5 Room West of Entrance", entrance, None, None)

    miniboss, stairs = c["D5 Miniboss Room"], c["D5 After Miniboss"]
    c.lock(before_miniboss, miniboss, None, None, keys=2)
    c.lock("D5 Before Boss Keyblock", "D5 After Boss Keyblock", None, None, keys=3)
    if options.logic == 'hell':
        # one of the ways past the push block needs the key block open
        _, back = c.drop(before_miniboss, stairs)
        c[before_miniboss].connect(stairs, OR(r.hookshot_clip_wall, AND(r.sideways_block_push, r.pot)), back=back)
        block = c.split(before_miniboss, "D5 Miniboss Keyblock Open", [])
        c.locks.append(((before_miniboss, miniboss), c[before_miniboss], block, None, 3))
        block.connect(stairs, r.super_bump, back=False)


def _cutCrossed(c, r):
    """The dungeon in the blocks of rooms it falls into (BLOCKS), with the walls and the new ways of CUTS"""
    enemy, stalfos = r.enemy_requirements, r.enemy_requirements["MASTER_STALFOS"]
    both_stalfos = AND(enemy["STALFOS_AGGRESSIVE"], enemy["STALFOS_EVASIVE"])
    entrance, compass, crystals, statues, messy = "D5 Entrance", "D5 Room West of Entrance", "D5 Crystal River Area", "D5 Fireball Statue Room", "D5 Messy Room"
    blades, pot_column, arrows, miniboss, stairs = "D5 After Blade Trap", "D5 Pot Column Room", "D5 Before Miniboss", "D5 Miniboss Room", "D5 After Miniboss"
    first, second, third, fourth = ("D5 Master Stalfos %d" % n for n in (1, 2, 3, 4))
    chest, west, north, zol = "D5 South of Crossroads", "D5 West of Crossroads", "D5 North of Crossroads", "D5 Zol Above Water Defeated"
    middle_ledge, north_ledge, east_ledge = "D5 1st Ledge", "D5 North Ledge", "D5 East Ledge"
    torches, star, sparks, pot_locked, crystal_room = "D5 Fireball Torches Room", "D5 Star Owl Room", "D5 Spark Hallway", "D5 Pot Locked Room", "D5 Crystal Room"

    # the places that span rooms: the first name keeps 0x1A1, 0x19D, 0x196, 0x190, 0x18E
    river = c.split(entrance, "D5 River Statues Room", [])                # 0x19F
    before_ledge = c.split(entrance, "D5 Room Before Entrance Ledge", [])  # 0x1A0
    masks = c.split(crystals, "D5 Iron Masks Room", [])                   # 0x19C
    guards = c.split(crystals, "D5 Room Below Master Stalfos", c.checks(0x19A))  # 0x19A
    crossroads = c.split(chest, "D5 Crossroads", [])                      # 0x191
    water = c.split(west, "D5 Water Passage Room", [])                    # 0x18D
    south_pits, _ = c.drop(chest, north)
    ledge_door = c.split(chest, "D5 South of the Pits", [])               # 0x18E, below the pits
    zols = c.split(west, "D5 Zol Room by the Pots", [zol])                # 0x187
    by_ledge = c.split(north, "D5 Room by the North Ledge", [north_ledge])  # 0x188
    pots_door = c.split(by_ledge, "D5 Room by the North Ledge, South Doorway", [])  # 0x188
    below_ledge = c.split(east_ledge, "D5 Room Below the East Ledge", [])  # 0x18F
    pot_door = c.split(pot_locked, "D5 Pot Locked Room Doorway", [])      # 0x183
    beaten, _ = c.drop(miniboss, stairs)

    c.apart({
        entrance: 0x1A1, river: 0x19F, before_ledge: 0x1A0, "D5 Entrance Ledge": 0x1A0, compass: 0x19E, "D5 Crystal Room Entrance": 0x181,
        crystal_room: 0x181, fourth: 0x180, crystals: 0x19D, masks: 0x19C, guards: 0x19A, messy: 0x19B, statues: 0x199, blades: 0x198, pot_column: 0x197,
        arrows: 0x194, stairs: 0x194, miniboss: 0x193, "D5 Before Boss Keyblock": 0x18C, "D5 After Boss Keyblock": 0x18C, "D5 Before Boss": 0x18B,
        first: 0x195, first + " Victory": 0x195, chest: 0x196, crossroads: 0x191, ledge_door: 0x18E, torches: 0x189, star: 0x18A, sparks: 0x18B,
        north: 0x18E, "D5 Hookshot Tile": None, middle_ledge: 0x18E, by_ledge: 0x188, pots_door: 0x188, north_ledge: 0x188, below_ledge: 0x18F, east_ledge: 0x18F,
        second: 0x192, second + " Victory": 0x192, west: 0x190, water: 0x18D, zols: 0x187, zol: 0x187, "D5 Water Passage Entrance": 0x18D,
        "D5 Bridge Room Entrance": 0x186, "D5 Bridge Room": 0x186, third: 0x184, third + " Victory": 0x184, pot_locked: 0x183, pot_door: 0x183,
        "D5 Boss Room": 0x185, "D5 Instrument Room": 0x182, fourth + " Victory": 0x180,
    })

    # inside the rooms
    before_ledge.connect(c["D5 Entrance Ledge"], HOOKSHOT)
    below_ledge.connect(c[east_ledge], HOOKSHOT)
    by_ledge.connect(pots_door)  # (NO_BOMB_WALL)
    c[north].connect(ledge_door, FEATHER, back=south_pits)
    c[north].connect(c[middle_ledge], OR(FEATHER, HOOKSHOT))
    c[crystal_room].connect(c["D5 Crystal Room Entrance"], SWORD)
    c.drop(arrows, stairs)
    c[arrows].connect(c[stairs])
    water.connect(c["D5 Water Passage Entrance"])
    pot_door.connect(c[pot_locked], r.pot)
    c[sparks].connect(c["D5 Before Boss Keyblock"])
    c.lock("D5 Before Boss Keyblock", "D5 After Boss Keyblock", None, None, keys=3)

    # the doorways
    c.through(0x180, 0x181, fourth, crystal_room, None, puzzle=stalfos)
    c.through(0x181, 0x180, crystal_room, fourth, None)
    c.through(0x183, 0x184, pot_door, third, None)
    c.through(0x184, 0x183, third, pot_door, None, puzzle=stalfos)
    c.through(0x184, 0x187, third, zols, None, puzzle=stalfos)
    c.through(0x187, 0x184, zols, third, None, puzzle=AND("D5_ZOL_CLEAR", enemy["HIDING_ZOL"]))
    c.way(0x187, 0x188, zols, by_ledge, None, None)
    c.way(0x187, 0x18D, zols, water, None, None)
    c.way(0x188, 0x18E, pots_door, north, None, None)
    c.way(0x189, 0x18A, torches, star, None, None)
    c.way(0x18A, 0x18B, star, sparks, None, None)
    c.way(0x18D, 0x190, water, west, None, None)
    c.way(0x18E, 0x18F, middle_ledge, below_ledge, None, None)
    c.way(0x18E, 0x191, ledge_door, crossroads, None, None)
    c.way(0x190, 0x191, west, crossroads, None, None)
    c.through(0x191, 0x192, crossroads, second, None)
    c.through(0x192, 0x191, second, crossroads, None, puzzle=stalfos)
    c.way(0x191, 0x196, crossroads, chest, None, None)
    c.through(0x193, 0x194, miniboss, arrows, None, puzzle=beaten)
    c.through(0x194, 0x193, arrows, miniboss, None)
    c.way(0x194, 0x199, arrows, statues, None, None)
    c.through(0x195, 0x196, first, chest, None, puzzle=stalfos)
    c.through(0x196, 0x195, chest, first, None)
    c.through(0x195, 0x19A, first, guards, None, puzzle=stalfos)
    c.through(0x19A, 0x195, guards, first, None, puzzle=both_stalfos)
    c.way(0x197, 0x198, pot_column, blades, None, None)
    c.way(0x198, 0x199, blades, statues, None, None)
    c.way(0x199, 0x19C, statues, masks, None, None)
    c.way(0x19A, 0x19D, guards, crystals, None, None)
    c.way(0x19B, 0x19C, messy, masks, None, None)
    c.way(0x19C, 0x19D, masks, crystals, None, None)
    c.way(0x19D, 0x19F, crystals, river, None, None)
    c.way(0x19E, 0x19F, compass, river, None, None)
    c.way(0x19F, 0x1A0, river, before_ledge, None, None)
    c.way(0x1A0, 0x1A1, before_ledge, entrance, None, None)
