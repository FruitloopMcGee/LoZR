"""Door rando in Bottle Grotto (doorrando.py)."""
from logic.requirements import *
from logic.doorkinds import OPEN, KEY, BOMB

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
]
KILL_ROOMS = (0x120, 0x126, 0x129, 0x12E, 0x130, 0x132, 0x135, 0x137)
ORIGINAL_KILL_ROOMS = (0x12E, 0x130)
OTHER_LOCKS = 0
MAX_LOCKS = 6


def cut(c, options, r):
    enemy = r.enemy_requirements
    c.kills = {
        0x120: enemy["BOO_BUDDY"], 0x126: enemy["KEESE"], 0x129: enemy["KEESE"], 0x12E: enemy["HARDHAT_BEETLE"], 0x130: enemy["KEESE"],
        0x132: AND(enemy["STALFOS_EVASIVE"], enemy["STALFOS_AGGRESSIVE"]), 0x135: enemy["SPIKED_BEETLE"], 0x137: enemy["MASKED_MIMIC_GORIYA"],
    }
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
