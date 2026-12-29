"""Door rando in Eagle's Tower (doorrando.py). The doorways the wrecking ball goes through on the 2nd floor stay as they are, and so
do those with switch blocks in them, and those of the four rooms of the 3rd floor that are others once the tower has collapsed.
0x211 and 0x214: no room for a bomb wall, a block stands behind it. 0x20F and 0x210: Link can hop
up from the ledge below the opening and would be in the wall. 0x20B and 0x20F: nothing without that one, there is a way around.

Crossed doors: the ball, its four pillars and the four rooms of the tower's top stay in Eagle's Tower (STAYS), in two blocks. All else is single
rooms (CUTS): the walkway round the 1st floor is gone, each of its two chests has steps in its own room. A pit does not lead to the floor below any more
(PITS). The switch blocks are gone but for those round the chest in 0x21A, which has a switch: one state for all of them does not matter then."""
from logic.location import Location
from logic.requirements import *
from logic.doorkinds import OPEN, KEY, DOWN, UP

DOORWAYS = [
    (0x203, 0x204, "h", 4, 4, OPEN),
    (0x207, 0x208, "h", 2, 2, OPEN),  # (the switch blocks below it stay)
    (0x20C, 0x210, "v", 5, 5, KEY),
    (0x20D, 0x20E, "h", 2, 2, OPEN),
    (0x212, 0x215, "v", 1, 1, OPEN),
    (0x217, 0x21B, "v", 6, 6, OPEN),
    (0x219, 0x21D, "v", 3, 3, OPEN),
    (0x21B, 0x21C, "h", 4, 4, OPEN),
    (0x21C, 0x21D, "h", 5, 5, OPEN),
    (0x21F, 0x220, "h", 2, 2, OPEN),
    (0x229, 0x22A, "h", 4, 4, OPEN),
    # Crossed doors only (ONLY_CROSSED), as CUTS makes them
    (0x201, 0x202, "h", 3, 3, OPEN),
    (0x201, 0x205, "v", 4, 4, OPEN),
    (0x202, 0x206, "v", 4, 4, OPEN),
    (0x204, 0x208, "v", 1, 1, OPEN),
    (0x205, 0x206, "h", 3, 3, OPEN),
    (0x205, 0x209, "v", 4, 4, OPEN),
    (0x206, 0x207, "h", 3, 3, OPEN),
    (0x206, 0x20A, "v", 4, 4, OPEN),
    (0x207, 0x20B, "v", 4, 4, OPEN),
    (0x209, 0x20A, "h", 3, 3, OPEN),
    (0x209, 0x20D, "v", 4, 4, OPEN),
    (0x20A, 0x20B, "h", 3, 3, OPEN),
    (0x20B, 0x20C, "h", 3, 3, OPEN),
    (0x20B, 0x20F, "v", 4, 4, OPEN),
    (0x20E, 0x20F, "h", 3, 3, OPEN),
    (0x20F, 0x210, "h", 3, 3, OPEN),
    (0x211, 0x214, "v", 4, 4, OPEN),
    (0x213, 0x214, "h", 4, 4, OPEN),
    (0x213, 0x217, "v", 4, 4, OPEN),
    (0x216, 0x21A, "v", 4, 4, OPEN),
    (0x217, 0x218, "h", 3, 3, OPEN),
    (0x218, 0x21C, "v", 4, 7, OPEN),
    (0x21A, 0x21E, "v", 4, 4, OPEN),
    (0x21D, 0x21E, "h", 3, 3, OPEN),
    (0x21F, 0x222, "v", 4, 4, OPEN),
    (0x221, 0x222, "h", 3, 3, OPEN),
    (0x221, 0x225, "v", 6, 6, OPEN),
    (0x224, 0x228, "v", 7, 7, OPEN),
    (0x225, 0x226, "h", 3, 3, OPEN),
    (0x226, 0x229, "v", 1, 1, OPEN),
    (0x227, 0x228, "h", 2, 2, OPEN),
    (0x227, 0x22A, "v", 3, 4, OPEN),
]
ONLY_CROSSED = 32
KILL_ROOMS = (0x203, 0x21C, 0x220)
ORIGINAL_KILL_ROOMS = ()
OTHER_OPENINGS = ((0x207, 0x208), (0x20C, 0x210))
OTHER_LOCKS = 2  # the key blocks in 0x21E and 0x221
MAX_LOCKS = 4
# Crossed doors: all doorways lead elsewhere, or are a wall
MOVES = [doorway[:2] for doorway in DOORWAYS]
WALLS = []
# The game's map of it, without the four rooms that are there once the tower fell (SHADOWS). The rooms that stay together: the ball's, with the
# pillars, the top of the tower, the boss's
LAYOUT = """
    .. 11 12 .. .. .. .. E8
    13 14 15 16 .. .. .. F8
    17 18 19 1A .. .. .. ..
    1B 1C 1D 1E .. .. .. ..
    01 02 03 04 .. 1F 20 ..
    05 06 07 08 21 22 23 24
    09 0A 0B 0C 25 26 27 28
    0D 0E 0F 10 .. 29 2A ..
"""
BLOCKS = [(0x214, 0x215, 0x216, 0x218, 0x219), (0x222, 0x223, 0x226, 0x227), (0x2E8, 0x2F8)]
STAYS = [room for block in BLOCKS for room in block]  # these are always in Eagle's Tower
SHADOWS = {0x222: 0x22B, 0x223: 0x22C, 0x226: 0x22D, 0x227: 0x22E}  # {a room: the one that takes its place once the tower fell}
PITS = (0x213, 0x214, 0x215, 0x219, 0x21B, 0x21C, 0x222, 0x226, 0x227, 0x22B)  # their pits lead nowhere: Link is back where he came in
# What closes the other ways between two rooms, and the new ways inside them
CUTS = [
    (0x201, ((9, 0, 0x26), (9, 1, 0x24), (3, 2, 0x98), (9, 2, 0x24), *((x, 4, 0x0F) for x in range(4, 9)), (4, 5, 0x0F), (9, 5, 0x24), (4, 6, 0x0F),
             (9, 6, 0x24), (0, 7, 0x27), (1, 7, 0x22), (2, 7, 0x22), (3, 7, 0x22), (6, 7, 0x22), (9, 7, 0x28), (9, 3, 0xF7), (4, 7, 0xF5))),
    (0x202, (*((x, 0, 0x03) for x in range(0, 10)), *((x, 1, 0x03) for x in range(0, 10)), (0, 2, 0x25), *((2, y, 0x0F) for y in range(3, 7)),
             (1, 4, 0x0F), (0, 5, 0x23), (0, 6, 0x23), (0, 7, 0x27), (1, 7, 0x22), (2, 7, 0x22), (3, 7, 0x22), (6, 7, 0x22), (7, 7, 0x22),
             (8, 7, 0x22), (0, 3, 0xF6), (4, 7, 0xF5))),
    (0x203, (*((x, 0, 0x03) for x in range(0, 10)), *((x, 1, 0x03) for x in range(0, 10)), (9, 2, 0x26), (9, 3, 0x24), (9, 6, 0x24), (9, 7, 0x28),
             (9, 4, 0xF7))),
    (0x204, ((0, 0, 0x25), (0, 1, 0x23), (0, 2, 0x23), (3, 2, 0x98), (0, 3, 0x23), (0, 6, 0x23), (0, 7, 0x27), *((x, 7, 0x22) for x in range(3, 9)),
             (9, 7, 0x28), (0, 4, 0xF6), (1, 7, 0xF5))),
    (0x205, (*((0, y, 0x03) for y in range(0, 8)), *((1, y, 0x03) for y in range(0, 8)), (2, 0, 0x25), (3, 0, 0x21), (6, 0, 0x21),
             *((4, y, 0x0F) for y in range(1, 7)), *((6, y, 0x0F) for y in range(1, 7)), (9, 1, 0x24), (5, 2, 0x0F), (7, 2, 0x0F), (8, 2, 0x0F),
             (9, 2, 0x24), (9, 5, 0x24), (9, 6, 0x24), (2, 7, 0x27), (3, 7, 0x22), (6, 7, 0x22), (4, 0, 0xF4), (4, 7, 0xF5), (9, 3, 0xF7))),
    (0x206, ((1, 0, 0x21), (2, 0, 0x21), (3, 0, 0x21), (6, 0, 0x21), (7, 0, 0x21), (8, 0, 0x21), (0, 1, 0x23), (1, 1, 0x01), (2, 1, 0x01),
             (3, 1, 0x01), *((4, y, 0x0F) for y in range(1, 7)), *((5, y, 0x0F) for y in range(1, 7)), (6, 1, 0x01), (7, 1, 0x01), (8, 1, 0x01),
             (9, 1, 0x24), (0, 2, 0x23), (1, 2, 0xB0), (2, 2, 0xB0), (3, 2, 0xB0), (6, 2, 0xB0), (7, 2, 0xB0), (8, 2, 0xB0), (9, 2, 0x24),
             (1, 3, 0x0F), (2, 3, 0x0F), (3, 3, 0x0F), (6, 3, 0x0F), (7, 3, 0x0F), (8, 3, 0x0F), (1, 4, 0x0F), (2, 4, 0x0F), (3, 4, 0x0F),
             (6, 4, 0x0F), (7, 4, 0x0F), (8, 4, 0x0F), (0, 5, 0x23), (1, 5, 0xAF), (2, 5, 0xAF), (3, 5, 0xAF), (6, 5, 0xAF), (7, 5, 0xAF),
             (8, 5, 0xAF), (9, 5, 0x24), (0, 6, 0x23), (1, 6, 0x01), (2, 6, 0x01), (3, 6, 0x01), (6, 6, 0x01), (7, 6, 0x01), (8, 6, 0x01),
             (9, 6, 0x24), (1, 7, 0x22), (2, 7, 0x22), (3, 7, 0x22), (6, 7, 0x22), (7, 7, 0x22), (8, 7, 0x22), (9, 7, 0x28), (4, 0, 0xF4),
             (4, 7, 0xF5), (0, 3, 0xF6), (9, 3, 0xF7))),
    (0x207, ((0, 1, 0x23), (9, 1, 0x24), (0, 2, 0x23), *((x, 2, 0x0F) for x in range(1, 5)), *((4, y, 0x0F) for y in range(3, 7)), (9, 4, 0x24),
             (0, 5, 0x23), (1, 5, 0x0F), (2, 5, 0x0F), (3, 5, 0x0F), *((x, 5, 0x0F) for x in range(5, 9)), (9, 5, 0x24), (0, 6, 0x27), (5, 6, 0x0F),
             (6, 6, 0x0F), (7, 6, 0x0F), (9, 6, 0x24), (0, 7, 0x03), (1, 7, 0x03), (2, 7, 0x03), (6, 7, 0x22), (0, 3, 0xF6), (9, 2, 0xF7),
             (4, 7, 0xF5))),
    (0x208, ((0, 0, 0x25), (3, 0, 0x24), (5, 0, 0x25), (6, 0, 0x21), (7, 0, 0x26), *((8, y, 0x03) for y in range(0, 8)),
             *((9, y, 0x03) for y in range(0, 8)), (0, 1, 0x23), (0, 4, 0x23), (0, 5, 0x23), (0, 6, 0x23), (7, 7, 0x28), (1, 0, 0xF4), (0, 2, 0xF6))),
    (0x209, (*((0, y, 0x03) for y in range(0, 8)), *((1, y, 0x03) for y in range(0, 8)), (2, 0, 0x25), (3, 0, 0x21), (6, 0, 0x21), (4, 1, 0x0F),
             (6, 1, 0x0F), (7, 1, 0x0F), (8, 1, 0x0F), (4, 2, 0x0F), (6, 2, 0x0F), (9, 2, 0x24), (4, 3, 0x0F), (5, 3, 0x0F), (6, 3, 0x0F),
             *((x, 5, 0x0F) for x in range(3, 9)), (2, 7, 0x27), (3, 7, 0x22), (6, 7, 0x22), (7, 7, 0x22), (8, 7, 0x22), (9, 7, 0x28), (4, 0, 0xF4),
             (4, 7, 0xF5), (9, 3, 0xF7))),
    (0x20A, ((1, 0, 0x21), (2, 0, 0x21), (3, 0, 0x21), (6, 0, 0x21), (7, 0, 0x21), (8, 0, 0x26), (9, 0, 0x03), *((1, y, 0x0D) for y in range(1, 5)),
             *((2, y, 0x0D) for y in range(1, 5)), *((3, y, 0x0D) for y in range(1, 5)), (7, 1, 0x0F), (9, 1, 0x03), (0, 2, 0x23), (7, 2, 0x0F),
             (7, 3, 0x0F), (8, 3, 0x0F), (9, 5, 0x24), (4, 0, 0xF4), (0, 3, 0xF6), (9, 3, 0xF7))),
    (0x20B, ((0, 0, 0x03), (1, 0, 0x03), (2, 0, 0x03), (0, 1, 0x03), (2, 1, 0x21), *((x, 1, 0x0F) for x in range(4, 8)),
             *((2, y, 0x0F) for y in range(2, 7)), *((7, y, 0x0F) for y in range(2, 7)), (1, 3, 0x0F), (8, 3, 0x0F), (1, 4, 0x0F), (8, 4, 0x0F),
             *((x, 6, 0x0F) for x in range(3, 7)), (2, 7, 0xC8), (4, 0, 0xF4), (4, 7, 0xF5), (0, 3, 0xF6), (9, 3, 0xF7))),
    (0x20C, ((7, 0, 0x26), *((8, y, 0x03) for y in range(0, 8)), *((9, y, 0x03) for y in range(0, 8)), (0, 2, 0x23), (4, 3, 0x0D), (4, 4, 0x0D),
             (0, 5, 0x23), *((x, 7, 0x22) for x in range(1, 5)), (0, 3, 0xF6))),
    (0x20D, (*((0, y, 0x03) for y in range(0, 8)), *((1, y, 0x03) for y in range(0, 8)), (2, 0, 0x25), (3, 0, 0x21), (6, 0, 0x21), (7, 0, 0x21),
             (8, 0, 0x21), (9, 0, 0x26), (9, 1, 0x24), (9, 4, 0x24), (9, 5, 0x28), *((x, 6, 0x03) for x in range(2, 10)),
             *((x, 7, 0x03) for x in range(2, 10)), (4, 0, 0xF4), (9, 2, 0xF7))),
    (0x20E, ((0, 1, 0x23), (9, 1, 0x24), (9, 2, 0x24), (0, 4, 0x23), (0, 5, 0x23), (9, 5, 0x24), (0, 2, 0xF6), (9, 3, 0xF7))),
    (0x20F, ((3, 0, 0x21), (6, 0, 0x21), (0, 1, 0x23), (9, 1, 0x24), (0, 2, 0x23), (9, 2, 0x24), (1, 4, 0x0D), (8, 4, 0x0D), (0, 5, 0x27),
             (9, 5, 0x28), *((x, 6, 0x03) for x in range(0, 10)), *((x, 7, 0x03) for x in range(0, 10)), (4, 0, 0xF4), (0, 3, 0xF6), (9, 3, 0xF7))),
    (0x210, ((1, 0, 0x25), (2, 0, 0x21), (3, 0, 0x21), (4, 0, 0x21), *((8, y, 0x03) for y in range(0, 8)), *((9, y, 0x03) for y in range(0, 8)),
             (0, 1, 0x25), (0, 2, 0x23), (0, 5, 0x27), *((x, 6, 0x03) for x in range(0, 8)), *((x, 7, 0x03) for x in range(0, 8)), (0, 3, 0xF6))),
    (0x211, ((2, 7, 0x22), (3, 7, 0x22), (7, 7, 0x22), (8, 7, 0x22), (9, 7, 0x28), (4, 7, 0xF5))),
    (0x212, ((4, 3, 0x0D), (0, 7, 0x27), (3, 7, 0x22), (1, 7, 0xF5))),
    (0x213, ((9, 4, 0xF7), (4, 7, 0xF5))),
    (0x214, ((2, 0, 0x21), (3, 0, 0x21), (7, 0, 0x21), (8, 0, 0x21), (9, 0, 0x26), (4, 1, 0x0D), *((x, 2, 0x0D) for x in range(1, 5)), (8, 2, 0x0D),
             (9, 5, 0x2A), (6, 6, 0x0D), (7, 6, 0x0D), (4, 0, 0xF4))),
    (0x215, ((0, 0, 0x25), (3, 0, 0x21), (2, 1, 0x0D), (0, 5, 0x29), *((x, 5, 0x0F) for x in range(1, 6)), (1, 6, 0x0D), (1, 7, 0x0D), (1, 0, 0xF4))),
    (0x216, ((7, 7, 0x22), (8, 7, 0x22), (9, 7, 0x28), (4, 7, 0xF5))),
    (0x217, ((9, 0, 0x26), (9, 1, 0x24), (9, 2, 0x24), (9, 5, 0x24), (9, 6, 0x24), (5, 7, 0x22), (9, 7, 0x28), (4, 0, 0xF4), (6, 7, 0xF5),
             (9, 3, 0xF7))),
    (0x218, ((0, 0, 0x25), (0, 1, 0x23), (0, 2, 0x23), (1, 3, 0x0D), (3, 3, 0x0D), (1, 4, 0x0D), (3, 4, 0x0D), (0, 5, 0x23), (0, 6, 0x23),
             (0, 7, 0x27), (2, 7, 0x22), (6, 7, 0x22), (7, 7, 0x22), (0, 3, 0xF6), (4, 7, 0xF5))),
    (0x219, ((3, 0, 0x2A), (3, 1, 0x0D), (3, 2, 0x0D), (6, 2, 0x0D), (3, 3, 0x0D), *((9, y, 0x03) for y in range(3, 8)), (5, 7, 0x22), (3, 7, 0xF5))),
    (0x21A, (*((0, y, 0x03) for y in range(0, 8)), *((1, y, 0x03) for y in range(0, 8)), (7, 0, 0x21), (8, 0, 0x21), (9, 0, 0x26), (4, 1, 0x0F),
             (8, 4, 0x0D), (8, 5, 0x0D), *((x, 6, 0x0D) for x in range(3, 7)), (6, 7, 0x22), (7, 7, 0x22), (4, 0, 0xF4), (4, 7, 0xF5))),
    (0x21B, ((5, 0, 0x21), (7, 2, 0x0D), (9, 3, 0x24), (6, 0, 0xF4), (9, 4, 0xF7))),
    (0x21C, ((2, 0, 0x21), (4, 0, 0x21), (5, 0, 0x21), (6, 0, 0x21), (0, 3, 0x23), (1, 3, 0x0D), (8, 4, 0x0D), (9, 4, 0x24), (7, 0, 0xF4),
             (0, 4, 0xF6), (9, 5, 0xF7))),
    (0x21D, ((5, 0, 0x21), (9, 0, 0x03), (9, 1, 0x03), (9, 2, 0x21), (0, 4, 0x23), (4, 4, 0x0D), (9, 5, 0x24), (3, 0, 0xF4), (0, 5, 0xF6),
             (9, 3, 0xF7))),
    (0x21E, ((0, 0, 0x03), (1, 0, 0x03), (6, 0, 0x21), (7, 0, 0x21), (0, 1, 0x03), (1, 1, 0x03), (0, 2, 0x21), (1, 2, 0x21), (1, 3, 0x0D),
             (0, 5, 0x23), (4, 0, 0xF4), (0, 3, 0xF6))),
    (0x21F, ((4, 7, 0xF5),)),
    (0x221, ((9, 2, 0x24), *((x, 3, 0x0F) for x in range(5, 9)), (4, 4, 0x0F), (4, 5, 0x0F), (3, 6, 0x0D), (4, 6, 0x0F), (2, 7, 0x22), (3, 7, 0x22),
             (4, 7, 0x22), (9, 3, 0xF7))),
    (0x222, ((0, 2, 0x21), (1, 3, 0x0F), (1, 4, 0x0D), (2, 4, 0x0D), (3, 4, 0x0D), (1, 5, 0x1E), (2, 5, 0x1E), (3, 5, 0x1E), (4, 0, 0xF4),
             (0, 3, 0xF6))),
    (0x225, ((2, 0, 0x25), (3, 0, 0x21), (4, 0, 0x21), (9, 2, 0x24), (8, 4, 0x0D), (6, 0, 0xF4), (9, 3, 0xF7))),
    (0x226, ((0, 2, 0x23), *((x, 3, 0x0F) for x in range(1, 7)), (6, 4, 0x0F), (6, 5, 0x0F), (6, 6, 0x0F), (0, 7, 0x27), (5, 7, 0x22), (6, 7, 0x22),
             (7, 7, 0x22), (0, 3, 0xF6), (1, 7, 0xF5))),
    (0x227, ((4, 5, 0x0D), (4, 6, 0x0D), (2, 7, 0x22), (3, 7, 0xF5))),
    (0x229, ((5, 0, 0x21), (6, 0, 0x21), (1, 1, 0x0D), (6, 1, 0x0D), (6, 2, 0x0D), (1, 0, 0xF4))),
    (0x22A, ((2, 0, 0x21), (3, 0, 0x21), (6, 1, 0x0F), (6, 2, 0x0F), (7, 2, 0x0F), (8, 2, 0x0F), (4, 0, 0xF4))),
    (0x22B, ((2, 0, 0x29), (0, 2, 0x21), (1, 4, 0x0D), (0, 5, 0x22), (1, 5, 0x2B), (1, 7, 0x27), (4, 0, 0xF4), (0, 3, 0xF6))),
    (0x22D, ((0, 2, 0x21), (9, 5, 0x0D), (0, 7, 0x27), (5, 7, 0x22), (6, 7, 0x22), (7, 7, 0x22), (0, 3, 0xF6), (1, 7, 0xF5))),
    (0x22E, ((0, 5, 0x0D), (2, 7, 0x22), (3, 7, 0xF5))),
]
# The Anti-Kirby, on the bridges. The two blocks that slide together before the ball's room and the lever for them are gone (None): with a wall on
# the other side he would be shut in there without the bracelet
MOVED_ENTITIES = [(0x206, 2, 2, 4, 4), (0x216, 1, 2, None, None), (0x216, 1, 5, None, None), (0x216, 8, 0, None, None)]
ENTRANCE, BOSS = 0x20E, 0x2E8
STAIRS = [
    (None, (0x202, UP, "D7 1st Floor NW Staircase"), (0x211, DOWN, "D7 North Three-of-a-Kind")),
    (None, (0x203, UP, "D7 1st Floor NE Staircase"), (0x212, DOWN, "D7 North Horseheads Room")),
    (None, (0x209, UP, "D7 1st Floor SW Staircase"), (0x217, DOWN, "D7 SW Staircase Upstairs")),
    (None, (0x20C, UP, "D7 Key Locked Staircase"), (0x21A, DOWN, "D7 Pit Switch Room")),
    (None, (0x21D, UP, "D7 Staircase by Fenced Switch"), (0x22A, DOWN, "D7 3rd Floor Staircase")),
]
# New stairs (see logic/doors8.py). Not here: the three rooms of the tower's top with a floor (others take their places), the bridges in 0x206, the belts in 0x220,
# and 0x21A (switch blocks, and its own stairs)
SPOTS = {
    0x201: [(8, 1, "D7 West Ledge"), (1, 6, "D7 West Ledge"), (8, 6, "D7 West Ledge")],
    0x202: [(8, 6, "D7 1st Floor NW Staircase"), (1, 6, "D7 1st Floor NW Staircase")],
    0x203: [(8, 6, "D7 1st Floor NE Staircase")],
    0x204: [(8, 6, "D7 East Ledge")],
    0x205: [(3, 1, "D7 West Hall"), (3, 6, "D7 West Hall"), (8, 5, "D7 West Hall")],
    0x207: [(2, 1, "D7 1st Floor North Area"), (7, 6, "D7 1st Floor North Area")],
    0x208: [(6, 6, "D7 Switch Room"), (6, 1, "D7 Switch Room"), (1, 6, "D7 Switch Room")],
    0x209: [(3, 6, "D7 1st Floor SW Staircase"), (8, 6, "D7 1st Floor SW Staircase"), (3, 1, "D7 1st Floor SW Staircase")],
    0x20A: [(3, 4, "D7 Three Pots Room")],
    0x20B: [(2, 2, "D7 Room of Torches")],
    0x20C: [(3, 5, "D7 Key Locked Staircase"), (6, 4, "D7 Key Locked Staircase")],
    0x20D: [(3, 4, "D7 Wizrobe Room"), (3, 1, "D7 Wizrobe Room"), (8, 4, "D7 Wizrobe Room")],
    0x20E: [(2, 1, "D7 Entrance"), (8, 5, "D7 Entrance")],
    0x20F: [(2, 4, "D7 Spike Hall"), (7, 4, "D7 Spike Hall")],
    0x210: [(2, 1, "D7 Like Like Room"), (5, 4, "D7 Like Like Room")],
    0x211: [(1, 6, "D7 North Three-of-a-Kind")],
    0x212: [(8, 6, "D7 North Horseheads Room")],
    0x213: [(8, 1, "D7 Floating Tile Fight"), (1, 6, "D7 Floating Tile Fight")],
    0x214: [(8, 1, "D7 NW Pillar Area"), (1, 6, "D7 NW Pillar Area"), (2, 1, "D7 NW Pillar Area")],
    0x215: [(8, 1, "D7 NE Pillar Area")],
    0x216: [(8, 6, "D7 Ball Room")],
    0x217: [(2, 3, "D7 SW Staircase Upstairs"), (7, 4, "D7 SW Staircase Upstairs")],
    0x218: [(6, 6, "D7 SW Pillar Area")],
    0x219: [(1, 6, "D7 SE Pillar Area"), (7, 4, "D7 SE Pillar Area")],
    0x21B: [(8, 2, "D7 Hinox Area"), (2, 6, "D7 Hinox Area")],
    0x21C: [(1, 6, "D7 South Three-of-a-Kind"), (2, 1, "D7 South Three-of-a-Kind")],
    0x21D: [(8, 6, "D7 Staircase by Fenced Switch"), (1, 2, "D7 Staircase by Fenced Switch"), (3, 3, "D7 Staircase by Fenced Switch")],
    0x21E: [(8, 1, "D7 Six Pots Room"), (1, 6, "D7 Six Pots Room"), (3, 1, "D7 Six Pots Room")],
    0x21F: [(3, 1, "D7 3rd Floor North Room"), (6, 1, "D7 3rd Floor North Room")],
    0x221: [(5, 4, "D7 3rd Floor West")],
    0x224: [(5, 5, "D7 After Miniboss Room")],
    0x225: [(8, 2, "D7 Spikes by the Top"), (3, 1, "D7 Spikes by the Top")],
    0x228: [(1, 5, "D7 Miniboss Room"), (8, 5, "D7 Miniboss Room")],
    0x229: [(1, 6, "D7 3rd Floor South"), (8, 1, "D7 3rd Floor South"), (8, 6, "D7 3rd Floor South")],
    0x22A: [(1, 6, "D7 3rd Floor Staircase"), (1, 1, "D7 3rd Floor Staircase"), (8, 6, "D7 3rd Floor Staircase")],
}
STAIRS_AT = {0x202: (5, 2), 0x203: (4, 2), 0x209: (7, 0), 0x20C: (5, 0), 0x211: (5, 2), 0x212: (4, 2), 0x217: (7, 0), 0x21A: (6, 2), 0x21D: (7, 0),
             0x22A: (8, 1)}  # (in cells of 16x16)
TOGETHER = []
SWITCHES = [(0x21A, (0x21A,))]  # the switch and its blocks round the chest
TO_ENTRANCE = ("D7 Miniboss Room",)
LOCK_ROOMS = ()  # (no key blocks)


def cut(c, options, r):
    enemy = r.enemy_requirements
    c.kills = {
        0x203: enemy["PEAHAT"], 0x21C: enemy["THREE_OF_A_KIND"], 0x220: AND(POWER_BRACELET, enemy["ZOL"]),
    }
    if c.number in c.doors.links:
        return _cutCrossed(c, options, r)
    glitched, hell = options.logic in ('glitched', 'hell'), options.logic == 'hell'
    entrance, north, hinox = "D7 Entrance", "D7 1st Floor North Area", "D7 Hinox Area"  # these keep 0x20B, 0x20C, 0x20E-0x210, 0x201, 0x202, 0x205-0x207 and 0x209, 0x21B
    before_a, before_c, before_d = "D7 Key Locked Staircase", "D7 1st Floor NW Staircase", "D7 1st Floor SW Staircase"
    west_ledge, east_ledge, ledge = "D7 West Ledge", "D7 East Ledge", "D7 Key Locked Ledge"
    ne_pillar, se_pillar, sw_pillar = "D7 NE Pillar Area", "D7 SE Pillar Area", "D7 SW Pillar Area"
    toak_clear, bombwall_pit = "D7 South Three-of-a-Kind Clear", "D7 Near Bombable Wall Owl"
    floor3, post_floor3, conveyor, post_conveyor = "D7 3rd Floor (Before Cutscene)", "D7 3rd Floor (After Cutscene)", "D7 Conveyor Horseheads Area (Before Cutscene)", "D7 After Boss Door"

    # floor 1, around the entrance
    c.drop(entrance, before_a)
    wizrobe = c.split(entrance, "D7 Wizrobe Room", [west_ledge, hinox])  # 0x20D and the south of 0x209: from the ledge and through 0x21B's pits
    c.way(0x20D, 0x20E, wizrobe, entrance, None, None)
    c.way(0x20C, 0x210, before_a, entrance, None, None, keys=1)
    if hell:  # in 0x20C, over its blocks
        c[entrance].connect(c[before_a], OR(r.boots_superbump, r.boots_superpoke), back=AND(OR(r.super_jump_boots, r.zoomerang), r.zoomerang_shovel))

    # floor 1, north: the switch is east of the doorway of 0x207 and 0x208. Once it is hit, the lowered blocks beside it are a way too
    to_c, from_c = c.drop(north, before_c)
    owl = ["0x204-Owl"] if "0x204-Owl" in c.places else []
    switch = c.split(north, "D7 Switch Room", ["D7 1st Floor Switch", "D7 1st Floor Switch (From Pegs)", entrance, east_ledge, before_d] + owl)  # 0x204, 0x208
    switch.connect(c[before_c], to_c, back=False)
    c[before_c].connect(c[north], from_c, back=False)
    for pillar in (ne_pillar, se_pillar):
        c[pillar].connect(switch, back=False)  # their pits: down on the blocks
    stairs = c.split(north, "D7 NE Staircase Room", ["D7 Upstairs Locked Staircase"])  # 0x203
    c.way(0x203, 0x204, stairs, switch, None, None)
    c.way(0x207, 0x208, north, switch, None, None)

    # floor 2, north
    horses = c.split(ne_pillar, "D7 North Horseheads Room", ["D7 Upstairs Locked Staircase", "0x212"])  # 0x212
    c.way(0x212, 0x215, horses, ne_pillar, None, None)

    # floor 2, south
    sw_stairs = c.split(hinox, "D7 SW Staircase Upstairs", [before_d, "D7 Floating Tile Fight", "D7 Bombable Wall Corridor"])  # 0x217
    fight = c.split(hinox, "D7 South Three-of-a-Kind", [toak_clear] + ([bombwall_pit, sw_pillar] if glitched else []))  # the south of 0x21C
    fence = c.split(hinox, "D7 Around Fenced Switch", ["D7 Fenced Switch (From Below)", "D7 Fenced Switch (From Pegs)", "D7 On Pegs Around Chest", ledge,
                                                       "D7 Staircase by Fenced Switch"] + ([se_pillar] if glitched else []))  # 0x21D, 0x21E
    c.way(0x217, 0x21B, sw_stairs, hinox, None, None)
    c.way(0x21B, 0x21C, hinox, fight, None, None)
    c.way(0x21C, 0x21D, fight, fence, None, None)
    # the chest of the three-of-a-kind does not stay for long: the way to it is through 0x21B and 0x217
    clear, _ = c.drop(fight, toak_clear)
    cleared, on_the_way = Location(dungeon=7), Location(dungeon=7)
    fight.connect(cleared, clear, back=False)
    c.through(0x21C, 0x21B, cleared, on_the_way, None)
    c.through(0x21B, 0x217, on_the_way, toak_clear, None)
    c.lock(fence, ledge, None, False, keys=3)  # 0x21E
    c[ledge].connect(fence, back=False)
    if hell:
        fence.connect(c[ledge], AND(r.boots_superhop, r.shield_bump), back=False)
    inside = c.split(se_pillar, "D7 Inside the Fence", ["D7 Fenced Switch"])  # the middle of 0x21D
    c.way(0x219, 0x21D, se_pillar, inside, None, None)
    if glitched:
        fence.connect(inside, c.drop(fence, se_pillar)[0], back=False)  # over the fence

    # floor 3
    west = c.split(floor3, "D7 3rd Floor West", ["D7 Boss Backdoor Room (Before Cutscene)"] + ([conveyor] if hell else []))  # 0x221, 0x225, 0x229
    c.way(0x229, 0x22A, west, floor3, None, None)
    c[post_floor3].connect(west, back=False)  # (through 0x22E and 0x22D)
    c.lock(west, "D7 Boss Backdoor Room (Before Cutscene)", None, None, keys=3)  # 0x221
    # 0x220. Only its chest: the places before and after the cutscene must not lead into each other
    chest_room = c.split(post_conveyor, "D7 Conveyor Horseheads Room", ["0x220"])
    c.way(0x21F, 0x220, post_conveyor, chest_room, None, False)
    if conveyor in c.places:
        c.drop(conveyor, "0x220")
        c.through(0x21F, 0x220, conveyor, chest_room, None)

    if not c.original and options.dungeon_keys == '':  # the one check before the entrance's own lock, if that is locked
        if c.doors.kind(7, 0x20C, 0x210) != KEY or c.doors.kind(7, 0x20D, 0x20E) == KEY:
            c["0x210"].items[0].forced_item = None


def _cutCrossed(c, options, r):
    """The dungeon in single rooms and the two blocks that stay (BLOCKS), as CUTS makes them: a place for each room (three for the top of the tower)"""
    enemy, boss = r.enemy_requirements, r.miniboss_requirements
    hard, glitched = options.logic in ("hard", "glitched", "hell"), options.logic in ("glitched", "hell")
    miniboss, boss_room = "D7 Miniboss Room", "D7 Boss Room"
    kill, _ = c.drop(miniboss, "D7 After Miniboss Room")
    heart, instrument = c.drop(boss_room, "0x223")[0], c.drop(boss_room, "D7 Instrument Room")[0]

    rooms = {
        0x201: "D7 West Ledge", 0x202: "D7 1st Floor NW Staircase", 0x203: "D7 1st Floor NE Staircase", 0x204: "D7 East Ledge", 0x205: "D7 West Hall",
        0x206: "D7 Anti-Kirby Room", 0x207: "D7 1st Floor North Area", 0x208: "D7 Switch Room", 0x209: "D7 1st Floor SW Staircase", 0x20A: "D7 Three Pots Room",
        0x20B: "D7 Room of Torches", 0x20C: "D7 Key Locked Staircase", 0x20D: "D7 Wizrobe Room", 0x20E: "D7 Entrance", 0x20F: "D7 Spike Hall",
        0x210: "D7 Like Like Room", 0x211: "D7 North Three-of-a-Kind", 0x212: "D7 North Horseheads Room", 0x213: "D7 Floating Tile Fight",
        0x214: "D7 NW Pillar Area", 0x215: "D7 NE Pillar Area", 0x216: "D7 Ball Room", 0x217: "D7 SW Staircase Upstairs", 0x218: "D7 SW Pillar Area",
        0x219: "D7 SE Pillar Area", 0x21A: "D7 Pit Switch Room", 0x21B: "D7 Hinox Area", 0x21C: "D7 South Three-of-a-Kind", 0x21D: "D7 Staircase by Fenced Switch",
        0x21E: "D7 Six Pots Room", 0x21F: "D7 3rd Floor North Room", 0x220: "D7 Conveyor Horseheads Room", 0x221: "D7 3rd Floor West",
        0x222: "D7 Top of the Tower, North", 0x224: "D7 After Miniboss Room", 0x225: "D7 Spikes by the Top", 0x226: "D7 Top of the Tower, West",
        0x227: "D7 Top of the Tower, East", 0x228: miniboss, 0x229: "D7 3rd Floor South", 0x22A: "D7 3rd Floor Staircase",
    }
    for room, name in rooms.items():
        if name not in c.places:
            c.places[name] = Location(name, dungeon=7)
        c.room(room, name)
    c.apart({place: None for place in c.places.values()})  # (nothing is as it was but the stairs and the miniboss's portal)
    at = lambda room: c[rooms[room]]

    # what is in the rooms
    three = enemy["THREE_OF_A_KIND"]
    if hard:
        three = OR(three, BOMB)
    for room, check, requirement in (
            (0x201, "0x201", None), (0x204, "0x204", None), (0x209, "0x209", None), (0x210, "0x210", enemy["LIKE_LIKE"]), (0x211, "0x211", three),
            (0x212, "0x212", POWER_BRACELET), (0x21A, "0x21A", "SWITCH7B"), (0x21B, "0x21B", boss["HINOX"]), (0x21C, "D7 South Three-of-a-Kind Clear", three),
            (0x21C, "0x21C", "D7_TOAK_CLEAR"), (0x220, "0x220", POWER_BRACELET), (0x224, "0x224", None),
            (0x204, "0x204-Owl", "STONE_BEAK7"), (0x216, "0x216-Owl", "STONE_BEAK7"), (0x21C, "0x21C-Owl", "STONE_BEAK7"),
            (0x208, "D7 1st Floor Switch", r.hit_switch), (0x208, "D7 1st Floor Switch (From Pegs)", r.hit_switch), (0x21A, "D7 Pit Switch", r.hit_switch),
            (0x21A, "D7 Pit Switch (Range)", r.hit_switch), (0x21D, "D7 Fenced Switch", r.hit_switch), (0x21D, "D7 Fenced Switch (From Below)", r.hit_switch),
            (0x21D, "D7 Fenced Switch (From Pegs)", r.hit_switch)):
        if check in c.places:
            at(room).connect(c[check], requirement, back=False)

    c["0x210"].items[0].forced_item = None  # (the game's key for the door there: it can be any item, and in any dungeon)

    # the ball's rooms: from 0x216 by 0x215 to the pillars there, in 0x219 and in 0x214, and through the bombed wall into 0x218
    ball, ne, nw, sw, se = at(0x216), at(0x215), at(0x214), at(0x218), at(0x219)
    ball.connect(c["D7 Ball Access"], POWER_BRACELET, back=False)
    ball.connect(ne)
    ne.connect((nw, se))
    nw.connect(sw, r.bomb_wall)
    for place, name, takes in ((ne, "NE", "D7_BALL"), (se, "SE", "D7_BALL"), (nw, "NW", "D7_BALL"), (sw, "SW", AND("D7_BALL", r.bomb_wall))):
        if glitched:  # a bomb placed during the screen transition
            takes = OR(takes, AND(r.bomb_trigger, enemy["HIDING_ZOL"]) if name in ("NE", "SE") else r.bomb_trigger)
        place.connect(c["D7 %s Pillar Fallen" % name], takes, back=False)

    # the top of the tower: three places that the pits part, until the tower falls (SHADOWS)
    north, west, east, before_boss = at(0x222), at(0x226), at(0x227), c["D7 Before Boss"]
    fallen = FOUND("D7_PILLAR", 4)
    west.connect(east, fallen)
    door = bossDoor(options, c.world_setup, 7)
    west.connect(north, AND(fallen, door) if door else fallen)
    north.connect(before_boss, AND(fallen, HOOKSHOT), back=fallen)
    if glitched:
        west.connect(before_boss, AND(fallen, r.super_jump_feather if options.logic == "glitched" else OR(r.super_jump_feather, r.boots_superhop)), back=False)
    before_boss.connect(c[boss_room])
    c[boss_room].connect(c["0x223"], heart, back=False)
    c[boss_room].connect(c["D7 Instrument Room"], instrument, back=False)
    c.room(0x223, before_boss)
    c.room(0x22B, north, before_boss)
    c.room(0x22D, west, before_boss)
    c.room(0x22E, east, before_boss)

    for _, (_, _, first), (_, _, second) in STAIRS:
        c[first].connect(c[second])
    for a, b in MOVES:
        if a == 0x224:  # the miniboss's room shuts behind him
            c.through(a, b, at(a), at(b), None)
            c.through(b, a, at(b), at(a), None, puzzle=kill)
        elif b == 0x228:
            c.through(a, b, at(a), at(b), None)
            c.through(b, a, at(b), at(a), None, puzzle=kill)
        else:
            c.way(a, b, at(a), at(b), None, None)
