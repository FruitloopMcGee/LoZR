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
    # Crossed doors only (ONLY_CROSSED), as CUTS makes them. (0x239 keeps its side of the Cue Ball's door where no other doorway is)
    (0x232, 0x238, "v", 1, 1, OPEN),
    (0x238, 0x239, "h", 3, 5, OPEN),
    (0x23A, 0x241, "v", 1, 1, OPEN),
    (0x23C, 0x23D, "h", 3, 3, OPEN),
    (0x240, 0x241, "h", 2, 2, OPEN),
    (0x241, 0x242, "h", 3, 3, BOMBABLE),
    (0x241, 0x247, "v", 1, 1, OPEN),
    (0x242, 0x248, "v", 4, 4, BOMBABLE),
    (0x243, 0x249, "v", 1, 1, BOMBABLE),
    (0x245, 0x24B, "v", 4, 4, OPEN),
    (0x247, 0x248, "h", 3, 3, OPEN),
    (0x24C, 0x254, "v", 1, 1, OPEN),
    (0x24D, 0x24E, "h", 3, 3, OPEN),
    (0x24D, 0x255, "v", 1, 1, OPEN),
    (0x253, 0x25B, "v", 7, 7, OPEN),
    (0x254, 0x255, "h", 3, 3, OPEN),
    (0x254, 0x25C, "v", 1, 1, OPEN),
    (0x257, 0x25D, "v", 4, 4, OPEN),
    (0x25A, 0x25B, "h", 3, 3, OPEN),
    (0x25B, 0x25F, "v", 7, 7, OPEN),
]
ONLY_CROSSED = 20
KILL_ROOMS = (0x242, 0x243, 0x245, 0x24B, 0x256, 0x25E)
# (0x256 shuts in the game, but only its door to 0x24E: that one is a puzzle's here)
ORIGINAL_KILL_ROOMS = (0x242, 0x243, 0x245)
WARPS = ((0x23A, 0x000), (0x000, 0x23A), (0x23D, 0x000), (0x000, 0x23D))  # (tests: the two back exits and the ledge outside)
# Crossed doors: these lead elsewhere, or are a wall. All of them but the one between the dark rooms 0x242 and 0x243 (the way to 0x243's
# stairs goes on beside it)
MOVES = [doorway[:2] for doorway in DOORWAYS if doorway[:2] != (0x242, 0x243)]
WALLS = []
# The game's map of it, and the rooms that stay together: what the hole fillers in 0x250 lead to, the boss's, the ledge from 0x23C into
# 0x235, the dark ledge from 0x242 into 0x243, Blaino's. The last six: a passage's side-view rooms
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
BLOCKS = [(0x248, 0x249, 0x24A, 0x24F, 0x250, 0x251), (0x230, 0x234, 0x23B), (0x235, 0x23C), (0x242, 0x243), (0x237, 0x23F),
          (0x260, 0x261), (0x262, 0x263), (0x264, 0x265), (0x266, 0x267), (0x268, 0x269), (0x26A, 0x26B)]
# What closes the other ways between two blocks (walkways, ledges, lava beside a doorway), and new ways instead inside a room, so that
# Link can leave each part of it: (room, ((x, y, object), ...)). In a crossed dungeon always, whatever is beside the room
CUTS = [
    (0x235, ((4, 6, 0x0D), (4, 7, 0x22))),  # from the ledge to the right part and back
    (0x238, ((9, 5, 0x24), (9, 6, 0x24), (9, 3, 0xF3))),  # the door is higher up: no other doorway is at 5
    (0x239, ((0, 5, 0xF6), (9, 4, 0xF7), (5, 0, 0x12), (6, 0, 0x12), (7, 0, 0x12), (8, 0, 0x12), (9, 0, 0x16), (5, 1, 0x0D), (6, 1, 0x0D),
             (9, 1, 0x10), (6, 2, 0x21))),  # the ledge leads round to the stairs
    (0x23A, ((0, 0, 0x25), (0, 1, 0x23), (1, 2, 0x98), (9, 3, 0x26), (9, 4, 0xF7), (9, 6, 0x24), (1, 7, 0xF5), (3, 7, 0x22), (4, 7, 0x22),
             (5, 7, 0x22), (7, 7, 0x22), (8, 7, 0x22), (9, 7, 0x28))),  # steps up to the ledge to hook the chest from
    (0x23B, ((0, 3, 0x23), (0, 4, 0xF6), (0, 6, 0x23), (0, 7, 0x27), (9, 5, 0x24), (9, 6, 0x24), (9, 7, 0x28))),
    (0x23C, ((0, 5, 0x23), (0, 6, 0x23), (0, 7, 0x27), (2, 3, 0x0D), (8, 4, 0x0D), (9, 0, 0x03), (9, 1, 0x03), (9, 2, 0x26), (9, 3, 0xF7))),
    (0x23D, ((0, 0, 0x25), (0, 1, 0x23), (0, 2, 0x25), (0, 3, 0xF6), (2, 1, 0x0D), (2, 2, 0x98), (8, 4, 0x0D), (8, 5, 0x98), (9, 0, 0x26),
             (9, 1, 0x24), (9, 2, 0x24), (9, 4, 0x24), (9, 5, 0x26), (9, 6, 0x24), (9, 7, 0x28))),  # steps up to the ledge, one on each side of the chest
    (0x23E, ((0, 0, 0x03), (0, 1, 0x03), (0, 2, 0x03), (0, 3, 0x03), (0, 4, 0x03), (0, 5, 0x25), (0, 6, 0x23), (0, 7, 0x27),
             (8, 5, 0x0D), (7, 6, 0x0D), (8, 6, 0x0D))),  # a corner that does not break
    (0x240, (*((x, 0, 0x03) for x in range(10)), *((x, y, 0x03) for x in (0, 1) for y in range(1, 8)), (3, 1, 0x21), (9, 1, 0x26), (9, 2, 0xF7))),
    (0x241, ((0, 0, 0x25), (0, 1, 0x23), (0, 2, 0xF6), (1, 0, 0xF4), (3, 0, 0x21), (4, 0, 0x21), (5, 0, 0x21), (7, 0, 0x21), (8, 0, 0x21),
             (9, 0, 0x26), (0, 7, 0x27), (1, 7, 0xF5), (7, 7, 0x22), (8, 7, 0x22), (9, 7, 0x28), (8, 3, 0x0D), (8, 4, 0x0D))),
    (0x243, ((9, 4, 0x24), (9, 5, 0x24), (9, 6, 0x24), (9, 7, 0x28))),
    (0x244, ((0, 5, 0x23), (0, 6, 0x23), (0, 7, 0x27), (1, 6, 0x07))),
    (0x245, ((4, 7, 0xF5),)),
    (0x246, tuple((x, y, 0x03) for y in (0, 1) for x in range(6))),
    (0x247, ((0, 0, 0x25), (1, 0, 0xF4), (3, 0, 0x21), (7, 0, 0x21), (8, 0, 0x21), (9, 0, 0x26), (9, 1, 0x24), (9, 2, 0x24), (9, 3, 0xF7),
             (5, 4, 0x0D))),  # a gap in the blocks: over the lava and back
    (0x248, ((0, 0, 0x25), (0, 1, 0x23), (0, 2, 0x23), (0, 3, 0xF6), (4, 1, 0x0D), (5, 1, 0x0D), (1, 4, 0x0D),
             (1, 5, 0xA6))),  # (a block away from the doorway)
    (0x249, ((1, 1, 0x0D), (2, 1, 0x0D))),
    (0x24B, ((4, 0, 0xF4),)),
    (0x24D, ((1, 5, 0xB0), (1, 6, 0x0D), (0, 7, 0x27), (1, 7, 0xF5), (3, 7, 0x28))),  # (no pit in the doorway)
    (0x24F, ((0, 7, 0x27), (1, 7, 0x22), (2, 7, 0x22), (3, 7, 0x22), (4, 7, 0xF5), (6, 7, 0x22))),
    # both ledges below are one, and Link can jump off it by the stairs to where the hole filler starts
    (0x250, ((5, 6, 0x0D), (9, 6, 0x0F), (6, 7, 0x22), (7, 7, 0x22), (8, 7, 0x22), (9, 7, 0x22))),
    (0x251, ((0, 6, 0x0F), (1, 6, 0x0F), (4, 6, 0x0F), *((x, 7, 0x22) for x in range(9)))),
    (0x255, ((0, 0, 0x25), (1, 0, 0xF4), (3, 0, 0x21))),
    (0x256, ((9, 0, 0x26), (9, 1, 0x24), (9, 2, 0x24))),
    (0x257, ((0, 0, 0x25), (1, 0, 0x21), (2, 0, 0x21), (3, 0, 0x21), (4, 0, 0xF4), (6, 0, 0x21), (0, 1, 0x23), (0, 2, 0x23))),
    (0x258, ((7, 0, 0x03), (8, 0, 0x03), (9, 0, 0x03))),
    (0x259, (*((x, 0, 0x03) for x in range(10)), (8, 1, 0x03), (9, 1, 0x03), (8, 6, 0x03), (9, 6, 0x03), (8, 7, 0x03), (9, 7, 0x03))),
    (0x25A, ((5, 5, 0xB0), (6, 5, 0xB0), (7, 5, 0xAE), (5, 6, 0x0D), (6, 6, 0x0D), (7, 6, 0x0D), (8, 6, 0x0D))),  # a way back round the pit
]
ENTRANCE, BOSS = 0x25D, 0x234
STAIRS = [
    ((0x260, 0x261), (0x239, UP, "D8 Before Cueball"), (0x250, UP, "D8 Staircase by Center Zamboni")),
    ((0x262, 0x263), (0x23B, UP, "Outside Boss Door"), (0x251, UP, "D8 Before Passage to Boss")),
    ((0x264, 0x265), (0x243, DOWN, "D8 Dark Room Staircase"), (0x237, DOWN, "D8 Staircase by Blaino")),
    ((0x266, 0x267), (0x231, UP, "D8 Stairs Above Refill Room"), (0x24B, UP, "D8 Blade Room")),
    ((0x268, 0x269), (0x25E, DOWN, "D8 Mimic Passageway Spawned"), (0x253, DOWN, "D8 Beamos Hidden Button Room")),
    ((0x26A, 0x26B), (0x248, DOWN, "D8 Staircase Below Three Peahats"), (0x25F, DOWN, "D8 Pots & Pits Room Stairs")),
]
# New stairs (doorrando.Doors.new_stairs): {room: [(x, y, the place in the logic there)]}: free floor in a corner, where nobody has to go. All of a
# room's at once leave its ways open. Rooms with stairs of the game's own (STAIRS) are here too. Not here: the rooms behind the boss, those with no such floor
# (pits, lava, pots, cracked floor, the way of a spark, a spike trap or the Cue Ball)
SPOTS = {
    0x231: [(7, 4, "D8 Stairs Above Refill Room")],
    0x235: [(8, 6, "D8 North Refill Room"), (8, 1, "D8 North Refill Room")],
    0x237: [(1, 5, "D8 Staircase by Blaino"), (8, 6, "D8 Before Pegs After Blaino"), (1, 2, "D8 Blaino Reward Ledge")],
    0x239: [(2, 6, "D8 Before Cueball")],
    0x23A: [(2, 1, "D8 Northwest Area"), (7, 2, "D8 Ledge by NW Exit")],
    0x23B: [(8, 6, "D8 Lava Moat Room"), (1, 6, "D8 Lava Moat Room"), (4, 3, "Outside Boss Door")],
    0x23D: [(1, 6, "D8 Dodongo Room")],
    0x23E: [(8, 6, "D8 Dodongo Area")],
    0x23F: [(8, 6, "D8 Blaino Room")],
    0x240: [(3, 2, "D8 Laser Chest Room")],
    0x241: [(6, 6, "D8 Statue Eye Room"), (3, 6, "D8 Statue Eye Room")],
    0x242: [(1, 1, "D8 Dark West")],
    0x243: [(8, 6, "D8 Dark Center"), (8, 1, "D8 Dark Between Torches")],
    0x244: [(1, 6, "D8 Dark East (Zol Side)"), (1, 1, "D8 Dark East (Zol Side)"), (7, 5, "D8 Dark East (Spark Side)")],
    0x245: [(8, 1, "Hidden Arrow Room"), (1, 6, "Hidden Arrow Room"), (8, 6, "Hidden Arrow Room")],
    0x246: [(7, 1, "D8 Two Torches Room")],
    0x247: [(1, 6, "D8 Pushblock Refill Room, West"), (8, 6, "D8 Pushblock Refill Room, East")],
    0x248: [(8, 1, "D8 Peahat Area"), (1, 1, "D8 Peahat Area")],
    0x24A: [(8, 6, "D8 Floating Heart & Vire Area"), (5, 6, "D8 Floating Heart & Vire Area")],
    0x24C: [(5, 3, "D8 Southwest Vire Room")],
    0x24E: [(1, 6, "D8 Hinox Room"), (8, 6, "D8 Hinox Room")],
    0x24F: [(1, 1, "D8 Pushblock Chest Area")],
    0x251: [(6, 1, "D8 Before Passage to Boss"), (2, 3, "D8 Before Passage to Boss")],
    0x252: [(7, 1, "D8 Switch Room")],
    0x256: [(1, 1, "D8 Lava Beamos Room")],
    0x257: [(8, 6, "D8 Vire Room"), (1, 6, "D8 Vire Room")],
    0x259: [(1, 2, "D8 Lava Chest Room")],
    0x25A: [(7, 1, "D8 East of Chasm Zamboni"), (1, 5, "D8 West of Chasm Zamboni")],
    0x25B: [(1, 1, "D8 Smasher Room"), (1, 6, "D8 Smasher Room")],
    0x25C: [(7, 1, "D8 Vacuum Room")],
    0x25D: [(7, 4, "D8 Entrance"), (2, 4, "D8 Entrance")],
    0x25E: [(3, 1, "D8 Mimic Room"), (6, 1, "D8 Mimic Room")],
}
STAIRS_AT = {0x231: (7, 1), 0x237: (2, 4), 0x239: (4, 1), 0x23B: (5, 3), 0x243: (4, 6), 0x248: (1, 6), 0x24B: (5, 4), 0x250: (7, 6), 0x251: (8, 1), 0x253: (1, 1),
             0x25E: (8, 1), 0x25F: (1, 6)}  # (in cells of 16x16)
TOGETHER = [(0x252, 0x23F), (0x23A, 0x23D)]  # the switch and its blocks; the two ways out on the mountain
SWITCHES = [(0x252, (0x237,))]  # the switch, the room whose chest its blocks shut in
TO_ENTRANCE = ("D8 Blaino Room", "D8 Vacuum Room")
LOCK_ROOMS = (0x242, 0x243, 0x249)  # (crossed: not the door to the Cue Ball and the key block in 0x244)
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
    if c.number in c.doors.links:
        return _cutCrossed(c, r, glitched)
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


def _cutCrossed(c, r, glitched):
    """The dungeon in the blocks of rooms it falls into (BLOCKS), with the walls and the new ways of CUTS"""
    enemy, boss = r.enemy_requirements, r.miniboss_requirements
    entrance, zamboni, dodongos, northwest, boss_door = "D8 Entrance", "D8 Zamboni Intersection", "D8 Dodongo Area", "D8 Northwest Area", "Outside Boss Door"
    ledge_c, refill, slime, peahats = "D8 Ledge West of Dodongos", "D8 North Refill Room", "D8 Corridor by Lava Ledge Chest", "D8 Peahat Area"
    before_b, before_c, center = "D8 Staircase by Center Zamboni", "D8 Before Passage to Boss", "D8 North of Entrance"
    cueball, cubby, before_cueball, nm_chest = "D8 Cueball Room", "D8 Cubby Before Cueball", "D8 Before Cueball", "D8 Two Torch Zamboni Puzzle"
    pots, chest_room, pots_pits = "D8 Sparks Hidden Button Room", "D8 Lava Chest Room", "D8 Pots & Pits Room Door"
    west, east, smasher, hinox, bones = "D8 West of Chasm Zamboni", "D8 East of Chasm Zamboni", "D8 Smasher Room", "D8 Hinox Room", "D8 Rolling Bones Room"
    blade, arrow, dark_west, dark_center = "D8 Blade Room", "Hidden Arrow Room", "D8 Dark West", "D8 Dark Center"

    # the places that span rooms: the first name keeps 0x25D, 0x24D, 0x23E, 0x23A
    vire = c.split(entrance, "D8 Vire Room", [])                                        # 0x257
    nook = c.split(entrance, "D8 Vire Room, North Door", [])                            # and behind its lava
    torches = c.split(zamboni, "D8 Two Torches Room", ["0x246"])                        # 0x246
    spark_west = c.split(zamboni, "D8 Southwest Spark & Pit Room, West", ["D8 Southwest Spark & Pit Room"])  # 0x255
    stairs = c.split(refill, "D8 Stairs Above Refill Room", [blade])                    # 0x231
    lava_east = c.split(dodongos, "D8 Corridor by Dodongos", [ledge_c])                 # 0x23C, right of the lava
    dodongo_room = c.split(dodongos, "D8 Dodongo Room", ["D8 Ledge Above Dodongos"])    # 0x23D
    moat = c.split(northwest, "D8 Lava Moat Room", [boss_door] if glitched else [])     # 0x23B
    laser = c.split(northwest, "D8 Laser Chest Room", ["0x240"])                        # 0x240
    owl = c.split(northwest, "D8 Statue Eye Room", c.checks(0x241))                      # 0x241
    blocks_west = c.split(northwest, "D8 Pushblock Refill Room, West", [])              # 0x247
    blocks_east = c.split(peahats, "D8 Pushblock Refill Room, East", [])                # and right of its lava
    chest_east = c.split(chest_room, "D8 Lava Chest Room, East", [])                    # 0x259, right of the lava
    cueball_west = c.split(cueball, "D8 Cueball Room, West", [])                        # 0x238, left of its lava
    in_lava, out_lava = c.drop(west, chest_room)

    c.apart({
        entrance: 0x25D, vire: 0x257, nook: 0x257, "D8 Lava Beamos Room": 0x256, hinox: 0x24E, zamboni: 0x24D, torches: 0x246, spark_west: 0x255,
        "D8 Southwest Spark & Pit Room": 0x255, bones: 0x254, "D8 Southwest Vire Room": 0x24C, "D8 Vacuum Room": 0x25C, pots: 0x258, chest_room: 0x259,
        chest_east: 0x259, west: 0x25A, east: 0x25A, smasher: 0x25B, "D8 Mimic Room": 0x25E, "D8 Mimic Passageway Spawned": 0x25E,
        "D8 Beamos Hidden Button Room": 0x253, "D8 Pots & Pits Room": 0x25F, pots_pits: 0x25F, "D8 Pots & Pits Room Stairs": 0x25F,
        "D8 Staircase Below Three Peahats": 0x248, center: 0x250, before_b: 0x250, before_cueball: 0x239, before_c: 0x251, "D8 Switch Room": 0x252,
        "D8 Switch": 0x252, "D8 Pushblock Chest Area": 0x24F, "D8 Bombwall Corridor": 0x24F, "D8 Before Central Keyblock": 0x249, "D8 Useless Ledge": 0x249,
        peahats: 0x248, "D8 Floating Heart & Vire Area": 0x24A, blade: 0x24B, arrow: 0x245, "D8 Dark East (Zol Side)": 0x244,
        "D8 Dark East (Spark Side)": 0x244, dark_center: 0x243, "D8 Dark Between Torches": 0x243, "D8 Dark CBefore Keyblock": 0x243, dark_west: 0x242,
        "D8 Dark Room Staircase": 0x243, "D8 Staircase by Blaino": 0x237, "D8 Blaino Room": 0x23F, "D8 Before Pegs After Blaino": 0x237,
        "D8 Blaino Reward Ledge": 0x237, dodongos: 0x23E, dodongo_room: 0x23D, "D8 Ledge Above Dodongos": 0x23D, lava_east: 0x23C, ledge_c: 0x23C,
        slime: 0x23C, refill: 0x235, "D8 Lava Ledge": 0x235, stairs: 0x231, northwest: 0x23A, "D8 Ledge by NW Exit": 0x23A, laser: 0x240, owl: 0x241,
        blocks_west: 0x247, blocks_east: 0x247, moat: 0x23B, boss_door: 0x23B, cubby: 0x239, cueball: 0x238, cueball_west: 0x238, nm_chest: 0x232, "D8 Boss Room": 0x234,
        "D8 Instrument Room": 0x230,
    })

    # inside the rooms
    vire.connect(nook, FEATHER)
    c[ledge_c].connect((c[slime], c[refill]))
    blocks_west.connect(blocks_east, FEATHER)
    c[cubby].connect(c[before_cueball], back=False)
    c[northwest].connect(c["D8 Ledge by NW Exit"], HOOKSHOT, back=None)
    dodongo_room.connect(c["D8 Ledge Above Dodongos"])
    c[cueball].connect(cueball_west, FEATHER)
    c[chest_room].connect(chest_east, out_lava, back=in_lava)
    c.drop(east, west)
    c[east].connect(c[west])
    c[before_c].connect(c[before_b])
    c[before_b].connect(c[center], back=False)  # off the ledge
    # Blaino: down to him from the stairs, back only over the switch blocks behind him
    c.drop("D8 Staircase by Blaino", "D8 Blaino Room")
    c["D8 Staircase by Blaino"].connect(c["D8 Blaino Room"], back=False)
    c["D8 Blaino Reward Ledge"].connect(c["D8 Staircase by Blaino"], back=False)

    # the key blocks
    c.lock(dark_west, "D8 Dark Between Torches", keys=3)
    c.lock("D8 Dark CBefore Keyblock", "D8 Dark Room Staircase", keys=7)
    before, heart = "D8 Before Central Keyblock", "D8 Floating Heart & Vire Area"
    c.lock(before, heart, keys=1)
    c.drop(before, peahats)
    c.locks += [(c.locks[-1][0], c[before], c[peahats], None, 1), (c.locks[-1][0], c[peahats], c[before], None, 1)]  # (the same key block)
    if glitched:
        c[before].connect(c[heart], r.super_jump_feather, back=False)
    if c.options.logic == "hell":
        c["D8 Dark CBefore Keyblock"].connect(c["D8 Dark Room Staircase"], r.zoomerang_shovel, back=False)

    # the doorways
    c.way(0x231, 0x235, stairs, refill, None, None)
    c.through(0x232, 0x238, nm_chest, cueball_west, None)
    c.through(0x238, 0x232, cueball_west, nm_chest, None, puzzle=boss["CUE_BALL"])
    c.through(0x238, 0x239, cueball, before_cueball, None, puzzle=boss["CUE_BALL"])
    c.through(0x239, 0x238, before_cueball, cueball, None)
    c.through(0x23A, 0x239, northwest, cubby, None, puzzle=AND(enemy["VIRE"], enemy["SNAKE"]))
    c.through(0x239, 0x23A, cubby, northwest, None)
    c.way(0x23A, 0x23B, northwest, moat, None, None)
    c.way(0x23B, 0x23C, moat, slime, None, None)
    c.way(0x23A, 0x241, northwest, owl, None, None)
    c.way(0x23C, 0x23D, lava_east, dodongo_room, None, None)
    c.way(0x23E, 0x245, dodongos, arrow, None, None)
    c.way(0x240, 0x241, laser, owl, None, None)
    c.way(0x241, 0x242, owl, dark_west, None, None)
    c.way(0x241, 0x247, owl, blocks_west, None, None)
    c.way(0x242, 0x243, dark_west, dark_center, None, None)
    c.way(0x242, 0x248, dark_west, peahats, None, None)
    c.way(0x243, 0x249, dark_center, peahats, None, None)
    c.way(0x244, 0x245, "D8 Dark East (Spark Side)", arrow, None, None)
    c.way(0x245, 0x24B, arrow, blade, None, None)
    c.way(0x246, 0x24D, torches, zamboni, None, None)
    c.way(0x247, 0x248, blocks_east, peahats, None, None)
    c.way(0x24A, 0x24B, heart, blade, None, None)
    c.way(0x24F, 0x257, center, nook, None, None)
    c.way(0x251, 0x252, before_c, "D8 Switch Room", None, None)
    c.way(0x252, 0x25A, "D8 Switch Room", east, None, None)
    c.through(0x24C, 0x254, "D8 Southwest Vire Room", bones, None)
    c.through(0x254, 0x24C, bones, "D8 Southwest Vire Room", None, puzzle=boss["ROLLING_BONES"])
    c.through(0x24D, 0x24E, zamboni, hinox, None)
    c.through(0x24E, 0x24D, hinox, zamboni, None, puzzle=boss["HINOX"])
    c.way(0x24D, 0x255, zamboni, spark_west, None, None)
    c.through(0x254, 0x255, bones, spark_west, None, puzzle=boss["ROLLING_BONES"])
    c.through(0x255, 0x254, spark_west, bones, None)
    c.through(0x254, 0x25C, bones, "D8 Vacuum Room", None, puzzle=boss["ROLLING_BONES"])
    c.through(0x25C, 0x254, "D8 Vacuum Room", bones, None)
    c.through(0x24E, 0x256, hinox, "D8 Lava Beamos Room", None)
    c.through(0x256, 0x24E, "D8 Lava Beamos Room", hinox, None, puzzle=c.kills[0x256])
    c.through(0x257, 0x256, vire, "D8 Lava Beamos Room", None, puzzle=enemy["VIRE"])
    c.through(0x256, 0x257, "D8 Lava Beamos Room", vire, None)
    c.through(0x257, 0x258, vire, pots, None, puzzle=enemy["VIRE"])
    c.through(0x258, 0x257, pots, vire, None)
    c.way(0x257, 0x25D, vire, entrance, None, None)
    c.way(0x258, 0x259, pots, chest_room, None, None, puzzle=r.pot)
    c.way(0x258, 0x25E, pots, "D8 Mimic Room", None, None, puzzle=r.pot)
    c.way(0x259, 0x25A, chest_east, west, None, None)
    c.through(0x25A, 0x25B, east, smasher, None)
    c.through(0x25B, 0x25A, smasher, east, None, puzzle=boss["SMASHER"])
    c.through(0x253, 0x25B, "D8 Beamos Hidden Button Room", smasher, None, puzzle=r.pot)
    c.through(0x25B, 0x253, smasher, "D8 Beamos Hidden Button Room", None, puzzle=boss["SMASHER"])
    ropes = AND(OR(FEATHER, r.pot), enemy["SNAKE"])
    if c.options.logic in ("hard", "glitched", "hell"):
        ropes = OR(ropes, r.throw_pot, AND(FEATHER, r.shield_bump))  # use 4 pots to kill 4 ropes, or bump them into pits with shield
    c.through(0x25F, 0x25B, pots_pits, smasher, None, puzzle=ropes)
    c.through(0x25B, 0x25F, smasher, pots_pits, None, puzzle=boss["SMASHER"])
