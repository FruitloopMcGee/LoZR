"""Door rando in Face Shrine (doorrando.py)."""
from logic.location import Location
from logic.requirements import *
from logic.doorkinds import OPEN, KEY, BOMBABLE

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
]
# (0x1D3 and 0x1D6 shut only one of their doorways in the game, so they are no kill rooms here: that one is a puzzle)
KILL_ROOMS = (0x1BF, 0x1C0, 0x1C2, 0x1C3, 0x1C7, 0x1CA, 0x1CB, 0x1CC, 0x1D1, 0x1D2, 0x1D7)
ORIGINAL_KILL_ROOMS = (0x1BF, 0x1C7, 0x1CA, 0x1CB, 0x1D1, 0x1D2, 0x1D7)
WARPS = ((0x1B0, 0x06C),)  # (tests: the back stairs to the raft island)
OTHER_LOCKS = 2  # the key blocks in 0x1C3 and 0x1C6
MAX_LOCKS = 4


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
