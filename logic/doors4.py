"""Door rando in Angler's Tunnel (doorrando.py)."""
from logic.requirements import *
from logic.doorkinds import OPEN, KEY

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
]
KILL_ROOMS = (0x160, 0x177, 0x178, 0x17B)
ORIGINAL_KILL_ROOMS = (0x160, 0x177, 0x178, 0x17B)
FLOOR = {
    (0x168, 0x169): ((0x169, 1, 5, 0x0D),),  # (deep water: no key could be used from there without the flippers)
    (0x165, 0x16B): ((0x165, 6, 5, 0x1B), (0x165, 6, 6, 0x1B)),
}
OTHER_LOCKS = 3  # the key blocks in 0x16A and 0x16E, the miniboss's door
MAX_LOCKS = 6


def cut(c, options, r):
    enemy = r.enemy_requirements
    beetles = AND(enemy["SPIKED_BEETLE"], enemy["ZOL"])  # (gels are as zols)
    c.kills = {0x160: enemy["ZOL"], 0x177: beetles, 0x178: beetles, 0x17B: enemy["WATER_TEKTITE"]}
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
