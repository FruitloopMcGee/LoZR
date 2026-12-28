"""Door rando in Turtle Rock (doorrando.py)."""
from logic.location import Location
from logic.requirements import *
from logic.doorkinds import OPEN, KEY, BOMBABLE, DOWN, UP

DOORWAYS = [
    (0x231, 0x235, "v", 6, 6, OPEN),
    (0x239, 0x23A, "h", 4, 4, OPEN),
    (0x23A, 0x23B, "h", 4, 4, OPEN),
    (0x23B, 0x23C, "h", 3, 3, KEY),
    (0x23E, 0x245, "v", 4, 4, OPEN),
    (0x242, 0x243, "h", 3, 3, OPEN),
    (0x244, 0x245, "h", 4, 4, BOMBABLE),
    (0x246, 0x24D, "v", 4, 4, OPEN),
    (0x24A, 0x24B, "h", 3, 3, KEY),
    (0x24E, 0x256, "v", 4, 4, OPEN),
    (0x24F, 0x257, "v", 4, 4, OPEN),
    (0x251, 0x252, "h", 4, 4, BOMBABLE),
    (0x252, 0x25A, "v", 4, 4, BOMBABLE),
    (0x256, 0x257, "h", 3, 3, OPEN),
    (0x257, 0x258, "h", 3, 3, OPEN),
    (0x258, 0x259, "h", 3, 3, OPEN),
    (0x258, 0x25E, "v", 4, 4, OPEN),
    (0x259, 0x25A, "h", 3, 3, OPEN),
]
KILL_ROOMS = (0x242, 0x243, 0x245, 0x24B, 0x256, 0x25E)
# (0x256 shuts in the game, but only its door to 0x24E: that one is a puzzle's here)
ORIGINAL_KILL_ROOMS = (0x242, 0x243, 0x245)
WARPS = ((0x23A, 0x000), (0x000, 0x23A), (0x23D, 0x000), (0x000, 0x23D))  # (tests: the two back exits and the ledge outside)
# Crossed doors: these lead elsewhere. The other doorways have a second way beside them (a walkway, a ledge, a stream of lava), or are
# between two rooms of one block
MOVES = [(0x23E, 0x245), (0x246, 0x24D), (0x24A, 0x24B), (0x24E, 0x256), (0x252, 0x25A), (0x258, 0x25E), (0x259, 0x25A)]
# and these are plain walls then (two hidden bomb walls that nothing needs): with a doorway on two sides 0x245 and 0x252 could only be
# where they are in the game, and 0x24B and 0x25A below them
WALLS = [(0x244, 0x245), (0x251, 0x252)]
# The game's map of it, and the rooms that stay together (the first: 30 rooms, 7 wide and 8 high. The last seven: a passage or side-view rooms)
LAYOUT = """
    60 61 .. 30 31 .. 62 63
    32 64 65 34 35 66 67 37
    38 39 3A 3B 3C 3D 3E 3F
    .. 40 41 42 43 44 45 ..
    .. 46 47 48 49 4A 4B ..
    4C 4D 4E 4F 50 51 52 53
    54 55 56 57 58 59 5A 5B
    5C 68 69 5D 5E 6A 6B 5F
"""
BLOCKS = [(0x230, 0x231, 0x232, 0x234, 0x235, 0x238, 0x239, 0x23A, 0x23B, 0x23C, 0x23D, 0x23E, 0x240, 0x241, 0x242, 0x243, 0x244, 0x246, 0x247, 0x248,
           0x249, 0x24A, 0x24F, 0x250, 0x251, 0x256, 0x257, 0x258, 0x259, 0x25D),
          (0x245, 0x24B), (0x24C, 0x24D, 0x24E, 0x254, 0x255, 0x25C), (0x25A, 0x25B, 0x253, 0x25F), (0x237, 0x23F),
          (0x260, 0x261), (0x262, 0x263), (0x264, 0x265), (0x266, 0x267), (0x268, 0x269), (0x26A, 0x26B)]
ENTRANCE, BOSS = 0x25D, 0x234
STAIRS = [
    ((0x260, 0x261), (0x239, UP, "D8 Before Cueball"), (0x250, UP, "D8 Staircase by Center Zamboni")),
    ((0x262, 0x263), (0x23B, UP, "Outside Boss Door"), (0x251, UP, "D8 Before Passage to Boss")),
    ((0x264, 0x265), (0x243, DOWN, "D8 Dark Room Staircase"), (0x237, DOWN, "D8 Staircase by Blaino")),
    ((0x266, 0x267), (0x231, UP, "D8 Stairs Above Refill Room"), (0x24B, UP, "D8 Blade Room")),
    ((0x268, 0x269), (0x25E, DOWN, "D8 Mimic Passageway Spawned"), (0x253, DOWN, "D8 Beamos Hidden Button Room")),
    ((0x26A, 0x26B), (0x248, DOWN, "D8 Staircase Below Three Peahats"), (0x25F, DOWN, "D8 Pots & Pits Room Stairs")),
]
TOGETHER = [(0x252, 0x23F), (0x23A, 0x23D)]  # the switch and its blocks; the two ways out on the mountain
SWITCHES = [(0x252, (0x237,))]  # the switch, the room whose chest its blocks shut in
TO_ENTRANCE = ("D8 Blaino Room", "D8 Vacuum Room")
LOCK_ROOMS = (0x239, 0x242, 0x243, 0x244, 0x249)
OTHER_LOCKS = 5  # the key blocks in 0x242, 0x243, 0x244 and 0x249, the door to the Cue Ball
MAX_LOCKS = 8


def cut(c, options, r):
    enemy = r.enemy_requirements
    c.kills = {
        0x242: AND(enemy["SNAKE"], enemy["PEAHAT"]), 0x243: enemy["SNAKE"], 0x245: enemy["HIDING_ZOL"], 0x24B: enemy["STALFOS_EVASIVE"],
        0x256: enemy["SNAKE"], 0x25E: enemy["MIMIC"],
    }
    hard, glitched, hell = options.logic in ("hard", "glitched", "hell"), options.logic in ("glitched", "hell"), options.logic == "hell"
    if not hard:  # (the first sword only hurts them with a spin attack or a dash)
        c.kills[0x25E] = AND(enemy["MIMIC"], OR(COUNT(SWORD, 2), PEGASUS_BOOTS))
    # places that span rooms: the first name keeps 0x24D with 0x255 left of the pits, 0x235, 0x23A with 0x240 0x241 0x247
    zamboni, refill, northwest = "D8 Zamboni Intersection", "D8 North Refill Room", "D8 Northwest Area"
    if hard:
        c.drop(northwest, "0x24C")  # (below)
    torches = c.split(zamboni, "D8 Two Torches Room", ["0x246", northwest])  # 0x246
    stairs = c.split(refill, "D8 Stairs Above Refill Room", ["D8 Blade Room"])  # 0x231
    moat = c.split(northwest, "D8 Lava Moat Room", ["D8 Corridor by Lava Ledge Chest"] + (["Outside Boss Door"] if glitched else []))  # 0x23B

    # north
    c.way(0x231, 0x235, stairs, refill, None, None)
    c.room(0x266, stairs)  # the passage from its stairs to 0x24B (Crossed doors: logic/crossed.py)
    cubby = AND(enemy["VIRE"], enemy["SNAKE"])
    if hard:
        cubby = OR(cubby, r.throw_pot)  # throw 4 of the 5 pots to kill 2 ropes and vire
    c.drop(northwest, "D8 Cubby Before Cueball")
    c.through(0x23A, 0x239, northwest, "D8 Cubby Before Cueball", None, puzzle=cubby)
    c.through(0x239, 0x23A, "D8 Cubby Before Cueball", northwest, None)
    c["D8 Cubby Before Cueball"].connect(c[northwest], back=False)  # up the stairs, along the ledge into 0x23A, and off it
    c.way(0x23A, 0x23B, northwest, moat, None, None)
    c.way(0x23B, 0x23C, moat, "D8 Corridor by Lava Ledge Chest", None, None, keys=4)
    if c.original and glitched:  # the lava below the locked door (patches/doors.py has a wall there)
        moat.connect(c["D8 Corridor by Lava Ledge Chest"], OR(r.jesus_jump, AND(r.jesus_buffer, r.lava_swim)) if hell else r.jesus_jump)
    c.way(0x23E, 0x245, "D8 Dodongo Area", "Hidden Arrow Room", None, None)
    c.lock("D8 Before Cueball", "D8 Cueball Room", None, False, keys=7)

    # the dark rooms
    c.way(0x242, 0x243, "D8 Dark West", "D8 Dark Center", None, None)
    c.way(0x244, 0x245, "D8 Dark East (Spark Side)", "Hidden Arrow Room", None, None)
    c.lock("D8 Dark East (Zol Side)", "D8 Dark Center", keys=4)
    c.lock("D8 Dark West", "D8 Dark Between Torches", keys=3)
    c.lock("D8 Dark CBefore Keyblock", "D8 Dark Room Staircase", keys=7)
    if glitched:
        c["D8 Dark Center"].connect(c["D8 Dark East (Zol Side)"], r.hookshot_clip_block, back=False)
    if hell:
        c["D8 Dark CBefore Keyblock"].connect(c["D8 Dark Room Staircase"], r.zoomerang_shovel, back=False)

    # center
    before, vire, peahats = "D8 Before Central Keyblock", "D8 Floating Heart & Vire Area", "D8 Peahat Area"
    c.lock(before, vire, keys=1)
    c.drop(before, peahats)
    c.locks += [(c.locks[-1][0], c[before], c[peahats], None, 1), (c.locks[-1][0], c[peahats], c[before], None, 1)]  # (the same key block)
    if glitched:
        c[before].connect(c[vire], r.super_jump_feather, back=False)
    c.way(0x24A, 0x24B, vire, "D8 Blade Room", None, None, keys=2)
    if c.doors.kind(8, 0x24F, 0x257) == OPEN:
        c.way(0x24F, 0x257, "D8 North of Entrance", "D8 Entrance")
    else:  # (no lava beside it that Link could come through on)
        c.way(0x24F, 0x257, "D8 North of Entrance", "D8 Entrance", FEATHER, FEATHER)

    # southwest
    c.way(0x246, 0x24D, torches, zamboni, None, None)
    c.drop("D8 Hinox Room", "D8 Lava Beamos Room")
    c.through(0x24E, 0x256, "D8 Hinox Room", "D8 Lava Beamos Room", None)
    # (a seed that doesn't pick 0x256 as a kill room has no event there)
    c.through(0x256, 0x24E, "D8 Lava Beamos Room", "D8 Hinox Room", None, puzzle=c.kills[0x256] if c.original else None)
    c.drop("D8 Entrance", "D8 Lava Beamos Room")
    c.through(0x257, 0x256, "D8 Entrance", "D8 Lava Beamos Room", None, puzzle=enemy["VIRE"])
    c.through(0x256, 0x257, "D8 Lava Beamos Room", "D8 Entrance", None)
    if hell and c.doors.kind(8, 0x256, 0x257) == OPEN and 0x256 not in c.doors.kill_rooms[8]:  # the lava above the door (else a wall is there)
        c["D8 Entrance"].connect(c["D8 Lava Beamos Room"], OR(r.jesus_jump, AND(r.jesus_buffer, r.lava_swim_sword)), back=False)
    if hard:  # from the ledge in 0x246 there are bombs left for the vire in 0x24C
        torches_bombs, zamboni_bombs = (Location("D8 %s (Bombs Left)" % name, dungeon=8) for name in ("Two Torches Room", "Zamboni Intersection"))
        c[northwest].connect(torches_bombs, back=False)
        if not c.doors.moves(8, 0x246, 0x24D):
            c.through(0x246, 0x24D, torches_bombs, zamboni_bombs, None)
        elif c.doors.across(8, 0x246, 0x24D)[0] == 0x24D and c.doors.kindAt(8, 0x246, 0x246, 0x24D) == OPEN:
            torches_bombs.connect(zamboni_bombs, back=False)
        zamboni_bombs.connect(c["0x24C"], AND(r.miniboss_requirements["ROLLING_BONES"], enemy["VIRE"]), back=False)

    # southeast. (0x258: its button opens both shutters)
    pots = "D8 Sparks Hidden Button Room"
    c.drop("D8 Entrance", pots)
    c.through(0x257, 0x258, "D8 Entrance", pots, None, puzzle=enemy["VIRE"])
    c.through(0x258, 0x257, pots, "D8 Entrance", r.pot)
    c.way(0x258, 0x259, pots, "D8 Lava Chest Room", None, None, puzzle=r.pot)
    c.way(0x258, 0x25E, pots, "D8 Mimic Room", None, None, puzzle=r.pot)
    c.way(0x259, 0x25A, "D8 Lava Chest Room", "D8 West of Chasm Zamboni")
    c.way(0x251, 0x252, "D8 Before Passage to Boss", "D8 Switch Room", None, None)
    c.way(0x252, 0x25A, "D8 Switch Room", "D8 East of Chasm Zamboni", None, None)
