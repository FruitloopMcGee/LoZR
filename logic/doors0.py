"""Door rando in the Color Dungeon (doorrando.py)."""
from logic.location import Location
from logic.requirements import *
from logic.doorkinds import OPEN, KEY, BOMBABLE

DOORWAYS = [
    (0x304, 0x305, "h", 3, 3, KEY),
    (0x305, 0x30A, "v", 4, 4, OPEN),
    (0x306, 0x307, "h", 3, 3, OPEN),
    (0x306, 0x30B, "v", 4, 4, OPEN),
    (0x308, 0x309, "h", 3, 3, OPEN),
    (0x308, 0x30D, "v", 4, 4, OPEN),
    (0x30A, 0x30B, "h", 3, 3, OPEN),
    (0x30D, 0x311, "v", 4, 4, OPEN),
    (0x30E, 0x30F, "h", 3, 3, OPEN),
    (0x30F, 0x310, "h", 3, 3, OPEN),
    (0x30F, 0x313, "v", 4, 4, BOMBABLE),
    (0x310, 0x311, "h", 3, 3, OPEN),
    (0x311, 0x315, "v", 4, 4, OPEN),
    (0x314, 0x315, "h", 3, 3, OPEN),
    # Crossed doors only (ONLY_CROSSED): the ways to and from the two minibosses, the one way door of 0x314, the entrance's
    (0x302, 0x303, "h", 3, 3, OPEN),
    (0x303, 0x309, "v", 4, 4, KEY),
    (0x30B, 0x30C, "h", 3, 3, OPEN),
    (0x30C, 0x310, "v", 4, 4, KEY),
    (0x30E, 0x312, "v", 4, 4, OPEN),
    (0x310, 0x314, "v", 4, 4, OPEN),
]
ONLY_CROSSED = 6
KILL_ROOMS = (0x305, 0x306, 0x307, 0x309, 0x30E, 0x311, 0x315)
ORIGINAL_KILL_ROOMS = (0x309, 0x30E, 0x315)
# Crossed doors: these lead elsewhere, or are a wall
MOVES = [doorway[:2] for doorway in DOORWAYS]
# The game's map of it, and the rooms that stay together: the boss's with the ones before and behind it
LAYOUT = """
    .. .. .. .. .. .. .. ..
    .. .. .. .. .. .. .. ..
    .. .. .. .. .. .. .. ..
    .. 00 01 .. .. 02 03 ..
    .. 04 05 06 07 08 09 ..
    .. .. 0A 0B 0C 0D .. ..
    .. .. 0E 0F 10 11 .. ..
    .. .. 12 13 14 15 .. ..
"""
BLOCKS = [(0x300, 0x301, 0x304)]
CUTS = [
    (0x303, ((4, 7, 0xED),)),  # locked on both sides, as any other
    (0x30B, ((7, 1, 0x0D),)),  # a corner without a pit
    (0x30C, ((4, 7, 0xED),)),
    (0x310, ((4, 7, 0xF5),)),
    (0x314, ((4, 0, 0xF4), (9, 3, 0xF7))),  # (nothing in there opens its shutter)
]
WALLS = []
ENTRANCE, BOSS = 0x312, 0x300
STAIRS = []
# New stairs (doorrando.Doors.new_stairs): {room: [(x, y, the place in the logic there)]}: free floor in a corner, where nobody has to go (see
# logic/doors3.py). Not here: the rooms of the boss and the minibosses, the one behind the boss
SPOTS = {
    0x302: [(1, 6, "D0 Nightmare Chest Room")],
    0x304: [(8, 1, "D0 Room Before Boss"), (6, 1, "D0 Outside Boss Door")],
    0x305: [(5, 1, "D0 Four Zol Room")],
    0x306: [(1, 1, "D0 Bullshit Room")],
    0x307: [(8, 1, "D0 Four Karakoro Room"), (1, 6, "D0 Four Karakoro Room")],
    0x308: [(1, 2, "D0 Four Orbs Room"), (8, 5, "D0 Four Orbs Room")],
    0x309: [(1, 1, "D0 North Camo Room")],
    0x30A: [(1, 5, "D0 3x3 Puzzle Room"), (2, 1, "D0 3x3 Puzzle Room")],
    0x30B: [(8, 1, "D0 Hidden Button Room")],
    0x30D: [(1, 1, "D0 Color Bridge Room"), (8, 6, "D0 Color Bridge Room")],
    0x30E: [(1, 3, "D0 First Camo Room")],
    0x30F: [(1, 1, "D0 Main Area"), (8, 6, "D0 Main Area")],
    0x310: [(1, 1, "D0 Color Floor Room"), (8, 6, "D0 Color Floor Room")],
    0x311: [(1, 6, "D0 Two Karakoro Room")],
    0x312: [(1, 2, "D0 Entrance")],
    0x313: [(1, 1, "D0 Secret Rupee Room"), (8, 6, "D0 Secret Rupee Room")],
    0x314: [(1, 1, "D0 Bone Putter Room"), (8, 6, "D0 Bone Putter Room")],
    0x315: [(8, 4, "D0 Camo Pit Room")],
}
TOGETHER = []
SWITCHES = []  # (the one in 0x304 is for the blocks in there)
TO_ENTRANCE = ()
LOCK_ROOMS = ()  # (crossed: the doors to the two minibosses are doorways)
OTHER_LOCKS = 2  # the doors to the two minibosses
MAX_LOCKS = 4


def cut(c, options, r):
    enemy = r.enemy_requirements
    ghouls = AND(enemy["COLOR_GHOUL_GREEN"], enemy["COLOR_GHOUL_RED"])
    zols = AND(enemy["ZOL"], enemy["HIDING_ZOL"])
    shells = AND(POWER_BRACELET, r.attack_hookshot)  # (into the holes, as for the room's chest or key)
    two_shells = shells
    if options.logic in ('hard', 'glitched', 'hell'):
        ghouls = OR(ghouls, r.throw_pot)  # (not the zols of 0x306: they split, and the pots don't come back while Link is shut in)
        two_shells = OR(shells, r.attack_hookshot_no_bomb)
    if options.logic == 'hell':
        shells, two_shells = OR(shells, BOMB, r.shield_bump), OR(two_shells, BOMB, r.shield_bump)
    c.kills = {
        0x305: enemy["HIDING_ZOL"], 0x306: zols, 0x307: shells,
        0x309: AND(enemy["COLOR_GHOUL_GREEN"], enemy["COLOR_GHOUL_RED"], enemy["COLOR_GHOUL_BLUE"]),
        0x30E: ghouls, 0x311: two_shells, 0x315: ghouls,
    }
    if c.number in c.doors.links:
        return _cutCrossed(c, options, r)
    # places that span rooms: the first name keeps 0x30F, 0x306. (The entrance: 0x312 and 0x30E)
    entrance, main, camo, putters = "D0 Entrance", "D0 Main Area", "D0 Camo Pit Room", "D0 Bone Putter Room"
    button, north, west, zol_room = "D0 Hidden Button Room", "D0 Bullshit Room", "D0 3x3 Puzzle Room", "D0 Four Zol Room"
    floor = c.split(main, "D0 Color Floor Room", ["D0 Center Miniboss", putters])  # 0x310
    two = c.split(main, "D0 Two Karakoro Room", ["0x311", camo])  # 0x311
    bridge = c.split(main, "D0 Color Bridge Room", [])  # 0x30D
    orbs = c.split(main, "D0 Four Orbs Room", ["D0 NE Miniboss", "0x308"] + [owl for owl in ("0x308-Owl",) if owl in c.places])  # 0x308
    camo_north = c.split(orbs, "D0 North Camo Room", ["D0 NE Miniboss"])  # 0x309
    four = c.split(north, "D0 Four Karakoro Room", ["0x307"])  # 0x307
    rupees = Location("D0 Secret Rupee Room", dungeon=0)  # 0x313

    c.way(0x304, 0x305, "D0 Room Before Boss", zol_room, None, None, keys=3)
    c.way(0x306, 0x307, north, four, None, None)
    c.way(0x308, 0x309, orbs, camo_north, None, None)
    c.way(0x308, 0x30D, orbs, bridge, None, None)
    c.way(0x30D, 0x311, bridge, two, None, None)
    c.way(0x30E, 0x30F, entrance, main, None, None)
    c.way(0x30F, 0x310, main, floor, None, None)
    c.way(0x30F, 0x313, main, rupees, None, None)
    c.way(0x310, 0x311, floor, two, None, None)
    c.way(0x311, 0x315, two, camo, None, None)
    c.drop(putters, camo)
    c.through(0x315, 0x314, camo, putters, None)
    c.through(0x314, 0x315, putters, camo, None, puzzle=False)  # nothing in there opens its shutter: the way on is up
    # rooms where a puzzle opens two shutters: 0x30A (nine orbs), 0x30B (the button under the pot)
    c.drop(zol_room, west)
    c.through(0x305, 0x30A, zol_room, west, None)
    c.through(0x30A, 0x305, west, zol_room, None, puzzle=r.hit_switch_color)
    c.drop(west, button)
    c.through(0x30A, 0x30B, west, button, None, puzzle=r.hit_switch_color)
    c.through(0x30B, 0x30A, button, west, None, puzzle=POWER_BRACELET)
    c.drop(north, button)
    c.through(0x306, 0x30B, north, button, None)
    c.through(0x30B, 0x306, button, north, None, puzzle=POWER_BRACELET)
    c.lock(camo_north, "D0 NE Miniboss", None, False, keys=3)
    c.lock(floor, "D0 Center Miniboss", None, False, keys=2)


def _cutCrossed(c, options, r):
    """The dungeon in single rooms (but for BLOCKS)"""
    entrance, main, camo, putters = "D0 Entrance", "D0 Main Area", "D0 Camo Pit Room", "D0 Bone Putter Room"
    button, north, west, zol_room = "D0 Hidden Button Room", "D0 Bullshit Room", "D0 3x3 Puzzle Room", "D0 Four Zol Room"
    ne_miniboss, center_miniboss, before_boss = "D0 NE Miniboss", "D0 Center Miniboss", "D0 Room Before Boss"
    # places that span rooms: the first name keeps 0x312, 0x30F, 0x303, 0x306
    camo_first = c.split(entrance, "D0 First Camo Room", [main])  # 0x30E
    floor = c.split(main, "D0 Color Floor Room", [center_miniboss])  # 0x310
    two = c.split(main, "D0 Two Karakoro Room", ["0x311"])  # 0x311
    bridge = c.split(main, "D0 Color Bridge Room", [])  # 0x30D
    orbs = c.split(main, "D0 Four Orbs Room", c.checks(0x308))  # 0x308
    camo_north = c.split(main, "D0 North Camo Room", [ne_miniboss])  # 0x309
    chest_room = c.split(ne_miniboss, "D0 Nightmare Chest Room", ["0x302"])  # 0x302
    four = c.split(north, "D0 Four Karakoro Room", ["0x307"])  # 0x307
    rupees = c.split(main, "D0 Secret Rupee Room", [])  # 0x313
    beaten_ne, _ = c.drop(chest_room, "0x302")
    chest_room.connect(c["0x302"], back=False)
    beaten_center, _ = c.drop(center_miniboss, button)

    c.apart({
        entrance: 0x312, camo_first: 0x30E, main: 0x30F, floor: 0x310, two: 0x311, bridge: 0x30D, orbs: 0x308, camo_north: 0x309, ne_miniboss: 0x303,
        chest_room: 0x302, center_miniboss: 0x30C, button: 0x30B, north: 0x306, four: 0x307, west: 0x30A, zol_room: 0x305, before_boss: 0x304,
        "D0 Outside Boss Door": 0x304, "D0 Boss Room": 0x300, "D0 Fairy Room": 0x301, camo: 0x315, putters: 0x314, rupees: 0x313,
    })

    # by new stairs Link can come in at the boss door: back over the raised blocks (the switch is too far away)
    jump = AND(PEGASUS_BOOTS, FEATHER)
    if options.logic in ('hard', 'glitched', 'hell'):
        jump = OR(jump, r.tight_jump)
    c["D0 Outside Boss Door"].connect(c[before_boss], jump, back=False)

    c.way(0x304, 0x305, before_boss, zol_room, None, None)
    c.way(0x306, 0x307, north, four, None, None)
    c.way(0x308, 0x309, orbs, camo_north, None, None)
    c.way(0x308, 0x30D, orbs, bridge, None, None)
    c.way(0x30D, 0x311, bridge, two, None, None)
    c.way(0x30E, 0x30F, camo_first, main, None, None)
    c.way(0x30F, 0x310, main, floor, None, None)
    c.way(0x30F, 0x313, main, rupees, None, None)
    c.way(0x310, 0x311, floor, two, None, None)
    c.way(0x311, 0x315, two, camo, None, None)
    c.way(0x314, 0x315, putters, camo, None, None)
    c.way(0x30E, 0x312, camo_first, entrance, None, None)
    c.way(0x310, 0x314, floor, putters, None, None)
    # rooms where a puzzle opens the shutters: 0x30A (nine orbs), 0x30B (the button under the pot), the minibosses'
    c.way(0x30A, 0x305, west, zol_room, None, None, puzzle=r.hit_switch_color)
    c.through(0x30A, 0x30B, west, button, None, puzzle=r.hit_switch_color)
    c.through(0x30B, 0x30A, button, west, None, puzzle=POWER_BRACELET)
    c.way(0x30B, 0x306, button, north, None, None, puzzle=POWER_BRACELET)
    c.way(0x303, 0x302, ne_miniboss, chest_room, None, None, puzzle=beaten_ne)
    c.way(0x30C, 0x30B, center_miniboss, button, None, None, puzzle=beaten_center)
    c.way(0x309, 0x303, camo_north, ne_miniboss, None, None)
    c.way(0x310, 0x30C, floor, center_miniboss, None, None)
    c.room(0x304, "D0 Outside Boss Door")
