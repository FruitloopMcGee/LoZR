"""Insane Mode (setting insane, with Crossed doors): ordinary rooms of the dungeons with a boss or a miniboss in them. The room shuts its doors behind
Link until he has won, once and for all. A boss has an item (a check of its own), a miniboss only opens the doors.

Doors.fights (doorrando.py) has them: {room: name}, a number of patches/enemies.py BOSS_ENTITIES or a name of MINIBOSS_ENTITIES. Here is
which rooms can have one, and which; patches/fights.py puts them in."""
from locations.items import *
from patches.enemies import MINIBOSS_ENTITIES

BOSSES = {0: "Moldorm", 1: "Genie", 2: "Slime Eye", 3: "Angler Fish", 4: "Slime Eel", 5: "Facade", 6: "Evil Eagle", 7: "Hot Head", 8: "Hardhit Beetle"}
MINIBOSSES = [name for name in MINIBOSS_ENTITIES if not name.startswith("NIGHTMARE")]
NAMES = [*BOSSES, *MINIBOSSES]
# What beats them, for the item pool of Dungeon chain, which has a sword, powder and a bow or a boomerang anyway (logic/requirements.py has all the ways)
TAKES = {1: {POWER_BRACELET: 1}, 2: {PEGASUS_BOOTS: 1}, 3: {FLIPPERS: 1}, 4: {HOOKSHOT: 1}, 5: {BOMB: 1}, 6: {SHIELD: 2}, 7: {MAGIC_ROD: 1},
         "DODONGO": {BOMB: 1}, "SMASHER": {POWER_BRACELET: 1}}

# The rooms that can have a fight: {room: {"floor": (x, y, x, y): the first and the last cell of a rectangle of free floor for it,
#   "cuts": {tile: "xy xy..."}: what goes for the fight (blocks, pits, statues; patches/fights.py fightRoom), "owl": True: an owl statue is there}}
# From each doorway, the stairs and the places of new stairs (SPOTS) Link walks to that floor with nothing. So what takes an item in
# such a room can take less with a fight, never more. Not here: rooms before a boss or with a ledge that goes on in the next room, the Master
# Stalfos's, those with a vacuum (a way back to the entrance), those where the puzzle needs what the fight takes away, small ones.
ROOMS = {
    0x101: {"floor": (2, 1, 6, 4), "cuts": {0x0D: "24 64"}},
    0x103: {"floor": (1, 1, 7, 5), "cuts": {0x0D: "31 61 22 72 15"}, "owl": True},
    0x104: {"floor": (2, 1, 8, 4), "cuts": {0x0F: "42 62 23 53 73"}, "owl": True},
    0x105: {"floor": (3, 1, 8, 5), "cuts": {0x0D: "81 44 35", 0x0F: "32 62 53 74 65"}},
    0x107: {"floor": (2, 2, 6, 6), "cuts": {0x0D: "22 62 53 63 24 64 65 36 66"}},
    0x10A: {"floor": (2, 1, 7, 6), "owl": True},
    0x10C: {"floor": (5, 2, 8, 6), "cuts": {0x0F: "72 82 56 66"}},
    0x10D: {"floor": (1, 1, 7, 5), "cuts": {0x0D: "31 61 32 62 23 73 74 15 46 56"}},
    0x10E: {"floor": (1, 3, 8, 6), "cuts": {0x0D: "45 75"}},
    0x10F: {"floor": (1, 1, 7, 6), "cuts": {0x0D: "32 42 52 62 72 23 33"}},
    0x112: {"floor": (2, 1, 7, 6), "cuts": {0x0D: "21 31 61 71 12 82 13 33 63 14 34 64 15 85 26 36 66 76"}},
    0x113: {"floor": (1, 1, 8, 5), "cuts": {0x0D: "32 62 33 63 34 44 54 64"}},
    0x114: {"floor": (2, 2, 8, 6), "cuts": {0x0D: "35 65"}},
    0x115: {"floor": (1, 4, 5, 6), "cuts": {0x0D: "16 56"}},
    0x116: {"floor": (1, 2, 7, 5), "cuts": {0x0D: "12 15"}},
    0x11D: {"floor": (1, 3, 7, 6), "cuts": {0x0D: "13 73 14 24 34 54 64 74 16"}},
    0x120: {"floor": (3, 1, 7, 5)},
    0x121: {"floor": (2, 3, 5, 6), "cuts": {0x0D: "25 26 36"}},
    0x123: {"floor": (3, 1, 8, 5), "cuts": {0x0D: "51 33 53 63 34 44 54 64 74 25 35 45 55 65 75 66 76"}},
    0x124: {"floor": (1, 1, 8, 6), "cuts": {0x0D: "62 23 24 64 35 55 65", 0x0F: "63 45"}},
    0x127: {"floor": (3, 2, 8, 6), "cuts": {0x07: "66", 0x0D: "44 54 35 65 36 86"}},
    0x129: {"floor": (5, 3, 8, 6), "cuts": {0x0D: "73 83 74 55 65 75 36 66"}, "owl": True},
    0x12C: {"floor": (2, 1, 6, 6), "cuts": {0x07: "32 42 52 62 23 33 63 24 34 64 35 45 55 65"}},
    0x130: {"floor": (1, 1, 8, 4)},
    0x132: {"floor": (3, 1, 6, 6)},
    0x133: {"floor": (2, 1, 7, 5), "cuts": {0x0D: "32 62"}, "owl": True},
    0x135: {"floor": (1, 1, 8, 6), "cuts": {0x0F: "43 53 44 54"}},
    0x137: {"floor": (1, 1, 8, 3)},
    0x138: {"floor": (4, 1, 7, 6), "cuts": {0x0D: "33 43 53 24 64 35 45 55"}},
    0x142: {"floor": (5, 1, 8, 4)},
    0x143: {"floor": (1, 2, 7, 4)},
    0x148: {"floor": (1, 1, 5, 4)},
    0x14E: {"floor": (5, 1, 8, 6)},
    0x14F: {"floor": (5, 3, 8, 6)},
    0x151: {"floor": (5, 1, 8, 5)},
    0x153: {"floor": (2, 3, 8, 6), "cuts": {0x0D: "25 35 45 55 65 26 36 46 56 66"}},
    0x155: {"floor": (2, 1, 7, 5), "cuts": {0x0D: "41 42 43 44 45"}},
    0x156: {"floor": (1, 2, 5, 5)},
    0x157: {"floor": (1, 2, 8, 4), "cuts": {0x0D: "23 33 43 53 63 73 24"}},
    0x158: {"floor": (1, 2, 8, 4), "cuts": {0x0D: "44 54"}},
    0x15C: {"floor": (1, 1, 7, 5), "cuts": {0x0D: "11 61 12 22 52 62 33 43 15 35 45 65"}},
    0x165: {"floor": (6, 2, 8, 6), "cuts": {0x1B: "72 82 73 83 64 74 84 75"}},
    0x16B: {"floor": (1, 3, 7, 6), "cuts": {0x1B: "23 33 43 53 63 24 34 44 54 25 35"}},
    0x16D: {"floor": (1, 2, 5, 6)},
    0x16F: {"floor": (1, 1, 8, 6), "cuts": {0x0D: "52", 0x1B: "55"}, "owl": True},
    0x170: {"floor": (2, 3, 8, 6), "cuts": {0x0D: "42 43 53 63 34 44 54 64 74 25 35 85 26 36"}},
    0x171: {"floor": (1, 1, 5, 4)},
    0x173: {"floor": (1, 3, 8, 6), "cuts": {0x1B: "12 23 33 43 24 34 25 35"}},
    0x174: {"floor": (2, 2, 8, 6), "cuts": {0x1B: "22 32 42 52 62 23 33 43 24"}},
    0x175: {"floor": (4, 1, 8, 5), "cuts": {0x1B: "42 52 62 43 53 63 34 44 54 64 45 55"}},
    0x177: {"floor": (1, 1, 8, 6), "cuts": {0x0D: "44 74"}},
    0x178: {"floor": (1, 1, 5, 6), "cuts": {0x0D: "34"}},
    0x179: {"floor": (1, 3, 6, 6), "cuts": {0x0F: "53 24 34 44", 0x1B: "63 54 64 35 45 55 65 46"}},
    0x17B: {"floor": (1, 1, 7, 3), "cuts": {0x0D: "33 43 53 63 73", 0x1B: "32 42 52 62"}},
    0x188: {"floor": (1, 1, 6, 5), "cuts": {0x0D: "11 31 41 51 32 42 52 63 64 65", 0x0F: "61 62"}},
    0x189: {"floor": (1, 2, 7, 5), "cuts": {0x0D: "42 52 14 45 55"}},
    0x18A: {"floor": (3, 1, 7, 6), "owl": True},
    0x18D: {"floor": (1, 1, 8, 4)},
    0x18E: {"floor": (1, 3, 7, 6), "cuts": {0x0D: "12 13 53 63 64 74 25 35 75 36 46 56 66", 0x0F: "73"}},
    0x18F: {"floor": (1, 2, 7, 6), "cuts": {0x0D: "32 42 52 23 33 43 53 44 64 65 16 76", 0x0F: "63 75"}},
    0x190: {"floor": (1, 1, 8, 6), "cuts": {0x0D: "22 72 43 54 25 75"}},
    0x194: {"floor": (1, 4, 8, 6), "cuts": {0x0D: "44 54"}},
    0x197: {"floor": (2, 3, 8, 6), "cuts": {0x0D: "63 73 83 54 64 74 84", 0x0F: "53"}},
    0x198: {"floor": (1, 1, 6, 5), "cuts": {0x0D: "31 51 32 52 13 33 53 14 35 55"}},
    0x199: {"floor": (2, 1, 6, 5), "cuts": {0x0D: "51 61 62 63 64 65"}},
    0x19A: {"floor": (1, 1, 7, 5), "cuts": {0x0D: "12 23 73 44 54 15 45"}, "owl": True},
    0x19C: {"floor": (1, 1, 8, 6), "cuts": {0x0D: "22 53 64 35"}},
    0x19D: {"floor": (1, 2, 7, 6), "cuts": {0x0D: "12 44 25 75 16"}},
    0x19F: {"floor": (1, 1, 7, 6), "cuts": {0x0D: "32 34 64", 0x0F: "62"}},
    0x1A0: {"floor": (1, 2, 7, 6), "cuts": {0x0D: "32 42 23 33 43 53 63 73 35 65", 0x0F: "52"}},
    0x1B1: {"floor": (5, 2, 8, 6), "cuts": {0x0D: "54 64", 0x0F: "51 52 23 53 74 84"}},
    0x1B2: {"floor": (1, 1, 7, 4), "cuts": {0x0D: "61 32 42 52 62 72 82 33 63 34 64 65"}},
    0x1B8: {"floor": (1, 1, 6, 5), "cuts": {0x0D: "31 32 33 63 73 83 34 64 65 66"}},
    0x1B9: {"floor": (1, 2, 5, 4), "cuts": {0x0D: "13 53", 0x0F: "23 33 43"}},
    0x1BB: {"floor": (4, 1, 8, 3), "owl": True},
    0x1BD: {"floor": (3, 1, 8, 5)},
    0x1BF: {"floor": (1, 2, 4, 6)},
    0x1C0: {"floor": (1, 1, 7, 5), "cuts": {0x0D: "61 62 63 14 24 34 44 54 64 65 75 85 66"}},
    0x1C1: {"floor": (2, 3, 8, 6), "cuts": {0x0D: "43 53 24 34 44 45"}},
    0x1C2: {"floor": (1, 3, 8, 6), "cuts": {0x07: "23 33 43 53 63 44 45 55 65 26 36 46 66"}},
    0x1C3: {"floor": (2, 1, 8, 6)},
    0x1C7: {"floor": (1, 1, 7, 5), "cuts": {0x0D: "11 72 33 53 73 34 54"}},
    0x1C8: {"floor": (1, 2, 8, 6), "cuts": {0x0D: "21 61 25", 0x0F: "65"}},
    0x1CB: {"floor": (1, 3, 7, 6), "cuts": {0x0D: "13 24 34 44 54 64 74 45"}},
    0x1CC: {"floor": (3, 1, 6, 6)},
    0x1CF: {"floor": (3, 4, 8, 6)},
    0x1D0: {"floor": (1, 2, 8, 6)},
    0x1D1: {"floor": (1, 2, 7, 6)},
    0x1D2: {"floor": (4, 1, 8, 5), "cuts": {0x0D: "12 22 32 42 52 53 55 56", 0x0F: "13 14 54 15 16 26 36 46"}},
    0x1D3: {"floor": (1, 1, 8, 6), "cuts": {0x0D: "62 25 65", 0x0F: "22"}},
    0x1D5: {"floor": (3, 3, 6, 6), "cuts": {0x0D: "56 66"}},
    0x1D6: {"floor": (1, 1, 8, 5)},
    0x1D7: {"floor": (2, 1, 6, 3), "cuts": {0x0D: "22 62 13 33 43 53 34 44 54 35"}, "owl": True},
    0x202: {"floor": (1, 3, 8, 6)},
    0x203: {"floor": (1, 3, 8, 6)},
    0x205: {"floor": (3, 1, 8, 5), "cuts": {0x0F: "81"}},
    0x206: {"floor": (1, 1, 6, 5), "cuts": {0x0F: "11 21 31 61 12 22 32 62 15 25 35 65"}},
    0x207: {"floor": (1, 1, 7, 5), "cuts": {0x0F: "11"}},
    0x208: {"floor": (1, 2, 6, 6), "cuts": {0x0D: "34 44 54 35 45 55 36 46 56"}},
    0x209: {"floor": (3, 3, 8, 6)},
    0x20B: {"floor": (2, 2, 7, 6), "cuts": {0x0F: "32 42 52 62 33 63 34 64 35 45 55 65"}},
    0x20C: {"floor": (1, 1, 6, 5), "cuts": {0x0D: "41 42 45"}},
    0x20F: {"floor": (1, 1, 8, 4), "cuts": {0x0D: "32 42 52 62 34 64", 0x0F: "33 63 44 54"}},
    0x210: {"floor": (2, 1, 6, 4)},
    0x211: {"floor": (1, 3, 8, 6)},
    0x212: {"floor": (1, 3, 8, 6)},
    0x213: {"floor": (1, 1, 8, 6)},
    0x217: {"floor": (1, 1, 3, 6)},
    0x21A: {"floor": (3, 3, 8, 6), "cuts": {0x0D: "33 34 74 35 45 55 65 75", 0x0F: "31 42 43 44 54 64"}},
    0x21B: {"floor": (2, 2, 6, 5)},
    0x21C: {"floor": (1, 4, 8, 6), "cuts": {0x0D: "64 74"}, "owl": True},
    0x21F: {"floor": (1, 1, 8, 5)},
    0x220: {"floor": (1, 1, 8, 5)},
    0x221: {"floor": (2, 1, 7, 6)},
    0x224: {"floor": (1, 4, 8, 6), "cuts": {0x0D: "35 65"}},
    0x225: {"floor": (2, 2, 8, 6), "cuts": {0x0D: "22 85 76 86"}},
    0x22A: {"floor": (1, 1, 7, 6)},
    0x23E: {"floor": (2, 1, 8, 6), "cuts": {0x0D: "21 31 41 51 61 71 81 22 32 42 52 62 72 82 23 33 43 53 63 73 83 24 34 44 54 64 74 84 25 35 45 55 65 75 16 26 36 66"}},
    0x240: {"floor": (3, 4, 8, 6), "cuts": {0x0D: "34 54 64 84 35 85 86"}},
    0x241: {"floor": (1, 3, 7, 6), "cuts": {0x0D: "24 34 54 64"}, "owl": True},
    0x242: {"floor": (2, 3, 8, 6), "cuts": {0x0D: "33 54 74 25 85 56 76"}},
    0x244: {"floor": (1, 4, 8, 6), "cuts": {0x07: "34 44 35 45 36 46 56"}},
    0x247: {"floor": (1, 2, 7, 6), "cuts": {0x0D: "52 62 72 53 63 64 55 65 56 66"}},
    0x24C: {"floor": (2, 1, 7, 5), "cuts": {0x0D: "41 51 45 55"}},
    0x24E: {"floor": (1, 1, 8, 6)},
    0x253: {"floor": (1, 3, 7, 6), "cuts": {0x0D: "13 53 63 73 14 24 54 64 74 15 25 35 56 66"}, "owl": True},
    0x254: {"floor": (1, 1, 8, 6)},
    0x255: {"floor": (1, 3, 7, 6), "cuts": {0x0D: "33 53 73 34 15 25 35 65 46"}},
    0x256: {"floor": (1, 1, 7, 5), "cuts": {0x0D: "42 24 34 44 64 35"}},
    0x257: {"floor": (1, 2, 8, 6), "cuts": {0x0D: "32 62 33 43 53 63"}},
    0x259: {"floor": (1, 2, 3, 6), "cuts": {0x0D: "63 16 26"}},
    0x25B: {"floor": (1, 1, 8, 6)},
    0x302: {"floor": (1, 4, 7, 6), "cuts": {0x0D: "64 65 66"}},
    0x305: {"floor": (2, 2, 7, 5)},
    0x306: {"floor": (5, 1, 8, 4), "cuts": {0x0D: "54"}},
    0x307: {"floor": (3, 1, 6, 6)},
    0x309: {"floor": (1, 1, 8, 6)},
    0x30B: {"floor": (2, 1, 8, 5), "cuts": {0x0D: "31 61 32 42 52 62 72 23 33 43 53 63 73 24 34 44 54 64 74 25 35 45 55 65"}},
    0x30D: {"floor": (1, 1, 7, 6), "cuts": {0x0D: "32 42 52 62 13 23 33 43 53 63 73 14 24 34 44 54 64 74 35 45 55 65"}},
    0x30E: {"floor": (2, 2, 7, 6)},
    0x310: {"floor": (1, 1, 8, 5), "cuts": {0x0D: "21 31 71 22 32 72 23 33 43 53 63 73 24 34 44 54 64 74 25 35 45 55 65 75 26 66 76"}},
    0x311: {"floor": (3, 1, 8, 4), "cuts": {0x0D: "53 44"}},
    0x313: {"floor": (1, 1, 8, 6)},
    0x314: {"floor": (3, 1, 8, 6), "cuts": {0x0D: "12 22 32 42 52 62 13 23 33 43 53 63 44 54 64 45 55 65 46 56 66"}},
    0x315: {"floor": (1, 2, 8, 5), "cuts": {0x0D: "43 53 44 54"}},
}

# The rooms with a place for the stairs to the fish or the eagle, whatever the seed's doors and new stairs are (patches/sidefights.py sideSpot).
# Not 0x198: its blade traps push Link into a pit on the way
WITH_STAIRS = (
    0x101, 0x103, 0x104, 0x105, 0x107, 0x10A, 0x10C, 0x10D, 0x10E, 0x10F, 0x112, 0x113, 0x114, 0x115, 0x116, 0x11D, 0x120, 0x121,
    0x123, 0x124, 0x127, 0x129, 0x12C, 0x130, 0x132, 0x133, 0x135, 0x137, 0x138, 0x142, 0x143, 0x148, 0x14E, 0x14F, 0x151, 0x153,
    0x155, 0x156, 0x158, 0x15C, 0x170, 0x189, 0x18A, 0x18E, 0x18F, 0x194, 0x197, 0x199, 0x19C, 0x1A0, 0x1B1, 0x1B2, 0x1B8, 0x1B9,
    0x1BB, 0x1BD, 0x1BF, 0x1C0, 0x1C1, 0x1C2, 0x1C3, 0x1C7, 0x1C8, 0x1CB, 0x1CC, 0x1D0, 0x1D1, 0x1D2, 0x1D3, 0x1D6, 0x1D7, 0x202,
    0x203, 0x205, 0x206, 0x207, 0x208, 0x209, 0x20B, 0x20C, 0x20F, 0x210, 0x211, 0x212, 0x213, 0x217, 0x21A, 0x21B, 0x21C, 0x21F,
    0x220, 0x221, 0x224, 0x225, 0x22A, 0x23E, 0x240, 0x242, 0x244, 0x247, 0x24C, 0x24E, 0x253, 0x254, 0x255, 0x256, 0x257, 0x259,
    0x25B, 0x302, 0x305, 0x306, 0x307, 0x309, 0x30B, 0x30D, 0x30E, 0x310, 0x311, 0x313, 0x314, 0x315)

# Who fits where: {name: the rooms}. The bosses by their size and what they walk on, the Cue Ball where there is floor all the way round his block
# (not 0x18D: stairs that lead there set Link down on it)
ONLY_IN = {
    3: WITH_STAIRS, 6: WITH_STAIRS,
    "CUE_BALL": (0x113, 0x135, 0x190, 0x1C3, 0x1C7, 0x1D6, 0x213, 0x309, 0x310, 0x313),
    4: (0x103, 0x105, 0x112, 0x130, 0x153, 0x189, 0x18F, 0x197, 0x19C, 0x19F, 0x1A0, 0x1BD, 0x1C2, 0x1CC, 0x23E, 0x24E),
}
# (also where he, or the Smasher's ball, stays out of Link's reach for long: on water, behind a pit or a ledge)
NOT_IN = {
    0: (0x101, 0x157, 0x158, 0x165, 0x16B, 0x171, 0x173, 0x174, 0x175, 0x179, 0x17B, 0x1CF, 0x1D5, 0x205, 0x206, 0x209, 0x220, 0x221,
        0x241, 0x247, 0x256, 0x257, 0x259),
    1: (0x101, 0x10C, 0x129, 0x137, 0x14E, 0x14F, 0x151, 0x153, 0x155, 0x157, 0x158, 0x165, 0x16B, 0x16D, 0x171, 0x173, 0x174, 0x175,
        0x179, 0x17B, 0x18D, 0x194, 0x198, 0x1B1, 0x1B2, 0x1BB, 0x1BF, 0x1CF, 0x1D5, 0x202, 0x203, 0x205, 0x206, 0x207, 0x209,
        0x20C, 0x212, 0x217, 0x21C, 0x220, 0x221, 0x240, 0x241, 0x244, 0x247, 0x253, 0x256, 0x257, 0x259, 0x302, 0x306),
    2: (0x101, 0x10C, 0x129, 0x137, 0x14E, 0x14F, 0x151, 0x155, 0x157, 0x158, 0x165, 0x16B, 0x16D, 0x171, 0x173, 0x174, 0x175, 0x179,
        0x17B, 0x18D, 0x194, 0x198, 0x1B1, 0x1BB, 0x1BF, 0x1CF, 0x1D5, 0x205, 0x206, 0x207, 0x209, 0x20B, 0x20C, 0x212, 0x217,
        0x21C, 0x220, 0x221, 0x241, 0x244, 0x247, 0x256, 0x257, 0x259, 0x302, 0x306),
    5: (0x101, 0x10C, 0x129, 0x137, 0x14E, 0x14F, 0x151, 0x155, 0x157, 0x158, 0x165, 0x16D, 0x17B, 0x18D, 0x194, 0x198, 0x1B1, 0x1BB,
        0x1BF, 0x1CF, 0x1D5, 0x202, 0x203, 0x205, 0x206, 0x207, 0x209, 0x20C, 0x20F, 0x210, 0x211, 0x212, 0x213, 0x217, 0x21A,
        0x21B, 0x21C, 0x220, 0x221, 0x244, 0x247, 0x259, 0x302, 0x306),
    7: (0x101, 0x10C, 0x129, 0x14E, 0x14F, 0x155, 0x157, 0x158, 0x165, 0x16D, 0x174, 0x17B, 0x18D, 0x194, 0x1B1, 0x1BB, 0x1CF, 0x1D5,
        0x202, 0x205, 0x206, 0x207, 0x209, 0x20B, 0x21C, 0x220, 0x221, 0x302),
    8: (0x101, 0x12C, 0x148, 0x14F, 0x157, 0x158, 0x165, 0x16B, 0x170, 0x171, 0x173, 0x174, 0x175, 0x179, 0x17B, 0x1B1, 0x1BB, 0x1CF,
        0x1D5, 0x202, 0x203, 0x205, 0x206, 0x209, 0x211, 0x212, 0x213, 0x217, 0x21A, 0x21B, 0x21C, 0x220, 0x221, 0x240, 0x241,
        0x247, 0x256, 0x257, 0x259, 0x302),
    "ARMOS_KNIGHT": (0x165,),
    "BLAINO": (0x16B, 0x1D7),
    "DODONGO": (0x16B, 0x171, 0x175, 0x242, 0x302),
    "GIANT_BUZZ_BLOB": (0x10C, 0x14F, 0x202, 0x205, 0x209, 0x21A),
    "HINOX": (0x165, 0x171),
    "MOBLIN_KING": (0x11D, 0x165, 0x17B, 0x206, 0x302),
    "SMASHER": (0x101, 0x107, 0x10C, 0x120, 0x12C, 0x132, 0x142, 0x143, 0x148, 0x14F, 0x151, 0x157, 0x165, 0x170, 0x171, 0x173, 0x175, 0x179,
        0x17B, 0x18A, 0x1B1, 0x1B2, 0x1B8, 0x1B9, 0x1BB, 0x1CF, 0x1D5, 0x1D7, 0x202, 0x203, 0x205, 0x209, 0x20C, 0x20F, 0x210,
        0x21A, 0x21C, 0x240, 0x241, 0x259, 0x302),
}
FITS = {room: [name for name in NAMES if room in ONLY_IN.get(name, ROOMS) and room not in NOT_IN.get(name, ())] for room in ROOMS}

SHARES = {"rare": 1 / 16, "common": 1 / 8, "many": 1 / 4}  # of a dungeon's rooms. (random: each dungeon its own, up to MOST)
MOST = 1 / 4
BIG = 0.4  # how many of them are bosses


def title(name):
    return BOSSES[name] if name in BOSSES else name.replace("_", " ").title()


def pick(rnd, setting, plans):
    """{room: name} for these dungeons (crossed.Plan, with their doors): a room has an open doorway, or there is none to shut"""
    result = {}
    for plan in plans:
        share = SHARES[setting] if setting in SHARES else rnd.uniform(0, MOST)
        rooms = sorted(room for room in plan.rooms if FITS.get(room) and plan.canShut(room))
        for room in sorted(rnd.sample(rooms, min(len(rooms), int(share * len(plan.cells) + rnd.random())))):
            big = [name for name in FITS[room] if name in BOSSES]
            small = [name for name in FITS[room] if name not in BOSSES]
            result[room] = rnd.choice(big if big and (not small or rnd.random() < BIG) else small)
    return result
