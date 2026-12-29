"""Door rando in Angler's Tunnel (doorrando.py)."""
from logic.requirements import *
from logic.doorkinds import OPEN, KEY, DOWN

DOORWAYS = [
    (0x160, 0x161, "h", 3, 3, OPEN),
    (0x160, 0x163, "v", 4, 4, OPEN),
    (0x163, 0x168, "v", 7, 7, OPEN),
    (0x165, 0x16B, "v", 5, 5, OPEN),
    (0x167, 0x168, "h", 3, 3, OPEN),
    (0x167, 0x16D, "v", 6, 6, OPEN),
    (0x168, 0x169, "h", 4, 4, OPEN),  # (the opening is in the water below: this is where both rooms have floor)
    (0x169, 0x16A, "h", 1, 1, OPEN),
    (0x16E, 0x173, "v", 1, 1, OPEN),
    (0x175, 0x179, "v", 6, 6, KEY),
    (0x177, 0x178, "h", 4, 4, OPEN),
    (0x178, 0x179, "h", 5, 5, KEY),
    (0x178, 0x17B, "v", 4, 4, OPEN),
    # Crossed doors only (ONLY_CROSSED), as CUTS makes them. (Between 0x16D and 0x16E, 0x16A and 0x16B, 0x174 and 0x175 and above 0x177 and 0x178
    # the game has none)
    (0x161, 0x164, "v", 4, 4, OPEN),
    (0x164, 0x169, "v", 4, 4, OPEN),
    (0x169, 0x16F, "v", 4, 4, OPEN),
    (0x16A, 0x16B, "h", 3, 3, OPEN),
    (0x16A, 0x170, "v", 4, 4, OPEN),
    (0x16B, 0x171, "v", 4, 4, OPEN),
    (0x16C, 0x16D, "h", 3, 3, OPEN),
    (0x16D, 0x16E, "h", 3, 3, OPEN),
    (0x16D, 0x172, "v", 4, 4, OPEN),
    (0x16E, 0x16F, "h", 3, 3, OPEN),
    (0x16F, 0x170, "h", 3, 3, OPEN),
    (0x16F, 0x174, "v", 4, 4, OPEN),
    (0x170, 0x171, "h", 3, 3, OPEN),
    (0x170, 0x175, "v", 4, 4, OPEN),
    (0x172, 0x173, "h", 3, 3, OPEN),
    (0x173, 0x174, "h", 3, 3, OPEN),
    (0x173, 0x177, "v", 4, 4, OPEN),
    (0x174, 0x175, "h", 3, 3, OPEN),
    (0x174, 0x178, "v", 4, 4, OPEN),
    (0x176, 0x177, "h", 3, 3, OPEN),
    (0x177, 0x17A, "v", 4, 4, OPEN),
]
ONLY_CROSSED = 21
KILL_ROOMS = (0x160, 0x177, 0x178, 0x17B)
ORIGINAL_KILL_ROOMS = (0x160, 0x177, 0x178, 0x17B)
FLOOR = {
    (0x168, 0x169): ((0x169, 1, 5, 0x0D),),  # (deep water: no key could be used from there without the flippers)
    (0x165, 0x16B): ((0x165, 6, 5, 0x1B), (0x165, 6, 6, 0x1B)),
}
OTHER_LOCKS = 3  # the key blocks in 0x16A and 0x16E, the miniboss's door
MAX_LOCKS = 6
# Crossed doors: all of these lead elsewhere, or are a wall
MOVES = [doorway[:2] for doorway in DOORWAYS]
WALLS = []
# The game's map of it, and the rooms that stay together: the boss's door, the room behind it and the instrument's. The others are side-view rooms:
# the boss's, the one the key falls into, two passages
LAYOUT = """
    .. .. .. .. .. .. .. ..
    .. .. .. 60 61 .. .. ..
    .. 62 .. 63 64 .. 65 ..
    EF 66 67 68 69 6A 6B ..
    FF 6C 6D 6E 6F 70 71 ..
    7C 7D 72 73 74 75 .. ..
    1E 1F 76 77 78 79 .. ..
    5E 5F .. 7A 7B .. .. ..
"""
BLOCKS = [(0x162, 0x166, 0x16C), (0x1EF, 0x1FF), (0x17C, 0x17D), (0x11E, 0x11F), (0x15E, 0x15F)]


def _box(left, top, right, bottom, tile):
    """The same object in all of these cells"""
    return tuple((x, y, tile) for y in range(top, bottom + 1) for x in range(left, right + 1))


def _wall(side, *door, corners=(0, 1)):
    """A plain wall on this side of a room (its corners: at which ends), but for a door: (where it starts, the object)"""
    end = 9 if side in "NS" else 7
    corner = {"N": (0x25, 0x26), "S": (0x27, 0x28), "W": (0x25, 0x27), "E": (0x26, 0x28)}[side]
    cells = [corner[n == end] if n in (0, end) else dict(N=0x21, S=0x22, W=0x23, E=0x24)[side] for n in range(end + 1)]
    result = [(n, tile) for n, tile in enumerate(cells) if (n not in (0, end) or (n == end) in corners) and not (door and n == door[0] + 1)]
    if door:
        result = [(n, door[1] if n == door[0] else tile) for n, tile in result]
    return tuple((n, 0 if side == "N" else 7, tile) if side in "NS" else (0 if side == "W" else 9, n, tile) for n, tile in result)


def _dry(*corners):
    """Three floor tiles in a corner of a room full of water: for new stairs (SPOTS)"""
    return tuple((x + dx, y + dy, 0x0D) for x, y in corners for dx, dy in ((0, 0), (1 if x == 1 else -1, 0), (0, 1 if y == 1 else -1)))


_N, _S, _W, _E = 0xF4, 0xF5, 0xF6, 0xF7  # an open doorway on this side
# What closes the other ways between two rooms, and what is new inside. The raised walkway round the crossroads (0x16A 0x16F 0x170 0x174 0x176 0x177
# 0x178 0x179) is gone, and the chests at its ends are down in their rooms. Where the water went on there is a wall with a doorway, with shallow
# water before it: a door can have a lock. (0x0E: deep, 0x1B: shallow)
CUTS = [
    (0x163, ((0, 6, 0x27), (1, 6, 0x22), (2, 6, 0x22), (3, 6, 0x22), *_box(0, 7, 3, 7, 0x03))),  # the ledge down into 0x168
    (0x165, ((4, 7, 0x22), (5, 7, _S), (7, 7, 0x22), (6, 5, 0x1B), (6, 6, 0x1B), *_dry((8, 6)))),
    (0x167, ((5, 7, 0x22), (6, 7, _S), (8, 7, 0x22))),
    # (the pushed block is beside the way now: nobody is shut in on the left)
    (0x168, ((0, 0, 0x25), (1, 0, 0x21), (2, 0, 0x21), (3, 0, 0x26), (9, 4, _E), (9, 6, 0x24), (9, 7, 0x28), (3, 4, 0x2A), (4, 4, 0x21), (5, 4, 0x21), (6, 4, 0x29),
             *_box(4, 5, 6, 5, 0x0D), (8, 6, 0x0D))),
    (0x169, (*_wall("E", 1, _E, corners=(0,)), *_wall("W", 4, _W), *_wall("S", 4, _S), (4, 0, _N), (1, 5, 0x0D), (1, 6, 0x0D))),
    # its walkway's chest is above the way to the stairs
    (0x16A, (*_wall("W", 1, _W), (0, 4, 0x27), *_box(0, 5, 2, 7, 0x03), (4, 1, 0xA0), (9, 3, _E), (9, 5, 0x24), (8, 4, 0x0F), (8, 5, 0xA6), (3, 7, 0x27), (4, 7, _S), (6, 7, 0x22), (7, 7, 0x22), (8, 7, 0x22), (9, 7, 0x28))),
    (0x16B, (*_wall("W", 3, _W), *_wall("N", 5, _N), *_wall("S", 4, _S), *_box(1, 1, 1, 2, 0x0E), *_box(1, 3, 1, 5, 0x1B), *_dry((8, 1), (1, 6)))),
    (0x16C, (*_wall("E", 3, _E), (8, 3, 0x0D), (8, 4, 0x0D), (8, 5, 0xAF))),
    # one room with the stairs' corner
    (0x16D, (*_wall("N", 6, _N), *_wall("W", 3, _W), *_wall("S", 4, _S), *_box(1, 2, 4, 6, 0x0D), (2, 1, 0x0D), (3, 1, 0x0D), (4, 1, 0x0D), (9, 3, _E))),
    (0x16E, (*_wall("E", 3, _E), (0, 3, _W), (5, 7, 0x27), (6, 7, 0x22), (7, 7, 0x22), (8, 7, 0x22), (8, 3, 0x1B), (8, 4, 0x1B), *_dry((8, 6)))),
    (0x16F, (*_wall("N", 4, _N), *_wall("W", 3, _W), *_wall("E", 3, _E), *_wall("S", 4, _S), *_box(7, 1, 8, 6, 0x1B), (1, 3, 0x1B), (5, 6, 0x0D), *_dry((8, 6)))),
    (0x170, (*_box(0, 0, 2, 1, 0x03), (3, 0, 0x25), (4, 0, _N), (6, 0, 0x21), (7, 0, 0x21), (8, 0, 0x21), (9, 0, 0x26), (1, 2, 0x21), (0, 3, _W), (1, 4, 0x0D), (2, 4, 0x0D),
             (1, 5, 0xAF), (2, 5, 0xAF), (3, 5, 0xA6), (3, 6, 0xA6), (9, 2, 0x24), (9, 3, _E), (8, 4, 0x0D), (8, 5, 0xA6), *_wall("S", 4, _S))),
    (0x171, (*_wall("N", 4, _N), (0, 2, 0x23), (0, 3, _W), (1, 1, 0x0D))),
    (0x172, (*_wall("N", 4, _N), (9, 2, 0x24), (9, 3, _E), (9, 5, 0x24), (9, 6, 0x24), (9, 7, 0x28), (8, 2, 0x1B), (8, 3, 0x1B), (8, 4, 0x1B),
             (0, 7, 0x15), (1, 7, 0x13), (2, 7, 0x13), (3, 7, 0x13), (4, 7, 0x14), (3, 3, 0x98), *_dry((8, 6)))),  # (steps up to the ledge: else no way back to the entrance, now and then)
    (0x173, (*_wall("W", 3, _W, corners=(1,)), *_wall("E", 3, _E), *_wall("S", 4, _S), (5, 0, 0x25), *_box(6, 0, 8, 0, 0x21), (1, 3, 0x1B), (1, 4, 0x1B), (1, 5, 0x1B),
             (8, 3, 0x1B), *_box(5, 5, 8, 6, 0x1B), *_dry((8, 1), (8, 6)))),
    (0x174, (*_wall("N", 4, _N), *_wall("W", 3, _W), *_wall("E", 3, _E), *_wall("S", 4, _S), *_box(6, 1, 8, 1, 0x1B), *_box(7, 2, 8, 4, 0x1B), *_box(1, 5, 8, 6, 0x1B), (1, 3, 0x1B), *_dry((8, 1), (8, 6)))),
    (0x175, (*_wall("N", 4, _N), (0, 3, _W), (8, 1, 0x0D))),
    # steps up to the chest
    (0x176, ((0, 0, 0x17), *_box(1, 0, 3, 0, 0x12), (4, 0, 0x16), *_box(5, 0, 9, 1, 0x03), (5, 2, 0x25), (9, 2, 0x26), (9, 3, _E), (9, 5, 0x24), (9, 6, 0x24), (9, 7, 0x28),
             (8, 4, 0x1B), (2, 3, 0x0D), (2, 4, 0x98), (2, 5, 0x1B), *_box(3, 6, 5, 6, 0x1B), *_dry((8, 6)))),
    # (these two shut until their enemies are beaten, with all their doorways)
    (0x177, (*_wall("N", 4, 0xF0), *_wall("W", 3, 0xF2), (9, 1, 0x24), (9, 2, 0x24), (3, 7, 0x22), (4, 7, 0xF1), (6, 7, 0x22), *_box(1, 1, 8, 2, 0x1B), (1, 4, 0x1B), *_dry((1, 1), (8, 1), (1, 6)))),
    (0x178, (*_wall("N", 4, 0xF0), (0, 1, 0x23), (0, 2, 0x23), (9, 1, 0x24), (9, 2, 0x24), *_box(1, 1, 8, 2, 0x1B), *_dry((1, 1), (8, 1)))),
    (0x179, (*_box(0, 0, 2, 1, 0x03), (1, 2, 0x21), (1, 4, 0x0D), (8, 1, 0x0D), (8, 2, 0x0D))),  # (a statue less: the way to the chest)
    (0x17A, _dry((1, 1), (8, 1))),
    (0x17B, _dry((1, 1))),
]
MOVED_ENTITIES = [(0x16A, 8, 5, 7, 6), (0x170, 8, 5, 7, 5)]  # with CUTS: (room, x, y, its new x, y): a block is there
ENTRANCE, BOSS = 0x17A, 0x166
STAIRS = [
    ((0x11E, 0x11F), (0x172, DOWN, "D4 Boss Key Ledge"), (0x167, DOWN, "D4 Puzzle Stairs Spawn")),
    ((0x15E, 0x15F), (0x16D, DOWN, "D4 Gel Chest Room"), (0x16E, DOWN, "D4 Before Boss Passageway")),
]
STAIRS_AT = {0x167: (8, 1), 0x16D: (1, 1), 0x16E: (1, 1), 0x172: (2, 6)}  # (in cells of 16x16)
# New stairs (doorrando.Doors.new_stairs): {room: [(x, y, the place in the logic there)]}: free floor in a corner, where nobody has to go. All of a
# room's at once leave its ways open. Rooms with stairs of the game's own (STAIRS) are here too. Not here: the miniboss's room, the boss's and the ones
# behind his door, the parts of 0x16A and 0x16E with the stairs (a star flies about in the one)
SPOTS = {
    0x160: [(1, 6, "D4 Fireball Statue Room"), (7, 6, "D4 Fireball Statue Room")],
    0x161: [(8, 6, "D4 Corner By Moving Blocks")],
    0x163: [(1, 1, "D4 North Tile Puzzle"), (8, 1, "D4 North Tile Puzzle")],
    0x165: [(8, 6, "D4 North of Peahats")],
    0x167: [(8, 6, "D4 South Tile Puzzle")],
    0x168: [(8, 6, "D4 Pushblock Room")],
    0x169: [(1, 1, "D4 Before Miniboss"), (1, 6, "D4 Before Miniboss")],
    0x16A: [(8, 6, "D4 North of Crossroads")],
    0x16B: [(8, 1, "D4 Peahat Room"), (1, 6, "D4 Peahat Room")],
    0x16C: [(3, 3, "D4 Before Boss Door")],
    0x16D: [(1, 6, "D4 Gel Chest Room"), (8, 6, "D4 Gel Chest Room")],
    0x16E: [(8, 6, "D4 Water Beside Keyblock")],
    0x16F: [(1, 1, "D4 Owl Statue Room"), (8, 6, "D4 Owl Statue Room")],
    0x170: [(8, 1, "D4 Crossroads North"), (8, 6, "D4 Crossroads South")],
    0x171: [(1, 1, "D4 East of Crossroads")],
    0x172: [(8, 6, "D4 Water Tektite Area")],
    0x173: [(8, 6, "D4 Water West of Walkway"), (8, 1, "D4 Water West of Walkway")],
    0x174: [(8, 6, "D4 Water Before Walkway"), (8, 1, "D4 Water Before Walkway")],
    0x175: [(8, 1, "D4 South of Crossroads")],
    0x176: [(1, 2, "D4 Boss Key Room"), (8, 6, "D4 Boss Key Room")],
    0x177: [(1, 1, "D4 Spiked Beetle Room"), (8, 1, "D4 Spiked Beetle Room"), (1, 6, "D4 Spiked Beetle Room")],
    0x178: [(1, 1, "D4 Room East of Entrance"), (8, 1, "D4 Room East of Entrance")],
    0x179: [(1, 3, "D4 Statue Room SW"), (8, 1, "D4 Statue Room NE")],
    0x17A: [(1, 1, "D4 Entrance"), (8, 1, "D4 Entrance")],
    0x17B: [(1, 1, "D4 Crystal Room")],
}
# The order of the tiles is shown in 0x163, for 0x167; the pits of 0x169 (its key falls into one) and the stairs of 0x16A lead to the same side-view rooms; the boss
TOGETHER = [(0x163, 0x167), (0x169, 0x16A, 0x17C), (0x166, 0x1EF)]
SWITCHES = []
TO_ENTRANCE = ("D4 Miniboss Room",)
LOCK_ROOMS = (0x16A, 0x16E)  # the key blocks (crossed: not the miniboss's door)


def cut(c, options, r):
    enemy = r.enemy_requirements
    beetles = AND(enemy["SPIKED_BEETLE"], enemy["ZOL"])  # (gels are as zols)
    c.kills = {0x160: enemy["ZOL"], 0x177: beetles, 0x178: beetles, 0x17B: enemy["WATER_TEKTITE"]}
    if c.number in c.doors.links:
        return _cutCrossed(c, options, r)
    # places that span rooms: the first name keeps 0x169 and 0x16F, 0x16D and 0x172, 0x163, 0x16B and 0x171
    entrance, statues, miniboss, water, puzzle, east, north, south = "D4 Entrance", "D4 Fireball Statue Room", "D4 Before Miniboss", \
        "D4 Water Tektite Area", "D4 North Tile Puzzle", "D4 East of Crossroads", "D4 North of Crossroads", "D4 South of Crossroads"
    keyblock = c.split(miniboss, "D4 Keyblock Room", ["D4 Stairs Before Miniboss", north])  # 0x16A
    tiles = c.split(water, "D4 South Tile Puzzle", ["D4 Puzzle Stairs Spawn"])  # 0x167
    block_west = c.split(water, "D4 West of Pushblock", ["0x168", puzzle])  # 0x168
    block_east = c.split(puzzle, "D4 East of Pushblock", [miniboss, block_west])  # 0x168
    peahats = c.split(east, "D4 North of Peahats", ["0x165"])  # 0x165
    c[puzzle].connect(block_west, back=False)  # down the ledge

    c.way(0x160, 0x161, statues, "D4 After Miniboss", None)
    c.way(0x160, 0x163, statues, puzzle, None, None)
    c.way(0x163, 0x168, puzzle, block_east, None, None)
    c.way(0x165, 0x16B, peahats, east, None, None)
    c.way(0x167, 0x168, tiles, block_west, None, None)
    c.way(0x167, 0x16D, tiles, water, None, None)
    if c.doors.kind(4, 0x168, 0x169) == OPEN:
        c.way(0x168, 0x169, block_east, miniboss)
    else:  # another door is on the floor beside the water
        c.way(0x168, 0x169, block_east, miniboss, None, None)
    c.way(0x169, 0x16A, miniboss, keyblock, None, None)
    c.way(0x16E, 0x173, "D4 Flying Heart Room", water)  # (the button is right behind the shutter)
    c.way(0x175, 0x179, south, "D4 Statue Room NE", None, None, keys=4, keys_back=2)
    c.way(0x177, 0x178, entrance, "D4 Room East of Entrance", None, None)
    c.way(0x178, 0x179, "D4 Room East of Entrance", "D4 Statue Room SW", None, None, keys=1, keys_back=5)
    c.way(0x178, 0x17B, "D4 Room East of Entrance", "D4 Crystal Room", None, False)

    # the locks that stay, and the ways around them
    c.lock(north, keyblock, keys=3)
    if options.logic in ('glitched', 'hell'):
        c[keyblock].connect(c[north], OR(r.hookshot_clip, r.super_jump_feather), back=False)
    if options.logic == 'hell':
        c[north].connect(keyblock, OR(AND(OR(r.shaq_jump, BOMB, BOW), r.hookshot_clip_block), AND(r.shaq_jump, r.super_bump)), back=False)
    beaten = c.drop(miniboss, "D4 Miniboss Room")[1]
    c.lock(miniboss, "D4 Miniboss Room", back=False, keys=5)
    c["D4 Miniboss Room"].connect(c[miniboss], beaten, back=False)
    c.lock("D4 Flying Heart Room", "D4 Before Boss Passageway", keys=5)


def _cutCrossed(c, options, r):
    """The dungeon in the blocks of rooms it falls into (BLOCKS), with the walls and the new ways of CUTS"""
    entrance, statues, miniboss, puzzle, spawned = "D4 Entrance", "D4 Fireball Statue Room", "D4 Before Miniboss", "D4 North Tile Puzzle", "D4 Puzzle Stairs Spawn"
    east, north, south, cue_ball, after = "D4 East of Crossroads", "D4 North of Crossroads", "D4 South of Crossroads", "D4 Miniboss Room", "D4 After Miniboss"
    water, nook, before_b, before_boss = "D4 Water Tektite Area", "D4 Flying Heart Room", "D4 Before Boss Passageway", "D4 Before Boss Door"
    shallows, ledge, beetles, crystals = "D4 Shallow Water By Keyblock", "D4 Boss Key Ledge", "D4 Room East of Entrance", "D4 Crystal Room"
    west_statues, stairs, pit, ladder = "D4 Statue Room SW", "D4 Stairs Before Miniboss", "D4 Sidescroller Pit Entrance", "D4 Sidescroller Ladder Entrance"
    hard, glitched, hell = options.logic in ("hard", "glitched", "hell"), options.logic in ("glitched", "hell"), options.logic == "hell"

    # the places that span rooms: the first name keeps 0x169, 0x172, 0x171, 0x172's ledge (0x17A, 0x16A below the key block, 0x175)
    beaten = c.drop(miniboss, cue_ball)[1]
    keyblock = c.split(miniboss, "D4 Keyblock Room", [stairs, north])                 # 0x16A
    owl = c.split(miniboss, "D4 Owl Statue Room", c.checks(0x16F))                    # 0x16F
    tiles = c.split(water, "D4 South Tile Puzzle", [spawned])                         # 0x167
    pushblock = c.split(water, "D4 Pushblock Room", ["0x168"])                        # 0x168
    gels = c.split(water, "D4 Gel Chest Room", ["0x16D"])                             # 0x16D
    peahats = c.split(east, "D4 North of Peahats", ["0x165"])                         # 0x165
    key_room = c.split(ledge, "D4 Boss Key Room", ["0x176"])                          # 0x176
    beetle_room, crossing, button, peahat_room, water_west, water_east, chest_water, chest_ledge, corner, *cross = (c.split(entrance, "D4 " + name, []) for name in (
        "Spiked Beetle Room", "Crossroads West", "Button Before Heart Room", "Peahat Room", "Water West of Walkway", "Water Before Walkway",
        "Water Beside Keyblock", "Chest Ledge South of Crossroads", "Corner By Moving Blocks", "Crossroads East", "Crossroads North", "Crossroads South"))
    cross_east, cross_north, cross_south = cross
    to_ledge, _ = c.drop(south, "0x175")
    passage, passage_back = c.drop(before_b, before_boss)
    drop_boomerang, _ = c.drop(miniboss, "0x169")
    boss, _ = c.drop("D4 Boss Room", "0x166")

    c.apart({
        entrance: 0x17A, beetle_room: 0x177, beetles: 0x178, crystals: 0x17B, west_statues: 0x179, "D4 Statue Room NE": 0x179, south: 0x175, chest_ledge: 0x175,
        north: 0x16A, keyblock: 0x16A, stairs: 0x16A, crossing: 0x170, cross_east: 0x170, cross_north: 0x170, cross_south: 0x170, east: 0x171,
        peahat_room: 0x16B, peahats: 0x165, miniboss: 0x169, "D4 Pit Drop Spawned": 0x169, ladder: 0x17C, "0x169": 0x17C,
        cue_ball: 0x164, after: 0x161, corner: 0x161, statues: 0x160, puzzle: 0x163, "D4 Tile Puzzle Cluee": 0x163, pushblock: 0x168, tiles: 0x167, spawned: 0x167, gels: 0x16D,
        water: 0x172, ledge: 0x172, water_west: 0x173, button: 0x173, water_east: 0x174, owl: 0x16F, nook: 0x16E, before_b: 0x16E, shallows: 0x16E, chest_water: 0x16E,
        key_room: 0x176, before_boss: 0x16C, "D4 Before Boss Staircase": 0x166, "D4 Boss Room": 0x1FF, "0x166": 0x1FF, "D4 Instrument Room": 0x162,
        **({"D4 Pit Before Miniboss": 0x169, pit: 0x17C} if glitched else {}),
    })

    # to the side-view rooms
    c[stairs].connect(c[ladder])
    if glitched:
        c["D4 Pit Before Miniboss"].connect(c[pit], back=False)
    if hard:
        c[miniboss].connect(c["0x169"], drop_boomerang, back=False)
    c["D4 Before Boss Staircase"].connect(c["D4 Boss Room"])
    c["D4 Boss Room"].connect(c["0x166"], boss, back=False)
    c[before_b].connect(gels, passage, back=passage_back)
    c[spawned].connect(tiles, back=False)  # (up the stairs they are there)
    c.room(0x17D, ladder)
    c.room(0x166, "D4 Before Boss Staircase")
    c.room(0x1FF, "D4 Boss Room")

    # inside the rooms. The chests of the walkway are down in the rooms
    c[keyblock].connect(c["0x16A"], back=False)
    c[west_statues].connect(c["0x179"], back=False)
    c.drop(ledge, water)
    c[ledge].connect(c[water])
    chest_ledge.connect(c["0x175"], back=False)
    c[south].connect(chest_ledge, to_ledge)
    water_west.connect(button, OR(FLIPPERS, FEATHER))
    c[after].connect(corner, back=POWER_BRACELET)  # (from there the blocks are faster than Link)
    chest_water.connect(c["0x16E"], OR(FLIPPERS, FEATHER), back=False)
    chest_water.connect(c[shallows], FLIPPERS)
    crossing.connect(cross_east, AND(FEATHER, PEGASUS_BOOTS))
    cross_south.connect(cross_north, AND(FEATHER, PEGASUS_BOOTS))
    if hard:
        for side in (crossing, cross_east):
            side.connect((cross_north, cross_south), r.tight_jump)
    if hell:
        for side in (crossing, cross_east):
            side.connect(cross_north, AND(r.pit_buffer_boots, r.hookshot_spam_pit), back=AND(r.pit_buffer_itemless, r.hookshot_spam_pit))
            side.connect(cross_south, AND(r.pit_buffer_itemless, OR(r.pit_buffer_boots, r.hookshot_spam_pit)), back=False)
        cross_north.connect(cross_south, r.pit_buffer_itemless, back=False)

    # the key blocks
    c.lock(north, keyblock, keys=3)
    if glitched:
        c[keyblock].connect(c[north], OR(r.hookshot_clip, r.super_jump_feather), back=False)
    if hell:
        c[north].connect(keyblock, OR(AND(OR(r.shaq_jump, BOMB, BOW), r.hookshot_clip_block), AND(r.shaq_jump, r.super_bump)), back=False)
    c.lock(nook, before_b, keys=5)

    # the doorways
    moving = POWER_BRACELET if options.logic == "casual" else None  # (0x161's blocks are in the way)
    c.way(0x160, 0x161, statues, after, None, moving)
    c.way(0x160, 0x163, statues, puzzle, None, None)
    c.through(0x161, 0x164, after, cue_ball, moving)
    c.through(0x164, 0x161, cue_ball, after, None, puzzle=beaten)
    c.through(0x164, 0x169, cue_ball, miniboss, None, puzzle=beaten)
    c.through(0x169, 0x164, miniboss, cue_ball, None)
    for a, b, first, second in (
            (0x163, 0x168, puzzle, pushblock), (0x165, 0x16B, peahats, peahat_room), (0x167, 0x168, tiles, pushblock), (0x167, 0x16D, tiles, gels),
            (0x168, 0x169, pushblock, miniboss), (0x169, 0x16A, miniboss, keyblock), (0x169, 0x16F, miniboss, owl), (0x16A, 0x16B, keyblock, peahat_room),
            (0x16A, 0x170, north, cross_north), (0x16B, 0x171, peahat_room, east), (0x16C, 0x16D, before_boss, gels), (0x16D, 0x16E, gels, nook),
            (0x16D, 0x172, gels, water), (0x16E, 0x16F, chest_water, owl), (0x16E, 0x173, nook, button), (0x16F, 0x170, owl, crossing), (0x16F, 0x174, owl, water_east),
            (0x170, 0x171, cross_east, east), (0x170, 0x175, cross_south, south), (0x172, 0x173, water, water_west), (0x173, 0x174, water_west, water_east),
            (0x173, 0x177, water_west, beetle_room), (0x174, 0x175, water_east, chest_ledge), (0x174, 0x178, water_east, beetles), (0x175, 0x179, south, "D4 Statue Room NE"),
            (0x176, 0x177, key_room, beetle_room), (0x177, 0x178, beetle_room, beetles), (0x177, 0x17A, beetle_room, entrance), (0x178, 0x179, beetles, west_statues),
            (0x178, 0x17B, beetles, crystals)):
        c.way(a, b, first, second, None, None)
