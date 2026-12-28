"""Door rando in Tail Cave (doorrando.py). Its logic is in logic/dungeon1.py."""
from logic.requirements import *
from logic.doorkinds import OPEN, KEY, BOMBABLE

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
]
KILL_ROOMS = (0x103, 0x109, 0x10A, 0x110, 0x112, 0x114, 0x115, 0x116)
ORIGINAL_KILL_ROOMS = (0x112, 0x115)
OTHER_LOCKS = 1  # the key block
MAX_LOCKS = 5
