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
]
KILL_ROOMS = (0x305, 0x306, 0x307, 0x309, 0x30E, 0x311, 0x315)
ORIGINAL_KILL_ROOMS = (0x309, 0x30E, 0x315)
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
