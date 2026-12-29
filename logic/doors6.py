"""Door rando in Face Shrine (doorrando.py)."""
from logic.location import Location
from logic.requirements import *
from logic.doorkinds import OPEN, KEY, BOMBABLE, DOWN

DOORWAYS = [
    (0x1B0, 0x1B2, "v", 3, 3, OPEN),
    (0x1B1, 0x1B7, "v", 5, 5, OPEN),
    (0x1B2, 0x1B3, "h", 4, 4, OPEN),
    (0x1B2, 0x1B8, "v", 4, 4, OPEN),
    (0x1B7, 0x1BF, "v", 2, 2, OPEN),
    (0x1B8, 0x1C0, "v", 4, 4, OPEN),
    (0x1B9, 0x1BA, "h", 3, 3, OPEN),
    (0x1BA, 0x1BB, "h", 3, 3, OPEN),
    (0x1BF, 0x1C7, "v", 2, 2, OPEN),
    (0x1C0, 0x1C1, "h", 4, 4, OPEN),
    (0x1C1, 0x1C2, "h", 4, 4, BOMBABLE),
    (0x1C3, 0x1CA, "v", 6, 6, OPEN),
    (0x1C4, 0x1CB, "v", 4, 4, OPEN),
    (0x1C6, 0x1C7, "h", 4, 4, OPEN),
    (0x1C8, 0x1C9, "h", 1, 1, OPEN),
    (0x1C9, 0x1CF, "v", 7, 7, OPEN),
    (0x1CA, 0x1CB, "h", 5, 5, OPEN),
    (0x1CC, 0x1D0, "v", 4, 4, KEY),
    (0x1CD, 0x1D1, "v", 7, 7, OPEN),
    (0x1CE, 0x1D2, "v", 4, 4, OPEN),
    (0x1CF, 0x1D3, "v", 7, 7, OPEN),
    (0x1D0, 0x1D1, "h", 4, 4, OPEN),
    (0x1D0, 0x1D6, "v", 4, 4, OPEN),
    (0x1D1, 0x1D7, "v", 3, 3, OPEN),
    (0x1D3, 0x1D4, "h", 3, 3, OPEN),
    (0x1D4, 0x1D5, "h", 3, 3, OPEN),
    (0x1D5, 0x1D6, "h", 3, 3, OPEN),
    # Crossed doors only (ONLY_CROSSED), as CUTS makes them. (The last: two that have no other side in the game. 0x1BD's leads back to 0x1CC there: 02:7A55)
    (0x1B3, 0x1B9, "v", 4, 4, OPEN),
    (0x1B4, 0x1BB, "v", 4, 4, OPEN),
    (0x1B6, 0x1BE, "v", 1, 1, OPEN),
    (0x1B8, 0x1B9, "h", 1, 1, OPEN),
    (0x1BB, 0x1C3, "v", 7, 7, KEY),
    (0x1BD, 0x1C5, "v", 4, 4, OPEN),
    (0x1BE, 0x1C6, "v", 1, 1, KEY),
    (0x1C1, 0x1C8, "v", 4, 4, OPEN),
    (0x1C5, 0x1CC, "v", 4, 4, BOMBABLE),
    (0x1C8, 0x1CE, "v", 4, 4, OPEN),
    (0x1CB, 0x1BD, "v", 4, 4, OPEN),
]
ONLY_CROSSED = 11
# (0x1D3 and 0x1D6 shut only one of their doorways in the game, so they are no kill rooms here: that one is a puzzle)
KILL_ROOMS = (0x1BF, 0x1C0, 0x1C2, 0x1C3, 0x1C7, 0x1CA, 0x1CB, 0x1CC, 0x1D1, 0x1D2, 0x1D7)
ORIGINAL_KILL_ROOMS = (0x1BF, 0x1C7, 0x1CA, 0x1CB, 0x1D1, 0x1D2, 0x1D7)
WARPS = ((0x1B0, 0x06C),)  # (tests: the back stairs to the raft island)
OTHER_LOCKS = 2  # the key blocks in 0x1C3 and 0x1C6
MAX_LOCKS = 4
# Crossed doors: every doorway leads elsewhere, or is a wall
MOVES = [doorway[:2] for doorway in DOORWAYS]
WALLS = []
# The game's map of it, and the rooms that stay together: the instrument's, the boss's and the one before him. The first six: the passages' side-view rooms
LAYOUT = """
    D8 D9 DA DB DC DD .. ..
    B0 .. .. .. .. .. .. B1
    B2 B3 .. B4 B5 .. B6 B7
    B8 B9 BA BB BC BD BE BF
    C0 C1 C2 C3 C4 C5 C6 C7
    .. C8 C9 CA CB CC CD ..
    .. CE CF .. .. D0 D1 ..
    .. D2 D3 D4 D5 D6 D7 ..
"""
BLOCKS = [(0x1B5, 0x1BC, 0x1C4), (0x1D8, 0x1D9), (0x1DA, 0x1DB), (0x1DC, 0x1DD)]


def _box(x, y, width, height, tile):
    return [(x + i, y + j, tile) for j in range(height) for i in range(width)]


# What closes the other ways between two rooms (the walkways round 0x1BA, the long hall in 0x1C9 and 0x1CF, the water, the ledges), and new ways
# instead inside a room. The switch blocks (one state for the whole dungeon, whichever rooms are in it) never stand between two doorways or
# stairs of a room: only a chest or the statue eyes' switch can be behind them
CUTS = [
    # the way east as wide as other doorways. One peg of the other colour: a way both when they are up and when they are down
    (0x1B2, ((3, 4, 0xDC), (9, 4, 0xF7), (9, 6, 0x28))),
    (0x1B3, ((0, 0, 0x17), (0, 4, 0xF6), (0, 6, 0x23), *_box(4, 6, 2, 1, 0x0D), (0, 7, 0x27), *_box(1, 7, 3, 1, 0x22), (4, 7, 0xF5), (6, 7, 0x28),
             (7, 7, 0x15), (8, 7, 0x13), (9, 7, 0x14))),
    # a wall round it, and a doorway instead of the walkway to it
    (0x1B4, ((0, 0, 0x25), *_box(1, 0, 2, 1, 0x21), (3, 0, 0xC7), *_box(4, 0, 2, 1, 0x21), (6, 0, 0xC7), *_box(7, 0, 2, 1, 0x21), (9, 0, 0x26),
             *_box(0, 1, 1, 6, 0x23), *_box(9, 1, 1, 6, 0x24), (0, 7, 0x27), *_box(1, 7, 3, 1, 0x22), (4, 7, 0xF5), *_box(6, 7, 3, 1, 0x22), (9, 7, 0x28))),
    (0x1B6, (*_box(2, 5, 7, 2, 0x0D), (0, 7, 0x27), (1, 7, 0xF5), *_box(3, 7, 6, 1, 0x22), (9, 7, 0x28))),
    # (the pots are in reach always, too)
    (0x1B8, (*_box(6, 0, 3, 1, 0x21), (9, 0, 0x26), *_box(6, 1, 3, 1, 0x0D), (9, 1, 0xF7), (9, 2, 0x0C), (9, 3, 0x24), (6, 5, 0xDB))),
    (0x1B9, ((0, 0, 0x25), *_box(1, 0, 3, 1, 0x21), (4, 0, 0xF4), (6, 0, 0x26), *_box(7, 0, 3, 2, 0x03), (0, 1, 0xF6), (0, 2, 0x0A), (0, 3, 0x23),
             *_box(7, 6, 3, 2, 0x03))),
    (0x1BA, (*_box(0, 0, 10, 2, 0x03), *_box(0, 6, 10, 2, 0x03))),  # (the walkways above and below it go)
    (0x1BB, (*_box(0, 0, 3, 2, 0x03), (4, 0, 0xF4), (6, 4, 0x2B), *_box(7, 4, 1, 3, 0x0D), *_box(4, 5, 2, 3, 0x03), *_box(6, 5, 1, 2, 0x23),
             *_box(0, 6, 4, 2, 0x03), (6, 7, 0x27), (7, 7, 0xED), (9, 7, 0x28))),  # the owl, that was on the walkway, and the statue: MOVED_ENTITIES
    # steps out of the water
    (0x1BE, ((0, 0, 0x25), (1, 0, 0xF4), (3, 0, 0x25), *_box(4, 0, 4, 1, 0x21), (8, 0, 0x26), *_box(9, 0, 1, 6, 0x03), (4, 4, 0x98), *_box(5, 4, 3, 1, 0x22),
             *_box(2, 5, 3, 1, 0x0D), *_box(5, 5, 1, 2, 0x24), *_box(6, 5, 3, 3, 0x03), (4, 6, 0x0D), (0, 7, 0x27), (1, 7, 0xED), (4, 7, 0x22), (5, 7, 0x28))),
    (0x1BF, (*_box(7, 6, 2, 1, 0x0D), (9, 6, 0x24), *_box(7, 7, 2, 1, 0x22), (9, 7, 0x28))),
    (0x1C0, ((6, 3, 0xDB),)),  # (a way both when the pegs are up and when they are down)
    # where the steps from the walkway were is more of the room. And a way both when the pegs are up and when they are down
    (0x1C1, (*_box(6, 0, 3, 1, 0x21), (9, 0, 0x26), *_box(6, 1, 1, 2, 0x0D), *_box(9, 1, 1, 2, 0x24), *_box(7, 2, 2, 1, 0x0D), (4, 5, 0xDC), (1, 4, 0x0D), (4, 6, 0x0D),
             *_box(1, 7, 3, 1, 0x22), (4, 7, 0xF5), (5, 7, 0x08), *_box(6, 7, 2, 1, 0x22))),
    (0x1C3, ((7, 0, 0xEC), (9, 0, 0x26), (8, 1, 0x0D))),  # (the key block, too)
    (0x1C6, ((0, 0, 0x25), (1, 0, 0xEC), *_box(4, 0, 5, 1, 0x21), (1, 1, 0x0D), (4, 1, 0x23), (5, 1, 0x1B), *_box(1, 3, 2, 1, 0x0D), (3, 3, 0x10),
             (0, 4, 0x27), *_box(1, 4, 3, 1, 0x22), (4, 4, 0x23), *_box(0, 5, 4, 3, 0x03), (4, 5, 0x27), (5, 5, 0x22), (6, 5, 0x98), (7, 5, 0x28),
             (4, 6, 0x23), *_box(5, 6, 4, 1, 0x0D), (4, 7, 0x27))),  # steps up from the water. The key block is a locked doorway
    (0x1C7, (*_box(7, 0, 2, 1, 0x21), (9, 0, 0x26), *_box(7, 1, 2, 1, 0x0D), (9, 1, 0x24))),
    (0x1C8, (*_box(1, 0, 3, 1, 0x21), (4, 0, 0xF4), *_box(6, 0, 2, 1, 0x21), *_box(3, 1, 3, 1, 0x0D), *_box(9, 5, 1, 2, 0x24), (4, 7, 0xF5), (9, 7, 0x28))),
    (0x1C9, (*_box(0, 5, 5, 3, 0x03),)),
    (0x1CB, ((2, 2, 0x0D), (7, 3, 0x0D), (5, 6, 0x0D), (4, 7, 0xF5))),  # (no blocks in the way when Link comes from the other side)
    (0x1CD, ((0, 0, 0x25), *_box(1, 0, 4, 1, 0x21))),
    (0x1CE, ((4, 0, 0xF4),)),
    # the hall goes, its enemies are in the room, which is wider: statues between its two doorways, where the chest and the wall were
    (0x1CF, (*_box(0, 0, 2, 8, 0x03), (2, 0, 0x25), *_box(3, 0, 4, 1, 0x21), *_box(2, 1, 1, 6, 0x23), *_box(4, 1, 3, 2, 0x0D), *_box(3, 3, 4, 1, 0xC0),
             *_box(4, 4, 3, 3, 0x0D), (2, 7, 0x27), *_box(3, 7, 4, 1, 0x22))),
    # the ledge with the chest is part of the room
    (0x1D1, (*_box(7, 4, 1, 3, 0x0D), (8, 4, 0x0D), *_box(9, 4, 1, 2, 0x24), *_box(7, 7, 2, 1, 0x22), (9, 7, 0x28))),
    (0x1D2, ((5, 4, 0xDB),)),  # (as in 0x1B2)
    (0x1D3, (*_box(1, 0, 3, 1, 0x21),)),
    (0x1D7, (*_box(7, 0, 2, 1, 0x21), (9, 0, 0x26), (7, 1, 0x0D), (7, 2, 0x2C))),  # the way round is open on both sides
]
# What throws fire is in the torch, the walkway's owl in the room, 0x1BB's statue not before its new doorway, 0x1BD's not on the stairs (without the
# second bracelet Link would be stuck in it when he comes by them), the hall's enemies in the room
MOVED_ENTITIES = [(0x1B9, 7, 1, 3, 3), (0x1BB, 5, 5, 7, 0), (0x1BB, 4, 1, 8, 1), (0x1BD, 2, 3, 2, 2), (0x1CF, 3, 2, 4, 5), (0x1CF, 3, 6, 3, 1)]
ENTRANCE, BOSS = 0x1D4, 0x1BC
STAIRS = [
    ((0x1D8, 0x1D9), (0x1D2, DOWN, "D6 Passage Inside Pegs"), (0x1C2, DOWN, "D6 Dark Room Stairs Spawn")),
    ((0x1DA, 0x1DB), (0x1C3, DOWN, "D6 2nd Floating Tile Fight"), (0x1BD, DOWN, "D6 Statue Stairs Revealed")),
    ((0x1DC, 0x1DD), (0x1B9, DOWN, "D6 Passageway Below Torch"), (0x1BF, DOWN, "D6 Pols Room")),
]
# New stairs, as in logic/doors3.py. Rooms with none: those with sparks along the walls (0x1B2, 0x1CD, 0x1CF), without a free corner (0x1BA,
# 0x1BE, 0x1D5, 0x1D7), 0x1B4 (its pegs can be up), the minibosses' (0x1C5, 0x1C7) and the one that pulls Link into its pits (0x1CA)
SPOTS = {
    0x1B0: [(1, 6, "D6 NW Horsehead Room"), (8, 6, "D6 NW Horsehead Room")],
    0x1B1: [(8, 6, "D6 NE Horsehead Room"), (1, 6, "D6 NE Horsehead Room")],
    0x1B3: [(8, 6, "D6 NW Chest Room"), (8, 1, "D6 NW Chest Room")],
    0x1B6: [(8, 6, "D6 Pot Owl Area, South"), (5, 6, "D6 Pot Owl Area, South")],
    0x1B7: [(1, 6, "D6 Before Pot Maze"), (7, 1, "D6 After Pot Maze")],
    0x1B8: [(1, 6, "D6 Pots In Pegs Room"), (1, 1, "D6 Pots In Pegs Room")],
    0x1B9: [(5, 2, "D6 Beak Chest Room"), (7, 3, "D6 Passageway Below Torch")],
    0x1BB: [(6, 2, "D6 Flying Bomb Room")],
    0x1BD: [(8, 1, "D6 After Miniboss"), (8, 5, "D6 After Miniboss")],
    0x1BF: [(1, 6, "D6 Pols Room")],
    0x1C0: [(1, 1, "D6 Wizrobe Peg Area")],
    0x1C1: [(8, 1, "D6 Button Room"), (8, 6, "D6 Button Room")],
    0x1C2: [(1, 6, "D6 Dark Room")],
    0x1C3: [(8, 6, "D6 2nd Floating Tile Fight"), (8, 4, "D6 2nd Floating Tile Fight")],
    0x1C4: [(8, 6, "D6 Room Before Boss"), (1, 6, "D6 Room Before Boss")],
    0x1C6: [(5, 6, "D6 Outside Dodongo Room"), (1, 3, "D6 North Waterway Hookshot Block")],
    0x1C8: [(1, 6, "D6 Mimic Switch Room"), (8, 6, "D6 Mimic Switch Room")],
    0x1C9: [(8, 1, "D6 2nd Statue & Chest Room")],
    0x1CB: [(7, 1, "D6 Laser Turret Room, North"), (2, 1, "D6 Laser Turret Room, North")],
    0x1CC: [(2, 6, "D6 Before Miniboss"), (7, 6, "D6 Before Miniboss")],
    0x1CE: [(8, 6, "D6 L2 Bracelet Room"), (1, 6, "D6 L2 Bracelet Room")],
    0x1D0: [(8, 6, "D6 Statues Before Miniboss"), (1, 6, "D6 Statues Before Miniboss")],
    0x1D1: [(1, 6, "D6 Four Wizrobe Room"), (1, 2, "D6 Four Wizrobe Room")],
    0x1D2: [(8, 6, "D6 Before L2 Bracelet Room"), (8, 1, "D6 Before L2 Bracelet Room")],
    0x1D3: [(1, 1, "D6 West Of The Entrance"), (8, 6, "D6 West Of The Entrance"), (1, 6, "D6 West Of The Entrance")],
    0x1D4: [(7, 1, "D6 Entrance"), (2, 1, "D6 Entrance")],
    0x1D6: [(8, 1, "D6 1st Floating Tile Fight"), (1, 1, "D6 1st Floating Tile Fight")],
}
STAIRS_AT = {0x1B9: (3, 5), 0x1BD: (2, 3), 0x1BF: (8, 1), 0x1C2: (8, 1), 0x1C3: (1, 1), 0x1D2: (3, 4)}  # (in cells of 16x16)
TOGETHER = []
SWITCHES = []
TO_ENTRANCE = ("D6 Miniboss Room", "D6 Vacuum Room")
LOCK_ROOMS = ()  # (crossed: the two key blocks are locked doorways)


def cut(c, options, r):
    enemy = r.enemy_requirements
    hard, glitched, hell = (options.logic in levels for levels in (('hard', 'glitched', 'hell'), ('glitched', 'hell'), ('hell',)))
    statue = COUNT(POWER_BRACELET, 2)  # lifted, or thrown at a door
    c.kills = {
        0x1BF: enemy["POLS_VOICE"],
        0x1C0: AND(enemy["WIZROBE"], OR(BOMB, MAGIC_ROD)),  # (from the east some are behind the raised blocks)
        0x1C2: enemy["HIDING_ZOL"],
        0x1C3: None,  # flying tiles
        0x1C7: r.miniboss_requirements["DODONGO"],
        0x1CA: None,  # the vacuum pulls them into the pit
        0x1CB: OR(SWORD, SHIELD, HOOKSHOT, BOOMERANG, enemy["WIZROBE"]),  # (pushed into the pit)
        0x1CC: enemy["GEL"],
        0x1D1: enemy["WIZROBE"],
        0x1D2: AND(enemy["MINI_MOLDORM"], enemy["WIZROBE"]),
        0x1D7: enemy["STAR"],
    }
    if hard:
        throw = AND(r.stun_wizrobe, r.throw_enemy)
        c.kills[0x1BF] = OR(c.kills[0x1BF], AND(r.throw_pot, OR(BOW, throw)))
        c.kills[0x1CB] = OR(c.kills[0x1CB], throw)
        c.kills[0x1D1] = OR(c.kills[0x1D1], AND(OR(FEATHER, throw), BOW))
    if c.number in c.doors.links:
        return _cutCrossed(c, options, r)

    # places that span rooms: the first name keeps 0x1D4, 0x1C0 (both), 0x1B2 (both)
    entrance, wizrobes, wizrobes_sw = "D6 Entrance", "D6 Wizrobe Peg Area", "D6 Wizrobe Peg Area (Switched)"
    star, star_sw, before_miniboss = "D6 NW Star Area", "D6 NW Star Area (Switched)", "D6 Before Miniboss"
    second, bracelet = "D6 2nd Statue & Chest Room", "D6 L2 Bracelet Room"
    button_door, hidden_button, walkway = "D6 After Button Door", "D6 Hidden Button Area", "D6 Fenced Walkway"
    owl = ["0x1BB-Owl"] if "0x1BB-Owl" in c.places else []
    west = c.split(entrance, "D6 West Of The Entrance", [  # 0x1D3, 0x1CF's west, 0x1C8, 0x1C1, the fenced walkway
        "D6 Entrance Switch", "D6 Entrance Switch (Range)", "D6 1st Statue & Chest Room", second, "D6 Dark Room", bracelet,
        button_door, hidden_button, walkway] + owl + (["D6 Flying Bomb Room"] if glitched else []))
    statues = c.split(entrance, "D6 Statues Before Miniboss", [before_miniboss, "D6 Four Wizrobe Room"])  # 0x1D0
    traps, tiles = Location("D6 Spike Traps", dungeon=6), Location("D6 1st Floating Tile Fight", dungeon=6)  # 0x1D5, 0x1D6
    pots = c.split(wizrobes, "D6 Pots In Pegs Room", [star, "0x1B9"])  # 0x1B8, 0x1B9's north
    pots_sw = c.split(wizrobes_sw, "D6 Pots In Pegs Room (Switched)", [star_sw, "0x1B9"])
    northwest = c.split(star, "D6 NW Chest Room", [star_sw, "D6 NW Star Area Switch", "0x1B3", "0x1B4"])  # 0x1B3, 0x1B4
    northwest_sw = c.split(star_sw, "D6 NW Chest Room (Switched)", [northwest, "D6 NW Star Area Switch", "0x1B3"])
    horses, horses_east = Location("D6 Middle Horsehead Room", dungeon=6), Location("D6 Middle Horsehead Room East", dungeon=6)  # 0x1BA

    # south
    c.way(0x1D3, 0x1D4, west, entrance, None, None)
    c.way(0x1D4, 0x1D5, entrance, traps, None, None)
    c.way(0x1D5, 0x1D6, traps, tiles, None, None)
    c.way(0x1D0, 0x1D6, statues, tiles, None, None)
    first = "D6 1st Statue & Chest Room"
    c.way(0x1D3, 0x1CF, west, first, None, None, puzzle=c.drop(west, first)[0])
    c.way(0x1C9, 0x1CF, second, first)
    c.way(0x1C8, 0x1C9, west, second, None, None, puzzle=c.drop(west, second)[0])
    c.way(0x1CE, 0x1D2, bracelet, "D6 Before L2 Bracelet Room", False, None)
    c.way(0x1C1, 0x1C2, west, "D6 Dark Room", None, None)
    # west
    c.drop(west, button_door)
    if c.doors.kind(6, 0x1C0, 0x1C1) != BOMBABLE:  # (that is one tile, right behind a raised block here: only for the switched ones)
        c.way(0x1C1, 0x1C0, west, button_door, None, None, puzzle=r.pot)
    c.way(0x1C1, 0x1C0, hidden_button, wizrobes_sw, None, None, puzzle=r.pot)
    c.way(0x1B8, 0x1C0, pots, wizrobes, None, None)
    c.way(0x1B8, 0x1C0, pots_sw, wizrobes_sw, None, None)
    glitch = c.drop(star, pots)[1]  # (from the pots the wall blocks are in the way: False, or the glitch that gets one)
    c.through(0x1B2, 0x1B8, star, pots, None)
    c.through(0x1B8, 0x1B2, pots, star, None, puzzle=glitch)
    c.way(0x1B8, 0x1B2, pots_sw, star_sw, None, None, puzzle=POWER_BRACELET)
    c.way(0x1B2, 0x1B3, star, northwest, None, None)
    c.way(0x1B2, 0x1B3, star_sw, northwest_sw, None, None)
    top_left = "D6 NW Horsehead Room"
    c.drop(star, top_left)
    c.through(0x1B2, 0x1B0, star, top_left, None, puzzle=statue)
    c.through(0x1B0, 0x1B2, top_left, star, None, puzzle=POWER_BRACELET)
    # miniboss
    after_miniboss, stairs = "D6 After Miniboss", "D6 Statue Stairs Revealed"
    c.way(0x1D0, 0x1CC, statues, before_miniboss, None, None, keys=1)
    c.drop(after_miniboss, before_miniboss)
    if c.doors.kind(6, 0x1CC, 0x1D0) != BOMBABLE:  # north of 0x1BD Link comes back in 0x1CC's south door (in a wall, if it is one)
        c.through(0x1D0, 0x1CC, after_miniboss, before_miniboss, None, keys=3)
    c.drop(after_miniboss, stairs)
    c[after_miniboss].connect(c[stairs], statue, back=None)
    if glitched:  # once around and through 0x1CC and 0x1C5 again, with a bomb
        miniboss = c["D6 Miniboss Room"]
        fight, back = c.drop(miniboss, after_miniboss)
        miniboss.connect(c[after_miniboss], fight, back=back)
        miniboss.connect(c[stairs], AND(r.bomb_trigger, fight), back=False)
    # center
    tile_fight, bombs, torch = "D6 2nd Floating Tile Fight", "D6 Flying Bomb Room", "D6 Passageway Below Torch"
    c.lock(tile_fight, bombs, None, None, keys=2)
    if glitched:  # over the key block, from the north
        over = Location("D6 Over The Key Block", dungeon=6)
        c[bombs].connect(over, OR(r.shaq_jump, r.super_jump_feather), back=False)
        over.connect(c[tile_fight], back=False)
    # 0x1BA: pots from wall to wall, and the horseheads open both its shutters
    c.drop(bombs, torch)
    c.through(0x1BB, 0x1BA, bombs, horses_east, None, puzzle=statue)
    c.through(0x1BA, 0x1BB, horses_east, bombs, None, puzzle=POWER_BRACELET)
    horses_east.connect(horses, r.pot)
    c.through(0x1BA, 0x1B9, horses, torch, None, puzzle=POWER_BRACELET)
    c.through(0x1B9, 0x1BA, torch, horses, None)
    # southeast
    four, blade, south = "D6 Four Wizrobe Room", "D6 Blade Trap Room", "D6 South Waterway"
    c.way(0x1D0, 0x1D1, statues, four, None, None, puzzle=statue)
    c.way(0x1D1, 0x1D7, four, blade, None, None)
    c.way(0x1D1, 0x1CD, four, south, None, False)
    # (the logic does not have the way back from the water, but a key can be used on this door from there)
    c.through(0x1CD, 0x1D1, south, Location("D6 Door From The South Waterway", dungeon=6), None)
    # northeast
    pols, dodongos, maze = "D6 Pols Room", "D6 Dodongo Room", "D6 Before Pot Maze"
    c.way(0x1BF, 0x1B7, pols, maze, None, None)
    c.way(0x1BF, 0x1C7, pols, dodongos, None, None)
    ledge = Location("D6 Ledge To Pols Room", dungeon=6)  # the stairs behind the pits of 0x1C7, down into 0x1BF: no doorway
    c[dodongos].connect(ledge, OR(FEATHER, r.boots_bonk) if hell else FEATHER, back=None)
    ledge.connect(c[pols], None, back=r.super_jump_feather if glitched else False)
    c.way(0x1C7, 0x1C6, dodongos, "D6 Outside Dodongo Room", None, None)
    maze_end, top_right = "D6 After Pot Maze", "D6 NE Horsehead Room"
    c.drop(maze_end, top_right)
    c.through(0x1B7, 0x1B1, maze_end, top_right, None)
    c.through(0x1B1, 0x1B7, top_right, maze_end, None, puzzle=POWER_BRACELET)
    c.lock("D6 North Waterway Hookshot Block", "D6 Star Ledge", None, None, keys=3)
    # boss
    vacuum, laser = "D6 Vacuum Room", "D6 Laser Turret Room"
    c.way(0x1C3, 0x1CA, tile_fight, vacuum, None, False)
    c.way(0x1CA, 0x1CB, vacuum, laser, None, False)
    c.way(0x1CB, 0x1C4, laser, "D6 Room Before Boss", OR(FEATHER, r.diagonal_walk) if hard else FEATHER, False)


def _cutCrossed(c, options, r):
    """Every room by itself (BLOCKS, CUTS). Nearly all of the dungeon's own logic is about ways over several rooms, or with the switch
    blocks up or down: only the stairs' ways, the way to the boss and what the fights take are from there"""
    enemy = r.enemy_requirements
    hard, statue = options.logic in ("hard", "glitched", "hell"), COUNT(POWER_BRACELET, 2)  # (statues: lifted, or thrown at a door)
    throw = AND(r.stun_wizrobe, r.throw_enemy)
    entrance, miniboss, vacuum = "D6 Entrance", "D6 Miniboss Room", "D6 Vacuum Room"
    before_boss, boss_room = "D6 Room Before Boss", "D6 Boss Room"
    fight = c.drop(miniboss, "D6 After Miniboss")[0]
    mimic_door = c.drop(entrance, "D6 2nd Statue & Chest Room")[0]  # 0x1C8's door: a statue, or a trick in that room
    c.kills[0x1C0] = OR(enemy["WIZROBE"], AND(OR(FEATHER, throw), BOW)) if hard else enemy["WIZROBE"]

    # what stays, what is no more (its places have nothing to do with a room by itself), and all the other ways go
    stays = {frozenset((c[one[2]], c[other[2]])) for _, one, other in STAIRS}
    stays |= {frozenset((c[name], c[entrance])) for name in TO_ENTRANCE}
    stays |= {frozenset((c[before_boss], c[boss_room]))} | {frozenset((c[boss_room], place)) for place in c.places.values()}
    stays.add(frozenset((c["D6 NW Horsehead Room"], c["D6 NW Exit Staircase"])))
    gone = [c[name] for name in ("D6 Hidden Button Area", "D6 Fenced Walkway", "D6 After Button Door", "D6 Wizrobe Peg Area (Switched)",
                                 "D6 NW Star Area (Switched)", "D6 Ledge After Blade")]
    for place in c.places.values():
        for other, _ in list(place.connections):
            if other.dungeon == c.number and frozenset((place, other)) not in stays:
                c.drop(place, other)
    c.places = {name: place for name, place in c.places.items() if place not in gone}

    def new(name):
        c.places[name] = Location(name, dungeon=c.number)
        return c.places[name]

    def check(place, name, requirement=None):
        if name in c.places:
            c[place].connect(c[name], requirement, back=False)

    # north
    top_left, top_right, star, bird = "D6 NW Horsehead Room", "D6 NE Horsehead Room", "D6 NW Star Area", new("D6 NW Chest Room")
    maze, maze_end, pots = "D6 Before Pot Maze", "D6 After Pot Maze", new("D6 Pots In Pegs Room")
    pegs, pot_owl, pot_owl_south = new("D6 Two Wizrobe Peg Room"), "D6 Pot Owl Area", new("D6 Pot Owl Area, South")
    beak, torch = new("D6 Beak Chest Room"), "D6 Passageway Below Torch"  # 0x1B9: the statues are between them
    check(top_left, "0x1B0")  # (behind the switch blocks, with their switch in the room)
    check(top_right, "0x1B1")
    check(bird, "0x1B3")
    check(pegs, "0x1B4", OR(enemy["WIZROBE"], BOW))
    c[pot_owl_south].connect(c[pot_owl], r.pot)
    check(pot_owl, "0x1B6", r.pot)
    check(pot_owl, "0x1B6-Owl", STONE_BEAK6)
    c[maze].connect(c[maze_end], r.pot if hard else AND(r.pot, OR(FEATHER, AND(enemy["SPARK_COUNTER_CLOCKWISE"], enemy["SPARK_CLOCKWISE"]))))
    check(beak, "0x1B9")
    # center
    horses, horses_east, bombs = new("D6 Middle Horsehead Room"), new("D6 Middle Horsehead Room East"), "D6 Flying Bomb Room"  # 0x1BA: pots from wall to wall
    after_miniboss, revealed, ledge = "D6 After Miniboss", "D6 Statue Stairs Revealed", "D6 Star Ledge"
    horses_east.connect(horses, r.pot)
    check(bombs, "0x1BB-Owl", STONE_BEAK6)
    c[after_miniboss].connect(c[revealed])
    c[ledge].connect(c["D6 North Waterway"], OR(enemy["TEKTITE"], FEATHER, r.throw_pot, r.damage_boost) if hard else OR(enemy["TEKTITE"], FEATHER), back=None)
    check("D6 North Waterway", "0x1BE")
    pols, wizrobes, button, dark, stairs = "D6 Pols Room", "D6 Wizrobe Peg Area", new("D6 Button Room"), "D6 Dark Room", "D6 Dark Room Stairs Spawn"
    check(wizrobes, "0x1C0", c.kills[0x1C0])
    c[dark].connect(c[stairs], enemy["HIDING_ZOL"], back=None)
    tile_fight, dodongos = "D6 2nd Floating Tile Fight", "D6 Dodongo Room"
    east_ledge, platform = "D6 Outside Dodongo Room", "D6 North Waterway Hookshot Block"  # 0x1C6
    check(tile_fight, "0x1C3")
    c[east_ledge].connect(c[platform], HOOKSHOT, back=None)  # (back: into the water and up the steps)
    # south
    switch_room, second, laser, before_miniboss = new("D6 Mimic Switch Room"), "D6 2nd Statue & Chest Room", "D6 Laser Turret Room", "D6 Before Miniboss"
    laser_north = new("D6 Laser Turret Room, North")  # behind its pits
    south, bracelet, bracelet_north = "D6 South Waterway", "D6 L2 Bracelet Room", new("D6 L2 Bracelet Room, North Door")
    first, first_north = "D6 1st Statue & Chest Room", new("D6 1st Statue & Chest Room, North")
    check(second, "0x1C9")
    c[laser].connect(laser_north, OR(FEATHER, r.diagonal_walk) if hard else FEATHER)
    check(bracelet, "0x1CE")
    c[bracelet].connect(bracelet_north, statue)
    check(first, "0x1CF")
    c[first].connect(first_north, statue)
    statues, four, blade = new("D6 Statues Before Miniboss"), "D6 Four Wizrobe Room", "D6 Blade Trap Room"
    in_pegs, before_bracelet, west = "D6 Passage Inside Pegs", "D6 Before L2 Bracelet Room", new("D6 West Of The Entrance")
    traps, tiles = new("D6 Spike Traps"), new("D6 1st Floating Tile Fight")
    check(four, "0x1D1")
    c[before_bracelet].connect(c[in_pegs])
    check(blade, "0x1D7-Owl", STONE_BEAK6 if hard else AND(POWER_BRACELET, STONE_BEAK6))
    # (nothing here takes the switches or the fight in 0x1C0, but the item pool has each of these events: they are in their rooms)
    for name, place, requirement in (
            ("D6 Entrance Switch", switch_room, r.hit_switch), ("D6 Entrance Switch (Range)", switch_room, r.hit_switch),
            ("D6 Wizrobe Peg Area Switch", wizrobes, r.hit_switch), ("D6 Wizrobe Peg Area Switch (Range)", wizrobes, r.hit_switch),
            ("D6 Wizrobe Peg Room Clear", wizrobes, c.kills[0x1C0]), ("D6 NW Star Area Switch", bird, r.hit_switch),
            ("D6 NW Horsehead witch", top_left, r.hit_switch), ("D6 NE Horsehead Switch", top_right, r.hit_switch),
            ("D6 Pot Owl Area Switch", pot_owl, r.hit_switch)):
        check(place, name, requirement)
    c.room(0x1B5, "D6 Instrument Room")
    c.room(0x1BC, boss_room)

    # the doorways
    c.through(0x1B0, 0x1B2, top_left, star, None, puzzle=POWER_BRACELET)
    c.through(0x1B2, 0x1B0, star, top_left, None, puzzle=statue)
    c.through(0x1B1, 0x1B7, top_right, maze_end, None, puzzle=POWER_BRACELET)
    c.through(0x1B7, 0x1B1, maze_end, top_right, None)
    c.way(0x1B2, 0x1B3, star, bird, None, None)
    c.through(0x1B2, 0x1B8, star, pots, None)
    c.through(0x1B8, 0x1B2, pots, star, None, puzzle=POWER_BRACELET)
    c.way(0x1B3, 0x1B9, bird, beak, None, None)
    c.way(0x1B4, 0x1BB, pegs, bombs, None, None)
    c.way(0x1B6, 0x1BE, pot_owl_south, ledge, None, None)
    c.way(0x1BF, 0x1B7, pols, maze, None, None)
    c.way(0x1B8, 0x1B9, pots, beak, None, None)
    c.way(0x1B8, 0x1C0, pots, wizrobes, None, None)
    c.through(0x1B9, 0x1BA, torch, horses, None)
    c.through(0x1BA, 0x1B9, horses, torch, None, puzzle=POWER_BRACELET)
    c.through(0x1BA, 0x1BB, horses_east, bombs, None, puzzle=POWER_BRACELET)
    c.through(0x1BB, 0x1BA, bombs, horses_east, None, puzzle=statue)
    c.way(0x1BB, 0x1C3, bombs, tile_fight, None, None)
    c.through(0x1BD, 0x1C5, after_miniboss, miniboss, None, puzzle=statue)
    c.through(0x1C5, 0x1BD, miniboss, after_miniboss, None, puzzle=fight)
    c.way(0x1BE, 0x1C6, ledge, platform, None, None)
    c.way(0x1BF, 0x1C7, pols, dodongos, None, None)
    c.way(0x1C1, 0x1C0, button, wizrobes, None, None, puzzle=r.pot)
    c.way(0x1C1, 0x1C2, button, dark, None, None)
    c.way(0x1C1, 0x1C8, button, switch_room, None, None)
    c.way(0x1C3, 0x1CA, tile_fight, vacuum, None, None)
    c.way(0x1CB, 0x1C4, laser_north, before_boss, None, None)
    c.way(0x1C5, 0x1CC, miniboss, before_miniboss, None, None)
    c.way(0x1C7, 0x1C6, dodongos, east_ledge, None, None)
    c.way(0x1C8, 0x1C9, switch_room, second, None, None, puzzle=mimic_door)
    c.way(0x1C8, 0x1CE, switch_room, bracelet_north, None, None)
    c.way(0x1C9, 0x1CF, second, first_north, None, None, puzzle=statue)
    c.way(0x1CA, 0x1CB, vacuum, laser, None, None)
    c.way(0x1CB, 0x1BD, laser, after_miniboss, None, None)
    c.way(0x1CC, 0x1D0, before_miniboss, statues, None, None)
    c.way(0x1D1, 0x1CD, four, south, None, None)
    c.way(0x1D2, 0x1CE, before_bracelet, bracelet, None, None)
    c.way(0x1D3, 0x1CF, west, first, None, None, puzzle=enemy["WIZROBE"])
    c.way(0x1D0, 0x1D1, statues, four, None, None, puzzle=statue)
    c.way(0x1D0, 0x1D6, statues, tiles, None, None)
    c.way(0x1D1, 0x1D7, four, blade, None, None)
    c.way(0x1D3, 0x1D4, west, entrance, None, None)
    c.way(0x1D4, 0x1D5, entrance, traps, None, None)
    c.way(0x1D5, 0x1D6, traps, tiles, None, None)
